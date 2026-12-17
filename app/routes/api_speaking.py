import os
import json
import base64
import uuid
import asyncio
from collections import OrderedDict
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import Response
from pydantic import BaseModel
from app.database import get_db
from app.auth import get_current_user
from app.models import SpeakingTurnRequest, SpeakingFinishRequest
from app.ai_service import (
    generate_examiner_reply,
    transcribe_audio_with_whisper,
    transcribe_audio_bytes_with_whisper,
    get_examiner_settings,
)
from app.evaluation_engine import evaluate_speaking_transcript
from app.config import UPLOADS_DIR

try:
    import edge_tts
except ImportError:
    edge_tts = None

router = APIRouter(prefix="/api/speaking", tags=["speaking"])
_TTS_CACHE: OrderedDict = OrderedDict()
_ALLOWED_FR_VOICES = {
    "fr-CA-SylvieNeural",
    "fr-CA-JeanNeural",
    "fr-FR-DeniseNeural",
    "fr-FR-HenriNeural",
}


class TurnTranscribeRequest(BaseModel):
    audio_base64: str = ""


@router.get("/config")
def get_speaking_config(request: Request):
    user = get_current_user(request)
    if not user:
        raise HTTPException(status_code=401, detail="Authentication required")
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT value FROM settings WHERE key = 'silence_seconds'")
    row = cursor.fetchone()
    conn.close()
    try:
        silence = max(10, min(60, int(row["value"]))) if row and row["value"] else 25
    except ValueError:
        silence = 25
    settings = get_examiner_settings()
    openai_key = (settings.get("openai_api_key") or os.getenv("OPENAI_API_KEY", "")).strip()
    groq_key = (settings.get("groq_api_key") or os.getenv("GROQ_API_KEY", "")).strip()
    return {
        "silence_seconds": silence,
        "whisper_enabled": bool(len(openai_key) >= 20 or len(groq_key) >= 20),
        "neural_tts_enabled": bool(edge_tts is not None),
    }


@router.get("/tts")
async def synthesize_french_tts(text: str = "", voice: str = "fr-CA-SylvieNeural", request: Request = None):
    """Generates natural neural French/Québécois MP3 speech using edge-tts with zero API key."""
    user = get_current_user(request)
    if not user:
        raise HTTPException(status_code=401, detail="Authentication required")
    if edge_tts is None:
        raise HTTPException(status_code=503, detail="Neural TTS unavailable")
    clean_text = (text or "").strip()[:600]
    if not clean_text:
        raise HTTPException(status_code=400, detail="Text is required")
    safe_voice = voice if voice in _ALLOWED_FR_VOICES else "fr-CA-SylvieNeural"
    cache_key = (safe_voice, clean_text)

    if cache_key in _TTS_CACHE:
        _TTS_CACHE.move_to_end(cache_key)
        return Response(content=_TTS_CACHE[cache_key], media_type="audio/mpeg")

    async def _gen():
        chunks = []
        comm = edge_tts.Communicate(clean_text, safe_voice)
        async for chunk in comm.stream():
            if chunk.get("type") == "audio":
                chunks.append(chunk["data"])
        return b"".join(chunks)

    try:
        mp3_bytes = await asyncio.wait_for(_gen(), timeout=6.0)
        if not mp3_bytes:
            raise HTTPException(status_code=503, detail="Empty TTS output")
        if len(clean_text) <= 350:
            _TTS_CACHE[cache_key] = mp3_bytes
            if len(_TTS_CACHE) > 64:
                _TTS_CACHE.popitem(last=False)
        return Response(content=mp3_bytes, media_type="audio/mpeg")
    except Exception:
        raise HTTPException(status_code=503, detail="Neural TTS timeout")


@router.post("/transcribe-turn")
def transcribe_speaking_turn(req: TurnTranscribeRequest, request: Request):
    """Transcribes a single isolated student turn via OpenAI Whisper when configured."""
    user = get_current_user(request)
    if not user:
        raise HTTPException(status_code=401, detail="Authentication required")
    raw_b64 = (req.audio_base64 or "").strip()
    if not raw_b64:
        return {"text": ""}
    if "," in raw_b64:
        raw_b64 = raw_b64.split(",", 1)[1]
    try:
        audio_bytes = base64.b64decode(raw_b64)
    except Exception:
        return {"text": ""}
    text = transcribe_audio_bytes_with_whisper(audio_bytes, filename=f"turn_{uuid.uuid4().hex[:8]}.webm")
    return {"text": text}

@router.post("/turn")
def speaking_turn(req: SpeakingTurnRequest, request: Request):
    """Processes a conversational turn or a silence relance prompt."""
    user = get_current_user(request)
    if not user:
        raise HTTPException(status_code=401, detail="Authentication required")
    result = generate_examiner_reply(
        topic_id=req.topic_id,
        task_number=req.task_number,
        conversation_history=req.conversation_history,
        student_latest_text=req.student_latest_text,
        is_silence_prompt=req.is_silence_prompt
    )
    return result

@router.post("/finish")
def finish_speaking_session(req: SpeakingFinishRequest, request: Request):
    """Saves session, evaluates candidate transcript, and returns official TCF Canada scores & report."""
    user = get_current_user(request)
    if not user:
        raise HTTPException(status_code=401, detail="Authentication required")
    actual_user_id = user["id"]

    conn = get_db()
    cursor = conn.cursor()

    audio_filename = None
    audio_path = None
    if req.audio_base64:
        try:
            audio_bytes = base64.b64decode(req.audio_base64.split(",")[-1])
            audio_filename = f"speaking_{uuid.uuid4().hex[:8]}.webm"
            audio_path = UPLOADS_DIR / audio_filename
            with open(audio_path, "wb") as f:
                f.write(audio_bytes)
        except Exception as e:
            print(f"Error saving audio recording: {e}")

    transcript_to_grade = list(req.transcript or [])
    whisper_txt = transcribe_audio_with_whisper(audio_path) if audio_path else ""
    if whisper_txt:
        student_msgs = [t for t in transcript_to_grade if t.get("speaker") == "student"]
        browser_words = sum(len((t.get("text") or "").split()) for t in student_msgs)
        whisper_words = len(whisper_txt.split())
        # If Chrome Web Speech missed >45% of what Whisper heard, add/recover Whisper transcript
        if whisper_words >= 4 and (browser_words == 0 or browser_words < int(whisper_words * 0.55)):
            if not student_msgs:
                transcript_to_grade.append({
                    "speaker": "student",
                    "text": whisper_txt,
                    "timestamp": req.duration_seconds
                })
            else:
                transcript_to_grade.append({
                    "speaker": "student",
                    "text": whisper_txt,
                    "timestamp": req.duration_seconds,
                    "source": "whisper_recovery"
                })

    cursor.execute("""
    INSERT INTO sessions (user_id, mode, module_type, task_number, topic_id, duration_seconds, audio_url, transcript_json, status)
    VALUES (?, ?, 'speaking', ?, ?, ?, ?, ?, 'completed')
    """, (
        actual_user_id, req.mode, req.task_number, req.topic_id, req.duration_seconds,
        f"/uploads/{audio_filename}" if audio_filename else None,
        json.dumps(transcript_to_grade, ensure_ascii=False)
    ))
    session_id = cursor.lastrowid

    eval_result = evaluate_speaking_transcript(transcript_to_grade, req.task_number, req.duration_seconds)
    if whisper_txt:
        eval_result["report_json"]["whisper_transcript"] = whisper_txt

    cursor.execute("""
    INSERT INTO evaluations (
        session_id, cefr_level, nclc_score, score_out_of_20,
        pronunciation_score, grammar_score, vocabulary_score, fluency_score,
        feedback_summary, detailed_mistakes_json, improved_version, report_json
    )
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        session_id,
        eval_result["cefr_level"],
        eval_result["nclc_score"],
        eval_result["score_out_of_20"],
        eval_result["pronunciation_score"],
        eval_result["grammar_score"],
        eval_result["vocabulary_score"],
        eval_result["fluency_score"],
        eval_result["feedback_summary"],
        json.dumps(eval_result["detailed_mistakes"], ensure_ascii=False),
        eval_result["improved_version"],
        json.dumps(eval_result["report_json"], ensure_ascii=False)
    ))
    eval_id = cursor.lastrowid

    if eval_result["cefr_level"] in {"A1", "A2", "B1", "B1+", "B2", "B2+", "C1", "C2"}:
        cursor.execute("UPDATE users SET current_level = ? WHERE id = ?", (eval_result["cefr_level"], actual_user_id))

    conn.commit()
    conn.close()

    eval_result["session_id"] = session_id
    eval_result["evaluation_id"] = eval_id
    eval_result["audio_url"] = f"/uploads/{audio_filename}" if audio_filename else None
    return eval_result

@router.get("/session/{session_id}")
def get_session_evaluation(session_id: int, request: Request):
    user = get_current_user(request)
    if not user:
        raise HTTPException(status_code=401, detail="Authentication required")

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
    SELECT s.*, e.*, COALESCE(t.title, 'Sujet TCF') as topic_title, COALESCE(t.scenario, '') as topic_scenario, u.name as student_name
    FROM sessions s
    JOIN evaluations e ON s.id = e.session_id
    LEFT JOIN topics t ON s.topic_id = t.id
    JOIN users u ON s.user_id = u.id
    WHERE s.id = ?
    """, (session_id,))
    row = cursor.fetchone()
    conn.close()
    if not row:
        raise HTTPException(status_code=404, detail="Session evaluation not found")

    data = dict(row)
    if user.get("role") != "teacher_admin" and data.get("user_id") != user.get("id"):
        raise HTTPException(status_code=403, detail="Access denied")

    data["transcript"] = json.loads(data["transcript_json"]) if data.get("transcript_json") else []
    data["detailed_mistakes"] = json.loads(data["detailed_mistakes_json"]) if data.get("detailed_mistakes_json") else []
    data["report"] = json.loads(data["report_json"]) if data.get("report_json") else None
    return data

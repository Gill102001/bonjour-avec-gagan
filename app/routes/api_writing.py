import json
import re
from fastapi import APIRouter, HTTPException, Request
from app.database import get_db
from app.auth import get_current_user
from app.models import WritingSubmitRequest
from app.evaluation_engine import evaluate_writing_submission

router = APIRouter(prefix="/api/writing", tags=["writing"])

@router.post("/submit")
def submit_writing_task(req: WritingSubmitRequest, request: Request):
    """Submits writing task, runs TCF Canada evaluation and returns score & rich report."""
    user = get_current_user(request)
    if not user:
        raise HTTPException(status_code=401, detail="Authentication required")
    actual_user_id = user["id"]

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM topics WHERE id = ?", (req.topic_id,))
    topic = cursor.fetchone()
    if not topic:
        conn.close()
        raise HTTPException(status_code=404, detail="Topic not found")

    words = re.findall(r"\b[\w'’À-ÿ\-]+\b", req.text.strip())
    word_count = len(words)
    if word_count == 0:
        conn.close()
        raise HTTPException(status_code=400, detail="Text cannot be empty")

    cursor.execute("""
    INSERT INTO sessions (user_id, mode, module_type, task_number, topic_id, duration_seconds, text_submission, word_count, status)
    VALUES (?, ?, 'writing', ?, ?, ?, ?, ?, 'completed')
    """, (actual_user_id, req.mode, req.task_number, req.topic_id, req.duration_seconds, req.text, word_count))
    session_id = cursor.lastrowid

    eval_result = evaluate_writing_submission(
        text=req.text,
        task_number=req.task_number,
        min_words=topic["min_words"],
        max_words=topic["max_words"],
        scenario=topic["scenario"] or ""
    )

    cursor.execute("""
    INSERT INTO evaluations (
        session_id, cefr_level, nclc_score, score_out_of_20,
        grammar_score, vocabulary_score, coherence_score,
        feedback_summary, detailed_mistakes_json, improved_version, report_json
    )
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        session_id,
        eval_result["cefr_level"],
        eval_result["nclc_score"],
        eval_result["score_out_of_20"],
        eval_result["grammar_score"],
        eval_result["vocabulary_score"],
        eval_result["coherence_score"],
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
    return eval_result

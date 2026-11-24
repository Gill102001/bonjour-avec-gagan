import json
import re
from fastapi import APIRouter, HTTPException
from app.database import get_db
from app.models import WritingSubmitRequest
from app.evaluation_engine import evaluate_writing_submission

router = APIRouter(prefix="/api/writing", tags=["writing"])

@router.post("/submit")
def submit_writing_task(req: WritingSubmitRequest):
    """Submits writing task, runs TCF Canada evaluation and returns score & feedback."""
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM topics WHERE id = ?", (req.topic_id,))
    topic = cursor.fetchone()
    if not topic:
        conn.close()
        raise HTTPException(status_code=404, detail="Topic not found")

    words = re.findall(r"\b[\w'’À-ÿ\-]+\b", req.text.strip())
    word_count = len(words)

    # Insert into sessions table
    cursor.execute("""
    INSERT INTO sessions (user_id, mode, module_type, task_number, topic_id, duration_seconds, text_submission, word_count, status)
    VALUES (?, ?, 'writing', ?, ?, ?, ?, ?, 'completed')
    """, (req.user_id, req.mode, req.task_number, req.topic_id, req.duration_seconds, req.text, word_count))
    session_id = cursor.lastrowid

    # Run evaluation engine
    eval_result = evaluate_writing_submission(
        text=req.text,
        task_number=req.task_number,
        min_words=topic["min_words"],
        max_words=topic["max_words"],
        scenario=topic["scenario"] or ""
    )

    # Insert into evaluations
    cursor.execute("""
    INSERT INTO evaluations (
        session_id, cefr_level, nclc_score, score_out_of_20,
        grammar_score, vocabulary_score, coherence_score,
        feedback_summary, detailed_mistakes_json, improved_version
    )
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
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
        eval_result["improved_version"]
    ))
    eval_id = cursor.lastrowid
    conn.commit()
    conn.close()

    eval_result["session_id"] = session_id
    eval_result["evaluation_id"] = eval_id
    return eval_result

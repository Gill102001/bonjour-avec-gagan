from fastapi import APIRouter, HTTPException
from typing import Dict, Any, List
from app.database import get_db
from app.models import SettingUpdate, ManualEvaluationAdjust

router = APIRouter(prefix="/api/admin", tags=["admin"])

@router.get("/settings")
def get_settings():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT key, value FROM settings")
    settings = {row["key"]: row["value"] for row in cursor.fetchall()}
    conn.close()
    return settings

@router.post("/settings")
def update_settings(payload: Dict[str, str]):
    conn = get_db()
    cursor = conn.cursor()
    for k, v in payload.items():
        cursor.execute("INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)", (k, v))
    conn.commit()
    conn.close()
    return {"status": "success", "message": "Settings updated"}

@router.get("/evaluations")
def list_evaluations_for_review():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
    SELECT e.*, s.created_at, s.mode, s.module_type, s.task_number, s.duration_seconds, s.audio_url,
           u.name as student_name, u.email as student_email, t.title as topic_title
    FROM evaluations e
    JOIN sessions s ON e.session_id = s.id
    JOIN users u ON s.user_id = u.id
    JOIN topics t ON s.topic_id = t.id
    ORDER BY s.created_at DESC
    """)
    evaluations = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return {"evaluations": evaluations}

@router.post("/evaluations/adjust")
def adjust_evaluation(adj: ManualEvaluationAdjust):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
    UPDATE evaluations SET
        score_out_of_20 = ?,
        cefr_level = ?,
        nclc_score = ?,
        teacher_notes = ?,
        is_manually_adjusted = 1
    WHERE id = ?
    """, (adj.score_out_of_20, adj.cefr_level, adj.nclc_score, adj.teacher_notes, adj.evaluation_id))
    conn.commit()
    conn.close()
    return {"status": "success", "message": "Evaluation adjusted by teacher"}

@router.get("/students")
def list_students():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE role = 'student' ORDER BY created_at DESC")
    students = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return {"students": students}

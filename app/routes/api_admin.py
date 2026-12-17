import os
from fastapi import APIRouter, HTTPException, Request, Depends
from typing import Dict, Any
from app.database import get_db
from app.auth import get_current_user, change_user_password
from app.models import ManualEvaluationAdjust

def require_admin(request: Request):
    user = get_current_user(request)
    if not user or user.get("role") != "teacher_admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    return user

router = APIRouter(prefix="/api/admin", tags=["admin"], dependencies=[Depends(require_admin)])

@router.get("/settings")
def get_settings():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT key, value FROM settings")
    settings = {row["key"]: row["value"] for row in cursor.fetchall()}
    conn.close()
    openai_key = (settings.get("openai_api_key") or os.getenv("OPENAI_API_KEY", "")).strip()
    gemini_key = (settings.get("gemini_api_key") or os.getenv("GEMINI_API_KEY", "")).strip()
    groq_key = (settings.get("groq_api_key") or os.getenv("GROQ_API_KEY", "")).strip()
    if len(openai_key) >= 20:
        active_provider = "openai"
    elif len(gemini_key) >= 15:
        active_provider = "gemini"
    elif len(groq_key) >= 20:
        active_provider = "groq"
    else:
        active_provider = "hybrid"
    settings["active_ai_provider"] = active_provider
    return settings

@router.post("/settings")
def update_settings(payload: Dict[str, str]):
    conn = get_db()
    cursor = conn.cursor()
    for k, v in payload.items():
        cursor.execute("INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)", (k, str(v).strip()))
    conn.commit()
    conn.close()
    return {"status": "success", "message": "Settings updated"}

@router.post("/change-password")
def admin_change_password(payload: Dict[str, Any], request: Request):
    user = get_current_user(request)
    if not user:
        raise HTTPException(status_code=401, detail="Authentication required")
    current_pw = payload.get("current_password") or ""
    new_pw = payload.get("new_password") or ""
    ok, msg = change_user_password(user["id"], current_pw, new_pw)
    if not ok:
        raise HTTPException(status_code=400, detail=msg)
    return {"status": "success", "message": msg}

@router.get("/evaluations")
def list_evaluations_for_review():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
    SELECT e.*, s.created_at, s.mode, s.module_type, s.task_number, s.duration_seconds, s.audio_url,
           u.name as student_name, u.email as student_email, COALESCE(t.title, 'Sujet TCF') as topic_title
    FROM evaluations e
    JOIN sessions s ON e.session_id = s.id
    JOIN users u ON s.user_id = u.id
    LEFT JOIN topics t ON s.topic_id = t.id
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
    if cursor.rowcount == 0:
        conn.close()
        raise HTTPException(status_code=404, detail="Evaluation not found")
    conn.commit()
    conn.close()
    return {"status": "success", "message": "Evaluation and teacher feedback saved"}

@router.get("/students")
def list_students():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
    SELECT u.id, u.name, u.email, u.role, u.target_nclc, u.current_level, u.teacher_feedback, u.created_at,
           COUNT(s.id) as total_sessions,
           ROUND(AVG(e.score_out_of_20), 1) as avg_score,
           MAX(e.nclc_score) as best_nclc
    FROM users u
    LEFT JOIN sessions s ON u.id = s.user_id
    LEFT JOIN evaluations e ON s.id = e.session_id
    WHERE u.role = 'student'
    GROUP BY u.id
    ORDER BY u.created_at DESC
    """)
    students = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return {"students": students, "total_students": len(students)}

@router.post("/students/{student_id}/feedback")
def send_student_feedback(student_id: int, payload: Dict[str, Any]):
    feedback_text = (payload.get("feedback") or "").strip()
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM users WHERE id = ? AND role = 'student'", (student_id,))
    if not cursor.fetchone():
        conn.close()
        raise HTTPException(status_code=404, detail="Student not found")

    cursor.execute("UPDATE users SET teacher_feedback = ? WHERE id = ?", (feedback_text, student_id))
    conn.commit()
    conn.close()
    return {"status": "success", "message": "Feedback sent to student"}

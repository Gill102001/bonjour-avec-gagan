import json
from fastapi import APIRouter, HTTPException, Request
from app.database import get_db
from app.auth import get_current_user

router = APIRouter(prefix="/api/students", tags=["students"])

@router.get("/me/stats")
def get_my_dashboard_stats(request: Request):
    user = get_current_user(request)
    if not user:
        raise HTTPException(status_code=401, detail="Authentication required")
    return _build_student_dashboard_stats(user["id"])

@router.get("/{user_id}/stats")
def get_student_dashboard_stats(user_id: int, request: Request):
    current = get_current_user(request)
    if not current:
        raise HTTPException(status_code=401, detail="Authentication required")
    if current.get("role") != "teacher_admin" and current.get("id") != user_id:
        raise HTTPException(status_code=403, detail="Access denied")
    return _build_student_dashboard_stats(user_id)

def _build_student_dashboard_stats(user_id: int):
    conn = get_db()
    cursor = conn.cursor()

    # User info
    cursor.execute("SELECT id, name, email, role, target_nclc, current_level, teacher_feedback, created_at FROM users WHERE id = ?", (user_id,))
    user = cursor.fetchone()
    if not user:
        conn.close()
        raise HTTPException(status_code=404, detail="User not found")

    # All evaluations for user (LEFT JOIN so deleted/archived topics never hide sessions)
    cursor.execute("""
    SELECT s.id as session_id, s.created_at, s.mode, s.module_type, s.task_number, s.duration_seconds, s.word_count, s.audio_url,
           COALESCE(t.title, 'Sujet TCF') as topic_title, e.id as eval_id, e.cefr_level, e.nclc_score, e.score_out_of_20,
           e.pronunciation_score, e.grammar_score, e.vocabulary_score, e.fluency_score, e.coherence_score,
           e.feedback_summary, e.detailed_mistakes_json, e.teacher_notes
    FROM sessions s
    LEFT JOIN evaluations e ON s.id = e.session_id
    LEFT JOIN topics t ON s.topic_id = t.id
    WHERE s.user_id = ?
    ORDER BY s.created_at DESC
    """, (user_id,))
    sessions = [dict(row) for row in cursor.fetchall()]

    # Aggregations
    total_practices = len(sessions)
    speaking_count = sum(1 for s in sessions if s["module_type"] == "speaking")
    writing_count = sum(1 for s in sessions if s["module_type"] == "writing")

    scores = [s["score_out_of_20"] for s in sessions if s.get("score_out_of_20") is not None]
    avg_score = round(sum(scores) / max(1, len(scores)), 1) if scores else 0.0

    nclcs = [s["nclc_score"] for s in sessions if s.get("nclc_score") is not None and s["nclc_score"] > 0]
    current_nclc = nclcs[0] if nclcs else 0

    # Progress points for Chart.js
    chart_labels = []
    chart_scores = []
    chart_nclc = []
    for s in reversed(sessions[:10]):
        dt = s["created_at"][:10] if s.get("created_at") else ""
        chart_labels.append(f"{dt} (T{s['task_number']})")
        chart_scores.append(s.get("score_out_of_20", 0))
        chart_nclc.append(s.get("nclc_score", 0))

    # Radar breakdown averages (0 until the student actually completes assessments)
    pron_scores = [s["pronunciation_score"] for s in sessions if s.get("pronunciation_score") and s["pronunciation_score"] > 0]
    gram_scores = [s["grammar_score"] for s in sessions if s.get("grammar_score") and s["grammar_score"] > 0]
    voc_scores = [s["vocabulary_score"] for s in sessions if s.get("vocabulary_score") and s["vocabulary_score"] > 0]
    flu_scores = [s["fluency_score"] for s in sessions if s.get("fluency_score") and s["fluency_score"] > 0]
    coh_scores = [s["coherence_score"] for s in sessions if s.get("coherence_score") and s["coherence_score"] > 0]

    radar = {
        "Prononciation": round(sum(pron_scores) / len(pron_scores), 1) if pron_scores else 0.0,
        "Grammaire": round(sum(gram_scores) / len(gram_scores), 1) if gram_scores else 0.0,
        "Vocabulaire": round(sum(voc_scores) / len(voc_scores), 1) if voc_scores else 0.0,
        "Aisance": round(sum(flu_scores) / len(flu_scores), 1) if flu_scores else 0.0,
        "Cohérence": round(sum(coh_scores) / len(coh_scores), 1) if coh_scores else 0.0
    }

    # Collect frequent mistakes
    frequent_mistakes = []
    for s in sessions:
        if s.get("detailed_mistakes_json"):
            try:
                m_list = json.loads(s["detailed_mistakes_json"])
                for m in m_list:
                    if len(frequent_mistakes) < 5:
                        frequent_mistakes.append(m)
            except Exception:
                pass

    conn.close()

    return {
        "user": dict(user),
        "total_practices": total_practices,
        "speaking_count": speaking_count,
        "writing_count": writing_count,
        "avg_score": avg_score,
        "current_nclc": current_nclc,
        "target_nclc": user["target_nclc"],
        "chart": {
            "labels": chart_labels,
            "scores": chart_scores,
            "nclc": chart_nclc
        },
        "radar": radar,
        "frequent_mistakes": frequent_mistakes,
        "sessions": sessions
    }

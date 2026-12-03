from fastapi import APIRouter, HTTPException, Depends, Request
from typing import List, Dict, Any
from app.database import get_db
from app.auth import get_current_user
from app.models import TopicCreate, QuestionCreate
from app.routes.api_admin import require_admin

router = APIRouter(prefix="/api/topics", tags=["topics"])

@router.get("/")
def list_topics(request: Request, module: str = None, task_number: int = None, include_inactive: bool = False):
    user = get_current_user(request)
    allow_inactive = include_inactive and user and user.get("role") == "teacher_admin"

    conn = get_db()
    cursor = conn.cursor()
    query = "SELECT * FROM topics WHERE 1=1"
    params = []
    if not allow_inactive:
        query += " AND is_active = 1"
    if module:
        query += " AND module_type = ?"
        params.append(module)
    if task_number:
        query += " AND task_number = ?"
        params.append(task_number)
    query += " ORDER BY week_number ASC, task_number ASC, id ASC"
    cursor.execute(query, params)
    topics = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return {"topics": topics}

@router.get("/{topic_id}")
def get_topic_detail(topic_id: int):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM topics WHERE id = ?", (topic_id,))
    topic = cursor.fetchone()
    if not topic:
        conn.close()
        raise HTTPException(status_code=404, detail="Topic not found")
    
    topic_dict = dict(topic)
    cursor.execute("SELECT * FROM questions WHERE topic_id = ? ORDER BY order_num ASC", (topic_id,))
    topic_dict["questions"] = [dict(q) for q in cursor.fetchall()]
    conn.close()
    return topic_dict

@router.post("/", dependencies=[Depends(require_admin)])
def create_topic(topic: TopicCreate):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
    INSERT INTO topics (module_type, task_number, title, week_number, scenario, document_b, prep_time_seconds, exam_time_seconds, min_words, max_words, difficulty, is_active)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        topic.module_type, topic.task_number, topic.title, topic.week_number,
        topic.scenario, topic.document_b, topic.prep_time_seconds, topic.exam_time_seconds,
        topic.min_words, topic.max_words, topic.difficulty, topic.is_active
    ))
    new_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return {"status": "success", "topic_id": new_id, "message": "Topic created successfully"}

@router.put("/{topic_id}", dependencies=[Depends(require_admin)])
def update_topic(topic_id: int, topic: TopicCreate):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
    UPDATE topics SET 
        module_type = ?, task_number = ?, title = ?, week_number = ?, 
        scenario = ?, document_b = ?, prep_time_seconds = ?, exam_time_seconds = ?, 
        min_words = ?, max_words = ?, difficulty = ?, is_active = ?
    WHERE id = ?
    """, (
        topic.module_type, topic.task_number, topic.title, topic.week_number,
        topic.scenario, topic.document_b, topic.prep_time_seconds, topic.exam_time_seconds,
        topic.min_words, topic.max_words, topic.difficulty, topic.is_active, topic_id
    ))
    conn.commit()
    conn.close()
    return {"status": "success", "message": "Topic updated"}

@router.patch("/{topic_id}/toggle", dependencies=[Depends(require_admin)])
def toggle_topic_active(topic_id: int):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT is_active FROM topics WHERE id = ?", (topic_id,))
    row = cursor.fetchone()
    if not row:
        conn.close()
        raise HTTPException(status_code=404, detail="Topic not found")
    new_state = 0 if row["is_active"] else 1
    cursor.execute("UPDATE topics SET is_active = ? WHERE id = ?", (new_state, topic_id))
    conn.commit()
    conn.close()
    return {"status": "success", "is_active": new_state}

@router.delete("/{topic_id}", dependencies=[Depends(require_admin)])
def delete_topic(topic_id: int):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM sessions WHERE topic_id = ?", (topic_id,))
    session_count = cursor.fetchone()[0]
    if session_count > 0:
        # Preserve historical student evaluations by archiving instead of violating FK constraint
        cursor.execute("UPDATE topics SET is_active = 0 WHERE id = ?", (topic_id,))
        conn.commit()
        conn.close()
        return {"status": "archived", "message": "Topic deactivated (past student sessions exist on it)"}

    cursor.execute("DELETE FROM questions WHERE topic_id = ?", (topic_id,))
    cursor.execute("DELETE FROM topics WHERE id = ?", (topic_id,))
    conn.commit()
    conn.close()
    return {"status": "success", "message": "Topic deleted"}

@router.post("/questions", dependencies=[Depends(require_admin)])
def add_question(q: QuestionCreate):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
    INSERT INTO questions (topic_id, category, question_french, follow_up_hints, order_num)
    VALUES (?, ?, ?, ?, ?)
    """, (q.topic_id, q.category, q.question_french, q.follow_up_hints, q.order_num))
    q_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return {"status": "success", "question_id": q_id}

@router.delete("/questions/{question_id}", dependencies=[Depends(require_admin)])
def delete_question(question_id: int):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM questions WHERE id = ?", (question_id,))
    conn.commit()
    conn.close()
    return {"status": "success", "message": "Question deleted"}

@router.post("/batch-questions/{topic_id}", dependencies=[Depends(require_admin)])
def batch_upload_questions(topic_id: int, payload: Dict[str, Any]):
    """Allow teacher to paste a block of questions or category lines easily"""
    lines = payload.get("text", "").splitlines()
    category = payload.get("category", "Général")
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute("SELECT MAX(order_num) FROM questions WHERE topic_id = ?", (topic_id,))
    max_order = cursor.fetchone()[0] or 0

    added = 0
    for line in lines:
        cleaned = line.strip()
        if not cleaned:
            continue
        # Check if line looks like a category header (e.g., 01 IDENTITÉ...)
        if cleaned.startswith("0") or cleaned.startswith("##") or "---" in cleaned:
            category = cleaned.replace("##", "").replace("---", "").strip()
            continue
        # Remove leading numbers like "01", "1.", etc.
        import re
        q_text = re.sub(r"^\d+[\.\-\s]+", "", cleaned)
        max_order += 1
        cursor.execute("""
        INSERT INTO questions (topic_id, category, question_french, follow_up_hints, order_num)
        VALUES (?, ?, ?, ?, ?)
        """, (topic_id, category, q_text, "Réponse directe + détail personnel + exemple simple.", max_order))
        added += 1

    conn.commit()
    conn.close()
    return {"status": "success", "added_count": added}

from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any

class TopicCreate(BaseModel):
    module_type: str # 'speaking' | 'writing'
    task_number: int # 1, 2, 3
    title: str
    week_number: int = 1
    scenario: Optional[str] = None
    document_b: Optional[str] = None
    prep_time_seconds: int = 0
    exam_time_seconds: int = 120
    min_words: int = 0
    max_words: int = 0
    difficulty: str = "Intermédiaire (B1-B2)"
    is_active: int = 1

class QuestionCreate(BaseModel):
    topic_id: int
    category: str
    question_french: str
    follow_up_hints: Optional[str] = None
    order_num: int = 1

class SpeakingTurnRequest(BaseModel):
    session_id: Optional[int] = None
    topic_id: int
    task_number: int
    conversation_history: List[Dict[str, Any]] # [{speaker: 'ai'|'student', text: '...'}]
    student_latest_text: str
    student_audio_duration: Optional[float] = 0.0
    is_silence_prompt: bool = False

class WritingSubmitRequest(BaseModel):
    user_id: int = 2
    topic_id: int
    task_number: int
    mode: str = "practice"
    text: str
    duration_seconds: int = 0

class SpeakingFinishRequest(BaseModel):
    user_id: int = 2
    topic_id: int
    task_number: int
    mode: str = "practice"
    duration_seconds: int = 0
    transcript: List[Dict[str, Any]]
    audio_base64: Optional[str] = None

class ManualEvaluationAdjust(BaseModel):
    evaluation_id: int
    score_out_of_20: float
    cefr_level: str
    nclc_score: int
    teacher_notes: Optional[str] = None

class SettingUpdate(BaseModel):
    examiner_prompt: Optional[str] = None
    openai_api_key: Optional[str] = None
    azure_speech_key: Optional[str] = None
    silence_seconds: Optional[str] = None

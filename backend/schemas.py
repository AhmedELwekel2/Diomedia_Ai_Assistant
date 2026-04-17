from pydantic import BaseModel, EmailStr
from typing import Optional, List
from datetime import datetime

# --- User Schemas ---
class UserCreate(BaseModel):
    email: EmailStr
    password: str
    full_name: str
    
class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserResponse(BaseModel):
    id: int
    email: EmailStr
    full_name: str
    role: str
    status: str
    created_at: datetime
    
    class Config:
        from_attributes = True

class UserStatusUpdate(BaseModel):
    status: str # 'approved' or 'rejected'

# --- Chat Schemas ---
class ChatMessageBase(BaseModel):
    role: str
    content: str

class ChatMessageCreate(BaseModel):
    content: str
    session_id: Optional[int] = None # If None, creating a new session

class ChatMessageResponse(BaseModel):
    id: int
    session_id: int
    role: str
    content: str
    created_at: datetime
    
    class Config:
        from_attributes = True

class ChatSessionResponse(BaseModel):
    id: int
    title: str
    created_at: datetime
    
    class Config:
        from_attributes = True

# --- Quiz Schemas ---
class QuizCreate(BaseModel):
    topic: str
    num_questions: int = 3
    
class QuizSubmission(BaseModel):
    topic: str
    score: int
    total_questions: int

class QuizResultResponse(BaseModel):
    id: int
    topic: str
    score: int
    total_questions: int
    created_at: datetime
    
    class Config:
        from_attributes = True

# --- Exam Schemas ---
class ExamQuestionBase(BaseModel):
    topic: str
    text: str
    options: List[str]
    correct_answer: int
    explanation: str

class ExamQuestionResponse(ExamQuestionBase):
    id: int
    exam_id: int
    
    class Config:
        from_attributes = True

class ExamBase(BaseModel):
    title: str
    status: str

class ExamResponse(ExamBase):
    id: int
    created_at: datetime
    questions: List[ExamQuestionResponse] = []
    
    class Config:
        from_attributes = True

class ExamListResponse(ExamBase):
    id: int
    created_at: datetime
    
    class Config:
        from_attributes = True

class ExamQuestionUpdate(BaseModel):
    text: Optional[str] = None
    options: Optional[List[str]] = None
    correct_answer: Optional[int] = None

class ExamStatusUpdate(BaseModel):
    status: str # 'published' or 'draft'

class ExamResultSubmit(BaseModel):
    score: int
    session_1_score: int
    session_2_score: int
    answers: dict # {question_id: selected_option_index}

class ExamResultResponse(BaseModel):
    id: int
    exam_id: int
    user_id: int
    score: int
    session_1_score: int
    session_2_score: int
    answers: Optional[dict] = None
    created_at: datetime
    
    class Config:
        from_attributes = True

class ExamSessionBase(BaseModel):
    id: int
    exam_id: int
    current_session: int
    session_1_answers: dict
    session_2_answers: dict
    status: str

    class Config:
        from_attributes = True

class ExamSessionUpdate(BaseModel):
    current_session: Optional[int] = None
    session_1_answers: Optional[dict] = None
    session_2_answers: Optional[dict] = None
    status: Optional[str] = None

class ExplainRequest(BaseModel):
    question_text: str
    options: List[str]
    student_answer: int
    correct_answer: int
    explanation: str

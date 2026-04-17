from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from openai import AzureOpenAI
import os
import json
from typing import List, Optional

import models, schemas, auth_utils
from auth_utils import get_db

router = APIRouter(prefix="/api/quiz", tags=["quiz"])

client = AzureOpenAI(
    api_key=os.environ.get("AZURE_OPENAI_API_KEY"),  
    api_version=os.environ.get("AZURE_OPENAI_API_VERSION"),
    azure_endpoint=os.environ.get("AZURE_OPENAI_ENDPOINT")
)
CHAT_DEPLOYMENT = os.environ.get("AZURE_OPENAI_CHAT_DEPLOYMENT", "gpt-5.3-chat")

@router.post("/generate")
def generate_quiz(
    quiz_request: schemas.QuizCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth_utils.get_current_student_user)
):
    """
    Generate a multiple choice quiz using Azure OpenAI based on a generic CFA topic.
    Returns JSON array of questions.
    """
    system_prompt = (
        f"You are an expert CFA Level 1 examiner. Generate exactly {quiz_request.num_questions} multiple choice questions for the given topic. "
        "Each question must have EXACTLY 3 options (A, B, C). "
        "Return the output STRICTLY as a raw JSON array adhering to this structure:\n"
        "[\n"
        "  {\n"
        '    "id": 1,\n'
        '    "text": "The question text?",\n'
        '    "options": ["Choice A", "Choice B", "Choice C"],\n'
        '    "correctAnswer": 0,\n'
        '    "explanation": "Why A is correct"\n'
        "  }\n"
        "]"
    )

    try:
        completion = client.chat.completions.create(
            model=CHAT_DEPLOYMENT,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": f"Generate a quiz on the topic: {quiz_request.topic}"}
            ]
        )
        
        raw_response = completion.choices[0].message.content
        
        # Clean markdown framing if AI outputs "```json ..."
        if raw_response.startswith("```json"):
            raw_response = raw_response.replace("```json", "", 1)
            raw_response = raw_response.rsplit("```", 1)[0]
        elif raw_response.startswith("```"):
            raw_response = raw_response.replace("```", "", 1)
            raw_response = raw_response.rsplit("```", 1)[0]
            
        quiz_data = json.loads(raw_response.strip())
        
        # Track Tokens: Create a silent chat session for this quiz generation
        chat_session = models.ChatSession(user_id=current_user.id, title=f"Generated Quiz: {quiz_request.topic}")
        db.add(chat_session)
        db.commit()
        db.refresh(chat_session)
        
        # Save the AI response as a message to be counted in token usage calculations
        ai_msg = models.ChatMessage(session_id=chat_session.id, role="assistant", content=raw_response)
        db.add(ai_msg)
        db.commit()
        
        return quiz_data
        
    except Exception as e:
        print(f"Quiz Generation Error: {e}")
        raise HTTPException(status_code=500, detail="Failed to generate quiz from AI provider")

@router.post("/submit", response_model=schemas.QuizResultResponse)
def submit_quiz_result(
    submission: schemas.QuizSubmission,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth_utils.get_current_student_user)
):
    new_result = models.QuizResult(
        user_id=current_user.id,
        topic=submission.topic,
        score=submission.score,
        total_questions=submission.total_questions
    )
    db.add(new_result)
    db.commit()
    db.refresh(new_result)
    return new_result

@router.get("/history")
def get_user_quiz_history(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth_utils.get_current_student_user)
):
    results = db.query(models.QuizResult).filter(models.QuizResult.user_id == current_user.id).all()
    return results

# ==========================================
# EXAM ROUTES (Student View)
# ==========================================

@router.get("/exams", response_model=List[schemas.ExamListResponse])
def get_published_exams(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth_utils.get_current_student_user)
):
    """Students can see all published Mock Exams."""
    return db.query(models.Exam).filter(models.Exam.status == "published").order_by(models.Exam.created_at.desc()).all()


@router.get("/exams/{exam_id}", response_model=schemas.ExamResponse)
def get_exam_for_student(
    exam_id: int, 
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth_utils.get_current_student_user)
):
    """Fetch the full 180 questions for the student to take."""
    exam = db.query(models.Exam).filter(models.Exam.id == exam_id, models.Exam.status == "published").first()
    if not exam:
        raise HTTPException(status_code=404, detail="Exam not found")
    return exam


@router.get("/exams/{exam_id}/session", response_model=Optional[schemas.ExamSessionBase])
def get_exam_session(
    exam_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth_utils.get_current_student_user)
):
    """Check if the student has an ongoing session for this exam."""
    return db.query(models.ExamSession).filter(
        models.ExamSession.exam_id == exam_id,
        models.ExamSession.user_id == current_user.id
    ).first()


@router.post("/exams/{exam_id}/start", response_model=schemas.ExamSessionBase)
def start_exam_session(
    exam_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth_utils.get_current_student_user)
):
    """Initialize a new exam session or return the existing one."""
    existing = db.query(models.ExamSession).filter(
        models.ExamSession.exam_id == exam_id,
        models.ExamSession.user_id == current_user.id
    ).first()
    
    if existing:
        return existing
        
    new_session = models.ExamSession(
        user_id=current_user.id,
        exam_id=exam_id
    )
    db.add(new_session)
    db.commit()
    db.refresh(new_session)
    return new_session


@router.put("/exams/{exam_id}/save", response_model=schemas.ExamSessionBase)
def save_exam_progress(
    exam_id: int,
    update: schemas.ExamSessionUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth_utils.get_current_student_user)
):
    """Save intermediate progress for a mock exam."""
    session = db.query(models.ExamSession).filter(
        models.ExamSession.exam_id == exam_id,
        models.ExamSession.user_id == current_user.id
    ).first()
    
    if not session:
        raise HTTPException(status_code=404, detail="No active session found")
        
    if update.current_session is not None:
        session.current_session = update.current_session
    if update.session_1_answers is not None:
        session.session_1_answers = update.session_1_answers
    if update.session_2_answers is not None:
        session.session_2_answers = update.session_2_answers
    if update.status is not None:
        session.status = update.status
        if update.status == 'session1_done':
            session.current_session = 2
        
    db.commit()
    db.refresh(session)
    return session


@router.post("/exams/{exam_id}/submit", response_model=schemas.ExamResultResponse)
def submit_exam_result(
    exam_id: int,
    submission: schemas.ExamResultSubmit,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth_utils.get_current_student_user)
):
    """Save the student's final exam score and full answers to the database."""
    exam = db.query(models.Exam).filter(models.Exam.id == exam_id).first()
    if not exam:
        raise HTTPException(status_code=404, detail="Exam not found")
        
    new_result = models.ExamResult(
        user_id=current_user.id,
        exam_id=exam.id,
        score=submission.score,
        session_1_score=submission.session_1_score,
        session_2_score=submission.session_2_score,
        answers=submission.answers
    )
    db.add(new_result)
    
    # Clean up the ongoing session
    db.query(models.ExamSession).filter(
        models.ExamSession.exam_id == exam_id,
        models.ExamSession.user_id == current_user.id
    ).delete()
    
    db.commit()
    db.refresh(new_result)
    return new_result

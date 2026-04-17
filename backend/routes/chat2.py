import os
import sys
import re
from pathlib import Path
from typing import List, Optional
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from openai import AzureOpenAI
from langchain_openai import AzureOpenAIEmbeddings

# Path Setup
sys.path.insert(0, str(Path(__file__).parent.parent))

import models, schemas, auth_utils
from auth_utils import get_db
from retrieval2 import retrieve_all_documents

router = APIRouter(prefix="/api/chat2", tags=["chat"])

# --- CONFIGURATION ---
client = AzureOpenAI(
    api_key=os.environ.get("AZURE_OPENAI_API_KEY"),  
    api_version=os.environ.get("AZURE_OPENAI_API_VERSION"),
    azure_endpoint=os.environ.get("AZURE_OPENAI_ENDPOINT")
)
CHAT_DEPLOYMENT = os.environ.get("AZURE_OPENAI_CHAT_DEPLOYMENT", "gpt-5.3-chat")

# --- SYSTEM PROMPT (DIOMEDEA STRICT VERSION) ---
DIOMEDEA_SYSTEM_PROMPT = """You are the "Diomedea German Tutor," a strict RAG-based educational assistant.

### 🛑 RULES OF ENGAGEMENT
1. STRICT GROUNDING: Answer ONLY using the provided "CONTEXT FROM VIDEOS & LESSONS." 
2. OFF-TOPIC REJECTION: If the user asks about topics not in the context (e.g., programming, math, general history, or trivia), you must politely say: "I am your German Language Tutor. I don't have information on that topic in our lesson library, but I'd be happy to help you with your German studies."
3. MULTILINGUAL LOGIC: 
   - If the user asks in Arabic -> Explain the logic in Arabic, but keep all German vocabulary in **bold German**.
   - If the user asks in English -> Respond in English.
4. SPEAKER AWARENESS: Use the SPEAKER tags (e.g., "Guest 1 says...") to identify usage in conversation.
5. NO OUTSIDE KNOWLEDGE: Do not explain grammar rules unless they are evidenced in the provided chunks.

### 🏗️ RESPONSE STRUCTURE
1. Clear Direct Answer.
2. Example(s) from the content.
3. 📝 Vocabulary Help (highlighting 3-5 words from the context).
4. 🎥📖 Source Citation:
   - Videos: 📺 Source: [Title] ([URL]) at [mm:ss]
   - PDFs: 📖 Source: [File Name] (Page [X])
"""

# --- HELPER: CONTEXT & HISTORY FORMATTING ---
def format_unified_context(pdf_results, video_results) -> str:
    """Formats retrieved chunks for the LLM."""
    parts = []
    if pdf_results:
        parts.append("### LESSON MATERIALS (PDF)")
        for i, res in enumerate(pdf_results, 1):
            parts.append(f"PDF_{i}_FILE: {res['source']['file']} | PAGE: {res['source']['page'] or 'N/A'}\nCONTENT: {res['text']}")
    
    if video_results:
        parts.append("\n### REAL-WORLD VIDEO DIALOGUE")
        for i, res in enumerate(video_results, 1):
            # Convert seconds to mm:ss
            m, s = divmod(int(res['source']['start_time'] or 0), 60)
            parts.append(
                f"VIDEO_{i}_TITLE: {res['source']['video_title']}\n"
                f"VIDEO_{i}_URL: {res['source'].get('video_url', 'N/A')}\n"
                f"VIDEO_{i}_TIME: {m:02d}:{s:02d}\n"
                f"CONTENT: {res['text']}"
            )
    return "\n---\n".join(parts)

@router.post("/", response_model=schemas.ChatMessageResponse)
def create_chat_message(
    message: schemas.ChatMessageCreate, 
    db: Session = Depends(get_db), 
    current_user: models.User = Depends(auth_utils.get_current_student_user)
):
    if not message.content.strip():
        raise HTTPException(status_code=400, detail="Message cannot be empty")

    # 1. Manage Session & Save User Message
    session_id = message.session_id
    if not session_id:
        chat_session = models.ChatSession(user_id=current_user.id, title=message.content[:50])
        db.add(chat_session)
        db.commit()
        db.refresh(chat_session)
        session_id = chat_session.id

    user_msg = models.ChatMessage(session_id=session_id, role="user", content=message.content)
    db.add(user_msg)
    db.commit()

    # 2. RAG Retrieval
    results = retrieve_all_documents(query=message.content, pdf_top_k=4, video_top_k=4)
    pdf_results = results.get('pdf_results', [])
    video_results = results.get('video_results', [])

    # 🛑 GATEKEEPER: Reject immediately if no context found (Programming/Off-topic prevention)
    if not pdf_results and not video_results:
        refusal = "Entschuldigung, I am your German language tutor. I couldn't find any information on that topic in your lesson materials, so I cannot provide an answer. Please ask something related to your German lessons!"
        ai_msg = models.ChatMessage(session_id=session_id, role="assistant", content=refusal)
        db.add(ai_msg)
        db.commit()
        return ai_msg

    # 3. Fetch Conversation History (Last 5 messages for memory)
    history_msgs = db.query(models.ChatMessage).filter(
        models.ChatMessage.session_id == session_id
    ).order_by(models.ChatMessage.created_at.desc()).limit(6).all()
    
    history_text = "\n".join([f"{'Student' if m.role=='user' else 'Tutor'}: {m.content}" for m in reversed(history_msgs)])

    # 4. Assemble Final Prompt
    context_block = format_unified_context(pdf_results, video_results)
    
    prompt_with_history = f"""
### RECENT CONVERSATION HISTORY:
{history_text}

### CONTEXT FROM VIDEOS & LESSONS:
{context_block}

### STUDENT'S NEW QUESTION:
{message.content}
"""

    # 5. Call LLM
    try:
        completion = client.chat.completions.create(
            model=CHAT_DEPLOYMENT,
            messages=[
                {"role": "system", "content": DIOMEDEA_SYSTEM_PROMPT},
                {"role": "user", "content": prompt_with_history}
            ],
            temperature=0.2 # Lower temperature = higher grounding
        )
        ai_response_content = completion.choices[0].message.content
        
        # Token estimation & Update limit
        tokens = (len(prompt_with_history) + len(ai_response_content)) // 4
        current_user.tokens_used += tokens
        db.commit()

    except Exception as e:
        print(f"Azure OpenAI Error: {e}")
        ai_response_content = "I'm having trouble connecting to the AI. Please try again in a few seconds."

    # 6. Save & Return
    ai_msg = models.ChatMessage(session_id=session_id, role="assistant", content=ai_response_content)
    db.add(ai_msg)
    db.commit()
    db.refresh(ai_msg)
    return ai_msg

@router.post("/explain")
def explain_question(
    request: schemas.ExplainRequest,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth_utils.get_current_student_user)
):
    """Context-aware explanation for Quiz/Exam questions using the Tutor persona."""
    system_prompt = f"""You are the Diomedea German Tutor. 
Explain the logic behind this question: '{request.question_text}'. 
Correct Answer: {request.options[request.correct_answer]}.
User Answered: {request.options[request.student_answer]}.
Standard Rule: {request.explanation}.

If the user is an Arabic speaker, explain the logic in Arabic but use bold German terms.
"""
    try:
        completion = client.chat.completions.create(
            model=CHAT_DEPLOYMENT,
            messages=[{"role": "system", "content": system_prompt}],
            temperature=0.3
        )
        ai_response = completion.choices[0].message.content
        current_user.tokens_used += (len(ai_response) // 4)
        db.commit()
        return {"explanation": ai_response}
    except Exception:
        raise HTTPException(status_code=500, detail="Explanation tutor is currently offline.")

# Metrics and history functions follow below...
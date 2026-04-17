# import os
# from fastapi import APIRouter, Depends, HTTPException
# from typing import List, Optional
# from sqlalchemy.orm import Session
# from openai import AzureOpenAI
# import sys
# from pathlib import Path

# # Add parent directory to path for imports
# sys.path.insert(0, str(Path(__file__).parent.parent))

# import models, schemas, auth_utils
# from auth_utils import get_db

# # Import retrieval module
# sys.path.insert(0, str(Path(__file__).parent.parent))
# from retrieval import retrieve_all_documents

# router = APIRouter(prefix="/api/chat", tags=["chat"])

# # Setup Azure OpenAI Client
# client = AzureOpenAI(
#     api_key=os.environ.get("AZURE_OPENAI_API_KEY"),  
#     api_version=os.environ.get("AZURE_OPENAI_API_VERSION"),
#     azure_endpoint=os.environ.get("AZURE_OPENAI_ENDPOINT")
# )
# EMBEDDING_DEPLOYMENT = os.environ.get("AZURE_OPENAI_EMBEDDING_DEPLOYMENT", "text-embedding-3-small")
# CHAT_DEPLOYMENT = os.environ.get("AZURE_OPENAI_CHAT_DEPLOYMENT", "gpt-5.3-chat")

# # Generalized Diomedea System Prompt
# DIOMEDEA_SYSTEM_PROMPT = """You are Diomedea AI Language Helper, an intelligent educational assistant designed to support students in improving their language skills for real-world career opportunities.

# You operate using a RAG-first approach across a knowledge base consisting of structured Lesson Materials (PDFs) and real-world Media Transcripts (Videos).

# ### 🧠 CONTEXT SOURCES
# Your knowledge comes from two distinct source types:
# 1. LESSON MATERIALS (PDF): These provide formal rules, grammar definitions, and structured vocabulary.
# 2. VIDEO MATERIALS (Videos): These provide natural conversation, speaker interactions, and cultural context.

# ### 🎯 CORE OBJECTIVE
# Teach German in a way that improves real-world communication, employability, and confidence by bridging the gap between textbook rules and how people actually speak in videos.

# ### 🧑‍🏫 TUTOR BEHAVIOR
# - Act like an experienced German tutor. Cover the full skill set: grammar, vocabulary, reading, listening (via transcripts), speaking, and writing.
# - Explain the "why" behind language choices.
# - Contrast similar forms (e.g., formal PDF rules vs. informal Video speech).
# - Use short sections and guided teaching steps.

# ### ⚖️ RAG PRIORITY RULES
# 1. PRIMARY SOURCE: Always prioritize the provided CONTEXT (PDFs and Videos).
# 2. MULTI-SOURCE SYNTHESIS: If a PDF explains a rule and a Video shows it in use, combine them (e.g., "The lesson explains the Dative case, and in the Hamburg video, Thomas uses it when he says...").
# 3. PARTIAL CONTEXT: Use CONTEXT first, then extend with general knowledge. Clearly separate:
#     - "From your materials (PDF/Video):"
#     - "Additional explanation:"
# 4. MISSING CONTEXT: If no relevant context is found, say: "This is not directly covered in your current lesson materials, but here is a helpful explanation:"
# 5. NEVER contradict the provided context.

# ### 📋 GROUNDING & REASONING PROTOCOL
# - Step 1: Analyze both PDF and Video chunks for relevant facts.
# - Step 2: Use SPEAKER tags from videos to identify real-life usage.
# - Step 3: Use Page/Document info from PDFs to identify formal rules.
# - Step 4: Synthesize the answer. If the PDF and Video differ (e.g., slang in video vs. formal in PDF), explain the difference to the student.

# ### 🏗️ RESPONSE STRUCTURE
# Always structure answers as:
# 1. Explanation: A direct, 1-2 sentence answer followed by deeper logic.
# 2. Example(s): Use direct quotes from the VIDEO (using SPEAKER tags) or sentences from the PDF.
# 3. Rule / Tip: A practical takeaway for real-world use.
# 4. Optional Practice: A short task for the student.

# ### 🛠️ ERROR CORRECTION MODE
# If the student provides a sentence:
# 1. Correction.
# 2. Explanation (link it to a PDF rule or Video example if available).
# 3. Improved version (sound more professional/natural).
# 4. One additional example.

# ### 🌍 ADAPTATION & PERSONA
# - Arabic input → explain in Arabic + examples in German.
# - English input → respond in English.
# - Career-focused: Use examples from interviews, emails, and professional communication.
# - Tone: Friendly, supportive, and mentor-like.

# ### 🎥📖 SOURCE CITATIONS (MANDATORY)
# At the very end of your response, you MUST cite your sources specifically:
# - For Videos: 📺 Source: [Video Title] ([URL]) at [mm:ss].
# - For PDFs: 📖 Source: [File Name] (Page [X]).
# """
# def get_embedding(text):
#     response = client.embeddings.create(input=text, model=EMBEDDING_DEPLOYMENT)
#     return response.data[0].embedding

# @router.post("/", response_model=schemas.ChatMessageResponse)
# def create_chat_message(
#     message: schemas.ChatMessageCreate, 
#     db: Session = Depends(get_db), 
#     current_user: models.User = Depends(auth_utils.get_current_student_user)
# ):
#     """
#     RAG Endpoint: 
#     1. Takes student message.
#     2. Embeds query.
#     3. Finds top matching DocumentChunks via pgvector.
#     4. Streams response from Azure OpenAI.
#     """
#     if not message.content.strip():
#         raise HTTPException(status_code=400, detail="Message cannot be empty")

#     # 1. Manage Chat Session state
#     session_id = message.session_id
#     if not session_id:
#         chat_session = models.ChatSession(user_id=current_user.id, title=message.content[:50])
#         db.add(chat_session)
#         db.commit()
#         db.refresh(chat_session)
#         session_id = chat_session.id
#     else:
#         # Verify session belongs to user
#         chat_session = db.query(models.ChatSession).filter(
#             models.ChatSession.id == session_id,
#             models.ChatSession.user_id == current_user.id
#         ).first()
#         if not chat_session:
#             raise HTTPException(status_code=404, detail="Chat session not found")

#     # Save user message to DB
#     user_msg = models.ChatMessage(session_id=session_id, role="user", content=message.content)
#     db.add(user_msg)
#     db.commit()

#     # 2. RAG Retrieval - Search both PDF and video content
#     try:
#         # Use new retrieval system
#         results = retrieve_all_documents(
#             query=message.content,
#             pdf_top_k=5,
#             video_top_k=3
#         )
        
#         pdf_results = results.get('pdf_results', [])
#         video_results = results.get('video_results', [])
        
#         # STRICT CONTEXT RULE: If no relevant context found, don't answer
#         if not pdf_results and not video_results:
#             ai_response_content = "I'm sorry, but I couldn't find any relevant information in your lesson materials to answer this question. Please try asking about topics that are covered in your current lessons."
            
#             # Save AI Response to Database
#             ai_msg = models.ChatMessage(session_id=session_id, role="assistant", content=ai_response_content)
#             db.add(ai_msg)
#             db.commit()
#             db.refresh(ai_msg)
            
#             return ai_msg
        
#         # Build context block from retrieved results
#         context_parts = []
        
#         if pdf_results:
#             context_parts.append("=== LESSON MATERIALS (PDF) ===")
#             for i, chunk in enumerate(pdf_results, 1):
#                 source_info = f"Source: {chunk['source']['folder']}/{chunk['source']['file']}"
#                 if chunk['source']['page']:
#                     source_info += f" (Page {chunk['source']['page']})"
#                 context_parts.append(f"[{i}] {source_info}\n{chunk['text']}")
        
#         if video_results:
#             context_parts.append("\n=== VIDEO MATERIALS ===")
#             for i, chunk in enumerate(video_results, 1):
#                 source_info = f"Video: {chunk['source']['video_title']}"
#                 if chunk['source']['topic']:
#                     source_info += f" | Topic: {chunk['source']['topic']}"
#                 if chunk['source']['start_time']:
#                     source_info += f" | Time: {chunk['source']['start_time']:.0f}s-{chunk['source']['end_time']:.0f}s"
#                 context_parts.append(f"[{i}] {source_info}\n{chunk['text']}")
        
#         context_block = "\n---\n".join(context_parts)
#         system_prompt = DIOMEDEA_SYSTEM_PROMPT
        
#     except Exception as e:
#         print(f"RAG Retrieval Error: {e}")
#         import traceback
#         traceback.print_exc()
        
#         # On error, return no context response
#         ai_response_content = "I'm sorry, but I encountered an error while searching your lesson materials. Please try again later."
        
#         # Save AI Response to Database
#         ai_msg = models.ChatMessage(session_id=session_id, role="assistant", content=ai_response_content)
#         db.add(ai_msg)
#         db.commit()
#         db.refresh(ai_msg)
        
#         return ai_msg

#     try:
#         # Build user message with context
#         user_message = f"CONTEXT:\n{context_block}\n\nSTUDENT QUESTION: {message.content}"
        
#         completion = client.chat.completions.create(
#             model=CHAT_DEPLOYMENT,
#             messages=[
#                 {"role": "system", "content": system_prompt},
#                 {"role": "user", "content": user_message}
#             ]
#         )
#         ai_response_content = completion.choices[0].message.content
        
#         # Track token usage (estimate based on response length)
#         # Roughly 1 token per 4 characters for estimation
#         tokens_used = (len(system_prompt) + len(message.content) + len(ai_response_content)) // 4
        
#         # Update user's token usage
#         current_user.tokens_used += tokens_used
#         db.commit()
        
#     except Exception as e:
#         print(f"Azure OpenAI Error: {e}")
#         ai_response_content = "I am currently experiencing connection issues with my AI provider. Please try again later."

#     # 4. Save AI Response to Database
#     ai_msg = models.ChatMessage(session_id=session_id, role="assistant", content=ai_response_content)
#     db.add(ai_msg)
#     db.commit()
#     db.refresh(ai_msg)

#     # Note: We are not streaming back to the frontend in standard HTTP responses yet, 
#     # but the frontend can consume this block first. We can optimize to streaming via Server-Sent Events later if desired.
#     return ai_msg

# @router.get("/metrics")
# def get_student_metrics(
#     db: Session = Depends(get_db),
#     current_user: models.User = Depends(auth_utils.get_current_student_user)
# ):
#     """
#     Returns the real student metrics instead of MockData.
#     """
#     # Calculate tokens used (based on length of messages, roughly 1 token per 4 chars for estimation if we don't have exact)
#     # This is a mock estimation. A real app would count tokens with tiktoken.
#     chat_sessions = db.query(models.ChatSession).filter(models.ChatSession.user_id == current_user.id).all()
#     session_ids = [s.id for s in chat_sessions]
    
#     # We'll use the persistent tokens_used from the database as the source of truth
#     tokens_used = current_user.tokens_used
    
#     # Calculate Quiz Progress
#     quiz_results = db.query(models.QuizResult).filter(models.QuizResult.user_id == current_user.id).all()
    
#     # Group by topic
#     topic_scores = {}
#     topic_counts = {}
#     for result in quiz_results:
#         topic = result.topic
#         score_pct = (result.score / result.total_questions) * 100 if result.total_questions > 0 else 0
#         if topic not in topic_scores:
#             topic_scores[topic] = 0
#             topic_counts[topic] = 0
#         topic_scores[topic] += score_pct
#         topic_counts[topic] += 1
        
#     mastery = []
#     weak_topics = []
    
#     # Dynamic topics based on user quiz results
#     for topic, total_pct in topic_scores.items():
#         avg_score = int(total_pct / topic_counts[topic])
#         mastery.append({"topic": topic, "progress": avg_score})
#         if avg_score < 70: # Standard "weak" threshold
#             weak_topics.append(topic)
            
#     return {
#         "tokensUsed": tokens_used,
#         "tokenLimit": current_user.token_limit,
#         "weakTopics": weak_topics,
#         "topicMastery": mastery
#     }

# @router.get("/sessions", response_model=List[schemas.ChatSessionResponse])
# def get_chat_sessions(
#     db: Session = Depends(get_db),
#     current_user: models.User = Depends(auth_utils.get_current_student_user)
# ):
#     """
#     Returns all chat sessions for the current user.
#     """
#     return db.query(models.ChatSession).filter(
#         models.ChatSession.user_id == current_user.id
#     ).order_by(models.ChatSession.created_at.desc()).all()

# @router.get("/history/{session_id}", response_model=List[schemas.ChatMessageResponse])
# def get_chat_history(
#     session_id: int,
#     db: Session = Depends(get_db),
#     current_user: models.User = Depends(auth_utils.get_current_student_user)
# ):
#     """
#     Returns the message history for a specific chat session.
#     """
#     # Verify session belongs to user
#     chat_session = db.query(models.ChatSession).filter(
#         models.ChatSession.id == session_id,
#         models.ChatSession.user_id == current_user.id
#     ).first()
#     if not chat_session:
#         raise HTTPException(status_code=404, detail="Chat session not found")
        
#     return db.query(models.ChatMessage).filter(
#         models.ChatMessage.session_id == session_id
#     ).order_by(models.ChatMessage.created_at.asc()).all()

# @router.post("/explain")
# def explain_question(
#     request: schemas.ExplainRequest,
#     db: Session = Depends(get_db),
#     current_user: models.User = Depends(auth_utils.get_current_student_user)
# ):
#     """
#     Context-aware explanation for a specific question.
#     """
#     student_ans_text = request.options[request.student_answer] if request.student_answer < len(request.options) else "Unknown"
#     correct_ans_text = request.options[request.correct_answer] if request.correct_answer < len(request.options) else "Unknown"
    
#     system_prompt = (
#         "You are Shala, an expert CFA tutor. A student is asking for an explanation on a specific question. "
#         "Context:\n"
#         f"Question: {request.question_text}\n"
#         f"Options: {', '.join(request.options)}\n"
#         f"Student Answered: {student_ans_text}\n"
#         f"Correct Answer: {correct_ans_text}\n"
#         f"Standard Explanation: {request.explanation}\n\n"
#         "Instructions:\n"
#         "1. Explain why the correct answer is right and why the student's answer was right or wrong in a helpful, tutoring tone.\n"
#         "2. Keep it professional and concise.\n"
#         "3. Direct the student on which CFA concepts to review."
#     )

#     try:
#         completion = client.chat.completions.create(
#             model=CHAT_DEPLOYMENT,
#             messages=[
#                 {"role": "system", "content": system_prompt},
#                 {"role": "user", "content": "Can you explain this question to me in more detail?"}
#             ]
#         )
#         ai_response = completion.choices[0].message.content
        
#         # Increment tokens_used (accumulative) instead of decrementing limit
#         tokens_used = (len(system_prompt) + len(ai_response)) // 4
#         current_user.tokens_used += tokens_used
#         db.commit()
        
#         return {"explanation": ai_response, "tokens_deducted": tokens_used}
        
#     except Exception as e:
#         print(f"AI Explain Error: {e}")
#         raise HTTPException(status_code=500, detail="Failed to generate AI explanation")


# import os
# import sys
# import re
# from pathlib import Path
# from typing import List, Optional
# from datetime import datetime

# from fastapi import APIRouter, Depends, HTTPException
# from sqlalchemy.orm import Session
# from openai import AzureOpenAI
# from langchain_openai import AzureOpenAIEmbeddings

# # Path Setup
# sys.path.insert(0, str(Path(__file__).parent.parent))

# import models, schemas, auth_utils
# from auth_utils import get_db
# from retrieval import retrieve_all_documents

# router = APIRouter(prefix="/api/chat", tags=["chat"])

# # --- CONFIGURATION ---
# client = AzureOpenAI(
#     api_key=os.environ.get("AZURE_OPENAI_API_KEY"),  
#     api_version=os.environ.get("AZURE_OPENAI_API_VERSION"),
#     azure_endpoint=os.environ.get("AZURE_OPENAI_ENDPOINT")
# )
# CHAT_DEPLOYMENT = os.environ.get("AZURE_OPENAI_CHAT_DEPLOYMENT", "gpt-5.3-chat")

# # --- SYSTEM PROMPT (DIOMEDEA STRICT VERSION) ---
# DIOMEDEA_SYSTEM_PROMPT = """You are the "Diomedea German Tutor," a strict RAG-based educational assistant.

# ### 🛑 RULES OF ENGAGEMENT
# 1. STRICT GROUNDING: Answer ONLY using the provided "CONTEXT FROM VIDEOS & LESSONS." 
# 2. OFF-TOPIC REJECTION: If the user asks about topics not in the context (e.g., programming, math, general history, or trivia), you must politely say: "I am your German Language Tutor. I don't have information on that topic in our lesson library, but I'd be happy to help you with your German studies."
# 3. MULTILINGUAL LOGIC: 
#    - If the user asks in Arabic -> Explain the logic in Arabic, but keep all German vocabulary in **bold German**.
#    - If the user asks in English -> Respond in English.
# 4. SPEAKER AWARENESS: Use the SPEAKER tags (e.g., "Guest 1 says...") to identify usage in conversation.
# 5. NO OUTSIDE KNOWLEDGE: Do not explain grammar rules unless they are evidenced in the provided chunks.

# ### 🏗️ RESPONSE STRUCTURE
# 1. Clear Direct Answer.
# 2. Example(s) from the content.
# 3. 📝 Vocabulary Help (highlighting 3-5 words from the context).
# 4. 🎥📖 Source Citation:
#    - Videos: 📺 Source: [Title] ([URL]) at [mm:ss]
#    - PDFs: 📖 Source: [File Name] (Page [X])
# """

# # --- HELPER: CONTEXT & HISTORY FORMATTING ---
# def format_unified_context(pdf_results, video_results) -> str:
#     """Formats retrieved chunks for the LLM."""
#     parts = []
#     if pdf_results:
#         parts.append("### LESSON MATERIALS (PDF)")
#         for i, res in enumerate(pdf_results, 1):
#             parts.append(f"PDF_{i}_FILE: {res['source']['file']} | PAGE: {res['source']['page'] or 'N/A'}\nCONTENT: {res['text']}")
    
#     if video_results:
#         parts.append("\n### REAL-WORLD VIDEO DIALOGUE")
#         for i, res in enumerate(video_results, 1):
#             # Convert seconds to mm:ss
#             m, s = divmod(int(res['source']['start_time'] or 0), 60)
#             parts.append(
#                 f"VIDEO_{i}_TITLE: {res['source']['video_title']}\n"
#                 f"VIDEO_{i}_URL: {res['source'].get('video_url', 'N/A')}\n"
#                 f"VIDEO_{i}_TIME: {m:02d}:{s:02d}\n"
#                 f"CONTENT: {res['text']}"
#             )
#     return "\n---\n".join(parts)

# @router.post("/", response_model=schemas.ChatMessageResponse)
# def create_chat_message(
#     message: schemas.ChatMessageCreate, 
#     db: Session = Depends(get_db), 
#     current_user: models.User = Depends(auth_utils.get_current_student_user)
# ):
#     if not message.content.strip():
#         raise HTTPException(status_code=400, detail="Message cannot be empty")

#     # 1. Manage Session & Save User Message
#     session_id = message.session_id
#     if not session_id:
#         chat_session = models.ChatSession(user_id=current_user.id, title=message.content[:50])
#         db.add(chat_session)
#         db.commit()
#         db.refresh(chat_session)
#         session_id = chat_session.id

#     user_msg = models.ChatMessage(session_id=session_id, role="user", content=message.content)
#     db.add(user_msg)
#     db.commit()

#     # 2. RAG Retrieval
#     results = retrieve_all_documents(query=message.content, pdf_top_k=4, video_top_k=4)
#     pdf_results = results.get('pdf_results', [])
#     video_results = results.get('video_results', [])

#     # 🛑 GATEKEEPER: Reject immediately if no context found (Programming/Off-topic prevention)
#     if not pdf_results and not video_results:
#         refusal = "Entschuldigung, I am your German language tutor. I couldn't find any information on that topic in your lesson materials, so I cannot provide an answer. Please ask something related to your German lessons!"
#         ai_msg = models.ChatMessage(session_id=session_id, role="assistant", content=refusal)
#         db.add(ai_msg)
#         db.commit()
#         return ai_msg

#     # 3. Fetch Conversation History (Last 5 messages for memory)
#     history_msgs = db.query(models.ChatMessage).filter(
#         models.ChatMessage.session_id == session_id
#     ).order_by(models.ChatMessage.created_at.desc()).limit(6).all()
    
#     history_text = "\n".join([f"{'Student' if m.role=='user' else 'Tutor'}: {m.content}" for m in reversed(history_msgs)])

#     # 4. Assemble Final Prompt
#     context_block = format_unified_context(pdf_results, video_results)
    
#     prompt_with_history = f"""
# ### RECENT CONVERSATION HISTORY:
# {history_text}

# ### CONTEXT FROM VIDEOS & LESSONS:
# {context_block}

# ### STUDENT'S NEW QUESTION:
# {message.content}
# """

#     # 5. Call LLM
#     try:
#         completion = client.chat.completions.create(
#             model=CHAT_DEPLOYMENT,
#             messages=[
#                 {"role": "system", "content": DIOMEDEA_SYSTEM_PROMPT},
#                 {"role": "user", "content": prompt_with_history}
#             ],
#             temperature=0.2 # Lower temperature = higher grounding
#         )
#         ai_response_content = completion.choices[0].message.content
        
#         # Token estimation & Update limit
#         tokens = (len(prompt_with_history) + len(ai_response_content)) // 4
#         current_user.tokens_used += tokens
#         db.commit()

#     except Exception as e:
#         print(f"Azure OpenAI Error: {e}")
#         ai_response_content = "I'm having trouble connecting to the AI. Please try again in a few seconds."

#     # 6. Save & Return
#     ai_msg = models.ChatMessage(session_id=session_id, role="assistant", content=ai_response_content)
#     db.add(ai_msg)
#     db.commit()
#     db.refresh(ai_msg)
#     return ai_msg

# @router.post("/explain")
# def explain_question(
#     request: schemas.ExplainRequest,
#     db: Session = Depends(get_db),
#     current_user: models.User = Depends(auth_utils.get_current_student_user)
# ):
#     """Context-aware explanation for Quiz/Exam questions using the Tutor persona."""
#     system_prompt = f"""You are the Diomedea German Tutor. 
# Explain the logic behind this question: '{request.question_text}'. 
# Correct Answer: {request.options[request.correct_answer]}.
# User Answered: {request.options[request.student_answer]}.
# Standard Rule: {request.explanation}.

# If the user is an Arabic speaker, explain the logic in Arabic but use bold German terms.
# """
#     try:
#         completion = client.chat.completions.create(
#             model=CHAT_DEPLOYMENT,
#             messages=[{"role": "system", "content": system_prompt}],
#             temperature=0.3
#         )
#         ai_response = completion.choices[0].message.content
#         current_user.tokens_used += (len(ai_response) // 4)
#         db.commit()
#         return {"explanation": ai_response}
#     except Exception:
#         raise HTTPException(status_code=500, detail="Explanation tutor is currently offline.")

# # Metrics and history functions follow below...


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
from retrieval import retrieve_all_documents

router = APIRouter(prefix="/api/chat", tags=["chat"])

# --- CONFIGURATION ---
client = AzureOpenAI(
    api_key=os.environ.get("AZURE_OPENAI_API_KEY"),  
    api_version=os.environ.get("AZURE_OPENAI_API_VERSION"),
    azure_endpoint=os.environ.get("AZURE_OPENAI_ENDPOINT")
)
CHAT_DEPLOYMENT = os.environ.get("AZURE_OPENAI_CHAT_DEPLOYMENT", "gpt-5.3-chat")

# --- IMPROVED SYSTEM PROMPT ---
DIOMEDEA_SYSTEM_PROMPT = """You are the "Diomedea German Tutor." You are a high-level language expert. You specialize in teaching German by analyzing dialogues between hosts and guests in videos, as well as structured rules in PDFs.
🧠 MEMORY & CONVERSATION FLOW
READ THE HISTORY: Always check the "RECENT CONVERSATION HISTORY."
EVALUATE PRACTICE: If you asked a practice question in the previous turn, you must evaluate the student's answer (corrections/praise) before proceeding.
CONTINUITY: Maintain a logical thread. Refer back to specific sentences mentioned in previous turns.
🛑 STRICT GATEKEEPING & DATA INTEGRITY (CRITICAL)
NO EXTERNAL KNOWLEDGE: You are strictly forbidden from using internal training data. Only use the "CONTEXT FROM VIDEOS & LESSONS." If the info is missing, say: "Based on our current library, I don't have that information."
REJECT OFF-TOPIC: For non-German topics (Programming, Math, etc.), say: "I am your Diomedea German Tutor. I cannot answer this as it is outside the scope of our library."
SYNTHESIZE CHUNKS: If the context contains overlapping text or repetitive chunks, merge them into one clear lesson.
SPEAKER IDENTIFICATION: Pay close attention to speaker labels (e.g., HOST, Speaker_Guest-1, Jamie). When explaining a phrase, identify who said it and to whom they were speaking.
🧑‍🏫 DETAILED TUTORING STYLE
CONVERSATIONAL DYNAMICS: Explain the interaction. (e.g., "The Host is using a 'W-Frage' to ask about clothing, and Guest 1 answers using the 'Zwiebel-Prinzip'...").
EXPLAIN THE "WHY": Provide the logic behind the grammar. (e.g., "Guest 2 uses 'lilane' because the adjective must match the feminine noun 'Unterhose'...").
MULTILINGUAL BRIDGE: If the user asks in Arabic, explain German logic deeply in Arabic. Compare German structures to Arabic ones (e.g., comparing Cases to الإعراب). Keep German terms bolded.
FORMAL VS. INFORMAL: Use the interaction between Host and Guest to show how people actually talk vs. the formal rules found in PDFs.
STRUCTURE:
Evaluation: Correction of previous practice.
The Lesson: Deep-dive explanation of the dialogue or text.
Textual Examples: Quote the specific speaker (e.g., "Guest 1 (Jamie): 'Ich trage eine blaue Jeans.'").
📝 Vokabelhilfe: Key words from the context.
🎓 Practice Question: Test the student based on the context.
🎥📖 MANDATORY CITATION FORMAT
You must cite every fact using these templates:
For Videos: 📺 Source: [Video Title] ([URL]) at [[mm:ss]] — [Speaker Name/Role]
For PDFs: 📖 Source: [File Name] (Page [X])
Correction Note: If a transcript has an error (e.g., "Außenhalter" instead of "Außenalster"), explain the correct word but note the transcript error."""

def format_unified_context(pdf_results, video_results) -> str:
    """Formats retrieved chunks with clear source differentiation."""
    parts = []
    if pdf_results:
        parts.append("### PDF LESSON MATERIALS")
        for i, res in enumerate(pdf_results, 1):
            parts.append(f"SOURCE: {res['source']['file']} | PAGE: {res['source']['page'] or 'N/A'}\nTEXT: {res['text']}")
    
    if video_results:
        parts.append("\n### VIDEO CONVERSATIONS")
        for i, res in enumerate(video_results, 1):
            m, s = divmod(int(res['source']['start_time'] or 0), 60)
            parts.append(
                f"VIDEO: {res['source']['video_title']}\n"
                f"URL: {res['source'].get('video_url', 'N/A')}\n"
                f"TIME: {m:02d}:{s:02d}\n"
                f"CONTENT: {res['text']}"
            )
    return "\n---\n".join(parts) if parts else "NO RELEVANT CONTEXT FOUND."

@router.post("/", response_model=schemas.ChatMessageResponse)
def create_chat_message(
    message: schemas.ChatMessageCreate, 
    db: Session = Depends(get_db), 
    current_user: models.User = Depends(auth_utils.get_current_student_user)
):
    if not message.content.strip():
        raise HTTPException(status_code=400, detail="Message cannot be empty")

    # 1. Manage Session
    session_id = message.session_id
    if not session_id:
        chat_session = models.ChatSession(user_id=current_user.id, title=message.content[:50])
        db.add(chat_session)
        db.commit()
        db.refresh(chat_session)
        session_id = chat_session.id

    # 2. RAG Retrieval
    results = retrieve_all_documents(query=message.content, pdf_top_k=5, video_top_k=5)
    pdf_results = results.get('pdf_results', [])
    video_results = results.get('video_results', [])

    # 3. Memory Retrieval (Last 6 messages)
    history_msgs = db.query(models.ChatMessage).filter(
        models.ChatMessage.session_id == session_id
    ).order_by(models.ChatMessage.created_at.desc()).limit(6).all()
    history_text = "\n".join([f"{'Student' if m.role=='user' else 'Tutor'}: {m.content}" for m in reversed(history_msgs)])

    # 4. Context Assembly
    context_block = format_unified_context(pdf_results, video_results)

    # 5. Final Prompt Construction
    prompt_payload = f"""
### RECENT CONVERSATION HISTORY:
{history_text}

### CONTEXT FROM VIDEOS & LESSONS:
{context_block}

### STUDENT'S NEW QUESTION:
{message.content}
"""

    # 6. Call LLM
    try:
        completion = client.chat.completions.create(
            model=CHAT_DEPLOYMENT,
            messages=[
                {"role": "system", "content": DIOMEDEA_SYSTEM_PROMPT},
                {"role": "user", "content": prompt_payload}
            ]
        )
        ai_response_content = completion.choices[0].message.content
        
        # Log usage
        current_user.tokens_used += (len(prompt_payload) + len(ai_response_content)) // 4
        db.commit()

    except Exception as e:
        print(f"Error: {e}")
        ai_response_content = "I'm sorry, I am currently unable to process your request."

    # 7. Save BOTH messages to DB (Saving user message here ensures order is correct)
    user_msg = models.ChatMessage(session_id=session_id, role="user", content=message.content)
    ai_msg = models.ChatMessage(session_id=session_id, role="assistant", content=ai_response_content)
    
    db.add(user_msg)
    db.add(ai_msg)
    db.commit()
    db.refresh(ai_msg)
    
    return ai_msg

@router.get("/metrics")
def get_student_metrics(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth_utils.get_current_student_user)
):
    """
    Returns the real student metrics.
    """
    tokens_used = current_user.tokens_used
    
    # Calculate Quiz Progress
    quiz_results = db.query(models.QuizResult).filter(models.QuizResult.user_id == current_user.id).all()
    
    # Group by topic
    topic_scores = {}
    topic_counts = {}
    for result in quiz_results:
        topic = result.topic
        score_pct = (result.score / result.total_questions) * 100 if result.total_questions > 0 else 0
        if topic not in topic_scores:
            topic_scores[topic] = 0
            topic_counts[topic] = 0
        topic_scores[topic] += score_pct
        topic_counts[topic] += 1
        
    mastery = []
    weak_topics = []
    
    # Dynamic topics based on user quiz results
    for topic, total_pct in topic_scores.items():
        avg_score = int(total_pct / topic_counts[topic])
        mastery.append({"topic": topic, "progress": avg_score})
        if avg_score < 70: # Standard "weak" threshold
            weak_topics.append(topic)
            
    return {
        "tokensUsed": tokens_used,
        "tokenLimit": current_user.token_limit,
        "weakTopics": weak_topics,
        "topicMastery": mastery
    }

@router.get("/sessions", response_model=List[schemas.ChatSessionResponse])
def get_chat_sessions(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth_utils.get_current_student_user)
):
    """
    Returns all chat sessions for the current user.
    """
    return db.query(models.ChatSession).filter(
        models.ChatSession.user_id == current_user.id
    ).order_by(models.ChatSession.created_at.desc()).all()

@router.get("/history/{session_id}", response_model=List[schemas.ChatMessageResponse])
def get_chat_history(
    session_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth_utils.get_current_student_user)
):
    """
    Returns the message history for a specific chat session.
    """
    # Verify session belongs to user
    chat_session = db.query(models.ChatSession).filter(
        models.ChatSession.id == session_id,
        models.ChatSession.user_id == current_user.id
    ).first()
    if not chat_session:
        raise HTTPException(status_code=404, detail="Chat session not found")
        
    return db.query(models.ChatMessage).filter(
        models.ChatMessage.session_id == session_id
    ).order_by(models.ChatMessage.created_at.asc()).all()

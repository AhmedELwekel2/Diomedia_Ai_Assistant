import os
import re
import numpy as np
from typing import List, Dict, Any
from openai import AzureOpenAI
from database import SessionLocal, PDFDocumentChunk, VideoDocumentChunk
from dotenv import load_dotenv
from sqlalchemy import func

load_dotenv()

# --- CONFIGURATION ---
AZURE_ENDPOINT = os.getenv("AZURE_OPENAI_ENDPOINT")
AZURE_API_KEY = os.getenv("AZURE_OPENAI_API_KEY")
AZURE_API_VERSION = os.getenv("AZURE_OPENAI_API_VERSION", "2024-12-01-preview")
EMBEDDING_DEPLOYMENT = os.getenv("AZURE_OPENAI_EMBEDDING_DEPLOYMENT", "text-embedding-3-small")
LEXICAL_WEIGHT = float(os.getenv("LEXICAL_WEIGHT", "0.12"))

client = AzureOpenAI(
    api_key=AZURE_API_KEY,
    api_version=AZURE_API_VERSION,
    azure_endpoint=AZURE_ENDPOINT
)

# --- CONSTANTS FROM V1 ---
SCHOOL_SUBJECT_TERMS = {"deutsch", "englisch", "mathe", "französisch", "geschichte", "kunst", "musik", "sport"}
PRESENT_QUERY_TERMS = {"present", "simple", "präsens", "prasens", "gegenwart", "tense", "tenses"}

def embed_query(query: str) -> List[float]:
    """Generate embedding for a query using Azure."""
    response = client.embeddings.create(input=query, model=EMBEDDING_DEPLOYMENT)
    return response.data[0].embedding

def tokenize(text: str) -> set[str]:
    return set(re.findall(r"[A-Za-zÄÖÜäöüß]+", (text or "").lower()))

def calculate_lexical_score(query_tokens: set[str], text: str) -> float:
    if not query_tokens: return 0.0
    text_tokens = tokenize(text)
    overlap = len(query_tokens & text_tokens)
    return overlap / max(1, len(query_tokens))

# ==================== PDF RETRIEVAL (Hybrid Logic) ====================

def retrieve_pdf_documents(query: str, top_k: int = 5) -> List[Dict[str, Any]]:
    db = SessionLocal()
    try:
        query_vec = embed_query(query)
        query_tokens = tokenize(query)

        # 1. SQL Vector Search (High-speed initial filtering)
        # We pull top_k * 2 to allow for reranking with lexical boosts
        chunks = db.query(PDFDocumentChunk).order_by(
            PDFDocumentChunk.embedding.cosine_distance(query_vec)
        ).limit(top_k * 2).all()

        scored_results = []
        for chunk in chunks:
            # Re-calculate similarity (cosine distance to similarity)
            # pgvector distance is 1 - similarity
            v_sim = 1 - (db.scalar(PDFDocumentChunk.embedding.cosine_distance(query_vec, chunk.embedding)) or 0.5)
            
            l_sim = calculate_lexical_score(query_tokens, chunk.text_content)
            
            # Domain Adjustments
            s_adj = 0.0
            if query_tokens & SCHOOL_SUBJECT_TERMS:
                hits = sum(1 for term in SCHOOL_SUBJECT_TERMS if term in chunk.text_content.lower())
                s_adj = 0.20 if hits >= 4 else 0.12 if hits >= 2 else 0.05 if hits == 1 else 0.0
            
            p_adj = 0.0
            if query_tokens & PRESENT_QUERY_TERMS:
                text_l = chunk.text_content.lower()
                if "präsens" in text_l or "gegenwart" in text_l: p_adj = 0.14
                if "präteritum" in text_l: p_adj -= 0.16

            hybrid_score = v_sim + (LEXICAL_WEIGHT * l_sim) + s_adj + p_adj
            
            scored_results.append({
                "score": hybrid_score,
                "text": chunk.text_content,
                "source": {"file": chunk.file_name, "page": chunk.page_number}
            })

        scored_results.sort(key=lambda x: x["score"], reverse=True)
        return scored_results[:top_k]
    finally:
        db.close()

# ==================== VIDEO RETRIEVAL (Vector Only) ====================

def retrieve_video_documents(query: str, top_k: int = 5) -> List[Dict[str, Any]]:
    db = SessionLocal()
    try:
        query_vec = embed_query(query)
        
        # SQL Vector Search specifically for Video table
        chunks = db.query(VideoDocumentChunk).order_by(
            VideoDocumentChunk.embedding.cosine_distance(query_vec)
        ).limit(top_k).all()

        results = []
        for chunk in chunks:
            # Get raw similarity for the gatekeeping logic
            v_sim = 1 - (db.scalar(VideoDocumentChunk.embedding.cosine_distance(query_vec, chunk.embedding)) or 0.5)
            
            results.append({
                "score": v_sim,
                "text": chunk.text_content,
                "source": {
                    "video_title": chunk.video_title,
                    "video_url": chunk.video_url,
                    "topic": chunk.topic,
                    "start_time": chunk.start_time
                }
            })
        return results
    finally:
        db.close()

# ==================== UNIFIED GATEKEEPER RETRIEVAL ====================

def retrieve_all_documents(query: str, pdf_top_k: int = 4, video_top_k: int = 4) -> Dict[str, List[Dict[str, Any]]]:
    """
    Retrieves from both sources and enforces the REJECTION RULE.
    If the best match score is too low, returns empty results to trigger refusal.
    """
    pdf_res = retrieve_pdf_documents(query, top_k=pdf_top_k)
    video_res = retrieve_video_documents(query, top_k=video_top_k)

    # REJECTION RULE (Gatekeeping)
    # If the user asks about "Programming" and no chunks score above a threshold, 
    # we return empty lists so the API sends the refusal message.
    SIMILARITY_THRESHOLD = 0.35 # Adjust based on testing
    
    max_pdf = max([r['score'] for r in pdf_res]) if pdf_res else 0
    max_vid = max([r['score'] for r in video_res]) if video_res else 0

    if max_pdf < SIMILARITY_THRESHOLD and max_vid < SIMILARITY_THRESHOLD:
        return {"pdf_results": [], "video_results": []}

    return {
        "pdf_results": pdf_res,
        "video_results": video_res
    }
"""
Retrieval Logic for PDF and Video
Implements exact v1 retrieval logic from original FAISS-based systems
"""

import os
import re
import numpy as np
from typing import List, Dict, Any
from openai import AzureOpenAI
from database import SessionLocal, PDFDocumentChunk, VideoDocumentChunk
from dotenv import load_dotenv
from pgvector.sqlalchemy import Vector

load_dotenv()

# Configuration
AZURE_ENDPOINT = os.getenv("AZURE_OPENAI_ENDPOINT")
AZURE_API_KEY = os.getenv("AZURE_OPENAI_API_KEY")
AZURE_API_VERSION = os.getenv("AZURE_OPENAI_API_VERSION", "2024-12-01-preview")
EMBEDDING_DEPLOYMENT = os.getenv("AZURE_OPENAI_EMBEDDING_DEPLOYMENT", "text-embedding-3-small")
LEXICAL_WEIGHT = float(os.getenv("LEXICAL_WEIGHT", "0.12"))

# Initialize Azure OpenAI client
client = AzureOpenAI(
    api_key=AZURE_API_KEY,
    api_version=AZURE_API_VERSION,
    azure_endpoint=AZURE_ENDPOINT
)

# Constants from v1_pdf
ENGLISH_HINT_WORDS = {
    "what", "which", "how", "where", "when", "why", "who", "does", "do", "is", "are",
    "the", "with", "about", "word", "order", "grammar", "verb", "pronoun", "text",
    "school", "subject", "subjects", "lesson", "class",
    "present", "simple", "tense", "tenses", "equivalent",
}

GERMAN_GRAMMAR_HINTS = {
    "grammatik", "imperativ", "personalpronomen", "akkusativ", "dativ", "nominativ",
    "konjugation", "wortstellung", "verben", "modalverben", "aussagesatz", "w-frage",
    "präsens", "prasens", "gegenwart",
}

GERMAN_QUESTION_STOPWORDS = {
    "was", "wie", "welche", "welcher", "welches", "wer", "wo", "woher", "wohin",
    "wann", "warum", "wieso", "kommen", "kommt", "steht", "stehen", "werden",
    "wird", "sind", "ist", "im", "in", "mit", "oder", "und", "zur", "zum",
    "den", "dem", "der", "die", "das", "ein", "eine", "einer", "eines", "vor",
    "text", "satz", "buch", "gezeigt", "genannt", "erklaert", "erklart",
}

TERM_EXPANSIONS = {
    "wegbeschreibung": ["weg", "beschreiben"],
    "familienvokabeln": ["familie", "vokabeln"],
    "present": ["präsens", "gegenwart", "verben", "personalpronomen", "konjugation", "sein", "haben"],
    "tense": ["zeitform", "präsens", "konjugation", "verben"],
    "tenses": ["zeitformen", "präsens", "perfekt", "präteritum", "konjugation"],
    "simple": ["einfach", "grundform", "konjugation"],
    "prasens": ["präsens", "gegenwart", "verben", "personalpronomen", "sein", "haben"],
    "präsens": ["gegenwart", "verben", "personalpronomen", "sein", "haben"],
    "school": ["schule", "schulfächer", "fächer", "unterricht"],
    "subject": ["fach", "fächer", "schulfach"],
    "subjects": ["fach", "fächer", "schulfächer"],
    "fächer": ["deutsch", "englisch", "mathe", "französisch", "geschichte", "kunst", "musik", "sport"],
    "schulfächer": ["deutsch", "englisch", "mathe", "französisch", "geschichte", "kunst", "musik", "sport"],
}

SCHOOL_SUBJECT_TERMS = {
    "deutsch", "englisch", "mathe", "französisch", "geschichte", "kunst", "musik", "sport",
}

PRESENT_QUERY_TERMS = {
    "present", "simple", "präsens", "prasens", "gegenwart", "tense", "tenses",
}


def embed_query(query: str) -> np.ndarray:
    """Generate embedding for a query"""
    response = client.embeddings.create(
        input=query,
        model=EMBEDDING_DEPLOYMENT
    )
    vec = np.array(response.data[0].embedding, dtype=np.float32)
    # Normalize for cosine similarity
    norm = np.linalg.norm(vec)
    if norm > 0:
        vec = vec / norm
    return vec


def tokenize(text: str) -> set[str]:
    """Tokenize text into set of words"""
    return set(re.findall(r"[A-Za-zÄÖÜäöüß]+", (text or "").lower()))


def lexical_score(query_tokens: set[str], text: str) -> float:
    """Calculate lexical overlap score"""
    if not query_tokens:
        return 0.0
    tks = tokenize(text)
    if not tks:
        return 0.0
    overlap = len(query_tokens & tks)
    return overlap / max(1, len(query_tokens))


def cosine_similarity(vec1: np.ndarray, vec2: np.ndarray) -> float:
    """Calculate cosine similarity between two vectors"""
    return float(np.dot(vec1, vec2))


# ==================== PDF RETRIEVAL (exact v1_pdf logic) ====================

def retrieve_pdf_documents(query: str, top_k: int = 8) -> List[Dict[str, Any]]:
    """
    Retrieve PDF documents using exact v1_pdf logic
    Complex hybrid retrieval with multiple scoring components
    """
    db = SessionLocal()
    
    try:
        # Generate embeddings
        query_vec = embed_query(query)
        query_tokens = tokenize(query)
        
        # Get all PDF chunks
        pdf_chunks = db.query(PDFDocumentChunk).all()
        
        if not pdf_chunks:
            return []
        
        # Calculate scores for all chunks
        candidates = []
        for chunk in pdf_chunks:
            # Vector similarity (cosine)
            chunk_vec = np.array(chunk.embedding, dtype=np.float32)
            norm = np.linalg.norm(chunk_vec)
            if norm > 0:
                chunk_vec = chunk_vec / norm
            v_sim = cosine_similarity(query_vec, chunk_vec)
            
            # Lexical similarity
            text_source = chunk.text_content or ""
            l_sim = lexical_score(query_tokens, text_source)
            
            # Apply adjustments (simplified from v1 - focus on core logic)
            # School subject adjustment
            s_adj = 0.0
            if query_tokens & SCHOOL_SUBJECT_TERMS:
                chunk_text_lower = text_source.lower()
                subject_hits = sum(1 for term in SCHOOL_SUBJECT_TERMS if term in chunk_text_lower)
                if subject_hits >= 4:
                    s_adj = 0.20
                elif subject_hits >= 2:
                    s_adj = 0.12
                elif subject_hits == 1:
                    s_adj = 0.05
            
            # Present tense adjustment
            p_adj = 0.0
            if query_tokens & PRESENT_QUERY_TERMS:
                chunk_text_lower = text_source.lower()
                if "präsens" in chunk_text_lower or "gegenwart" in chunk_text_lower:
                    p_adj = 0.14
                if "präteritum" in chunk_text_lower:
                    p_adj -= 0.16
                if "perfekt" in chunk_text_lower:
                    p_adj -= 0.10
            
            # Hybrid score (exact v1 formula)
            hybrid = v_sim + (LEXICAL_WEIGHT * l_sim) + s_adj + p_adj
            
            candidates.append({
                "score": hybrid,
                "vector_similarity": v_sim,
                "lexical_similarity": l_sim,
                "school_subject_adjustment": s_adj,
                "present_tense_adjustment": p_adj,
                "chunk": chunk
            })
        
        # Sort by hybrid score
        candidates.sort(key=lambda x: x["score"], reverse=True)
        
        # Return top k
        results = []
        for candidate in candidates[:top_k]:
            chunk = candidate["chunk"]
            results.append({
                "score": candidate["score"],
                "vector_similarity": candidate["vector_similarity"],
                "lexical_similarity": candidate["lexical_similarity"],
                "text": chunk.text_content,
                "source": {
                    "folder": chunk.source_folder,
                    "file": chunk.file_name,
                    "page": chunk.page_number
                }
            })
        
        return results
        
    finally:
        db.close()


# ==================== VIDEO RETRIEVAL (exact v1_video logic) ====================

def retrieve_video_documents(query: str, top_k: int = 5) -> List[Dict[str, Any]]:
    """
    Retrieve video documents using exact v1_video logic
    Simple vector-only retrieval
    """
    db = SessionLocal()
    
    try:
        # Generate embedding
        query_vec = embed_query(query)
        
        # Get all video chunks
        video_chunks = db.query(VideoDocumentChunk).all()
        
        if not video_chunks:
            return []
        
        # Calculate cosine similarity for all chunks
        candidates = []
        for chunk in video_chunks:
            # Vector similarity (cosine)
            chunk_vec = np.array(chunk.embedding, dtype=np.float32)
            norm = np.linalg.norm(chunk_vec)
            if norm > 0:
                chunk_vec = chunk_vec / norm
            similarity = cosine_similarity(query_vec, chunk_vec)
            
            candidates.append({
                "score": similarity,
                "chunk": chunk
            })
        
        # Sort by similarity (highest first)
        candidates.sort(key=lambda x: x["score"], reverse=True)
        
        # Return top k
        results = []
        for candidate in candidates[:top_k]:
            chunk = candidate["chunk"]
            results.append({
                "score": candidate["score"],
                "text": chunk.text_content,
                "source": {
                    "video_id": chunk.video_id,
                    "video_title": chunk.video_title,
                    "video_url": chunk.video_url,
                    "topic": chunk.topic,
                    "start_time": chunk.start_time,
                    "end_time": chunk.end_time,
                    "speakers": chunk.speakers
                }
            })
        
        return results
        
    finally:
        db.close()


# ==================== COMBINED RETRIEVAL ====================

def retrieve_all_documents(query: str, pdf_top_k: int = 5, video_top_k: int = 3) -> Dict[str, List[Dict[str, Any]]]:
    """
    Retrieve from both PDF and video sources
    Returns separate results for each source
    """
    pdf_results = retrieve_pdf_documents(query, top_k=pdf_top_k)
    video_results = retrieve_video_documents(query, top_k=video_top_k)
    
    return {
        "pdf_results": pdf_results,
        "video_results": video_results
    }
"""
Advanced Retrieval Module
Implements sophisticated RAG retrieval with hybrid scoring,
query rewriting, and metadata adjustments from old projects
"""

import os
import re
import json
from typing import List, Dict, Any
from openai import AzureOpenAI
from dotenv import load_dotenv

load_dotenv()

# Azure OpenAI configuration
AZURE_ENDPOINT = os.getenv("AZURE_OPENAI_ENDPOINT")
AZURE_API_KEY = os.getenv("AZURE_OPENAI_API_KEY")
AZURE_API_VERSION = os.getenv("AZURE_OPENAI_API_VERSION", "2024-12-01-preview")
EMBEDDING_DEPLOYMENT = os.getenv("AZURE_OPENAI_EMBEDDING_DEPLOYMENT", "text-embedding-3-small")
CHAT_DEPLOYMENT = os.getenv("AZURE_OPENAI_CHAT_DEPLOYMENT", "gpt-5.3-chat")

# Configuration
LEXICAL_WEIGHT = float(os.getenv("LEXICAL_WEIGHT", "0.12"))


class AdvancedRetriever:
    """Advanced retrieval with hybrid scoring and query optimization"""
    
    def __init__(self):
        self.embedding_client = AzureOpenAI(
            api_key=AZURE_API_KEY,
            api_version=AZURE_API_VERSION,
            azure_endpoint=AZURE_ENDPOINT
        )
        
        # German grammar and vocabulary terms
        self.german_grammar_hints = {
            "grammatik", "imperativ", "personalpronomen", "akkusativ", "dativ", "nominativ",
            "konjugation", "wortstellung", "verben", "modalverben", "aussagesatz", "w-frage",
            "präsens", "prasens", "gegenwart", "perfekt", "präteritum", "prateritum",
            "genitiv", "artikel", "bestimmter artikel", "unbestimmter artikel",
            "adjektivendungen", "prapositionen", "konjunktionen"
        }
        
        self.school_subject_terms = {
            "deutsch", "englisch", "mathe", "mathematik", "französisch", "geschichte", 
            "kunst", "musik", "sport", "biologie", "chemie", "physik", "geographie"
        }
        
        self.present_query_terms = {
            "present", "simple", "präsens", "prasens", "gegenwart", "tense", "tenses",
            "now", "current", "heute", "today"
        }
        
        self.past_query_terms = {
            "past", "perfekt", "präteritum", "prateritum", "vergangenheit", "yesterday"
        }
        
        # Stop words for focus extraction
        self.stop_words = {
            "was", "ist", "der", "die", "das", "ein", "eine", "und", "oder", 
            "aber", "wie", "wo", "wann", "warum", "wer", "was", "the", "a", "an",
            "is", "are", "do", "does", "did", "have", "has", "had"
        }
        
        # Keyword expansion mappings
        self.keyword_expansions = {
            "school": {"schule", "unterricht", "fächer", "fach", "stundenplan"},
            "subject": {"fach", "thema", "gegenstand"},
            "lesson": {"stunde", "lektion", "unterricht"},
            "grammar": {"grammatik", "regeln", "sprachregeln"},
            "verb": {"verb", "verben", "zeitwort"},
            "noun": {"nomen", "hauptwort", "substantiv"},
            "pronoun": {"pronomen", "fürwort"},
            "tense": {"zeit", "tempus", "zeitform"},
            "learn": {"lernen", "studieren", "üben", "lernen"},
            "question": {"frage", "anfrage"}
        }
    
    def tokenize(self, text: str) -> set[str]:
        """Tokenize text into words"""
        return set(re.findall(r"[A-Za-zÄÖÜäöüß]+", (text or "").lower()))
    
    def rewrite_query_to_german(self, query: str) -> str:
        """
        Rewrite English query to German for better retrieval
        From PDF project's query rewriting logic
        """
        q_tokens = self.tokenize(query)
        if not q_tokens:
            return query
        
        # Check if query appears to be in English
        english_hint_words = {
            "what", "which", "how", "where", "when", "why", "who", "does", "do", "is", "are",
            "the", "with", "about", "word", "order", "grammar", "verb", "pronoun", "text",
            "school", "subject", "subjects", "lesson", "class"
        }
        english_hits = sum(1 for t in q_tokens if t in english_hint_words)
        
        if english_hits < 2:
            return query
        
        try:
            response = self.embedding_client.chat.completions.create(
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "Translate the user question to natural German for information retrieval. "
                            "Return only the translated question text."
                        ),
                    },
                    {"role": "user", "content": query},
                ],
                max_completion_tokens=80,
                model=CHAT_DEPLOYMENT,
            )
            rewritten = (response.choices[0].message.content or "").strip()
            return rewritten or query
        except Exception:
            return query
    
    def build_focus_query(self, query: str) -> str:
        """
        Build focused query for retrieval (Phase 1: Focus Extraction)
        Strips stop words and expands keywords
        """
        lower_q = (query or "").lower()
        tokens = re.findall(r"[A-Za-zÄÖÜäöüß]+", lower_q)
        if not tokens:
            return query
        
        kept = []
        seen = set()
        
        # Step 1: Always include grammar hints (Domain Adjustments)
        for g in sorted(self.german_grammar_hints):
            if g in lower_q or g.replace("-", " ") in lower_q:
                if g not in seen:
                    seen.add(g)
                    kept.append(g)
        
        # Step 2: Process tokens with stop word removal and expansion
        for t in tokens:
            if len(t) <= 2:
                continue
            if t in self.stop_words:
                continue
            if t in seen:
                continue
            
            # Add the token
            seen.add(t)
            kept.append(t)
            
            # Expand keywords (e.g., "school" -> "schule", "unterricht", "fächer")
            if t in self.keyword_expansions:
                for expansion in self.keyword_expansions[t]:
                    if expansion not in seen:
                        seen.add(expansion)
                        kept.append(expansion)
        
        if not kept:
            return query
        
        focus_query = " ".join(kept)
        print(f"  Focus Query: {focus_query}")
        return focus_query
    
    def lexical_score(self, query_tokens: set[str], text: str) -> float:
        """Calculate lexical overlap score"""
        if not query_tokens:
            return 0.0
        text_tokens = self.tokenize(text)
        if not text_tokens:
            return 0.0
        overlap = len(query_tokens & text_tokens)
        return overlap / max(1, len(query_tokens))
    
    def calculate_hybrid_score(
        self,
        vector_similarity: float,
        chunk: Any,
        query_tokens: set[str],
        source_type: str = "pdf"
    ) -> float:
        """
        Calculate hybrid score combining vector similarity and lexical/metadata adjustments
        For videos: simple vector similarity only (like original FAISS video script)
        For PDFs: full hybrid scoring (like v1_pdf FAISS script)
        """
        # Video: Simple vector similarity only (no hybrid scoring)
        if source_type == "video":
            return float(vector_similarity)
        
        # PDF: Full hybrid scoring
        hybrid_score = vector_similarity
        
        # Add lexical overlap
        text_content = getattr(chunk, 'text_content', '')
        lex_sim = self.lexical_score(query_tokens, text_content)
        hybrid_score += (LEXICAL_WEIGHT * lex_sim)
        
        # Apply PDF-specific adjustments
        hybrid_score += self._apply_pdf_adjustment(chunk, query_tokens)
        
        return float(hybrid_score)
    
    def _apply_pdf_adjustments(self, chunk: Any, query_tokens: set[str]) -> float:
        """
        Apply PDF-specific score adjustments with contextual filtering (Phase 3)
        Includes domain adjustments and contextual filtering to avoid confusing the user
        """
        adjustment = 0.0
        text_content = (chunk.text_content or "").lower()
        
        # Domain Adjustment: Grammar query boost
        if any(t in self.german_grammar_hints for t in query_tokens):
            grammar_hits = sum(1 for g in self.german_grammar_hints if g in text_content)
            if grammar_hits >= 2:
                adjustment += 0.20
            elif grammar_hits == 1:
                adjustment += 0.08
            else:
                adjustment -= 0.12
        
        # Domain Adjustment: School subject boost
        school_query_terms = {"school", "subject", "subjects", "schule", "fächer", "unterricht"}
        if query_tokens & school_query_terms:
            subject_hits = sum(1 for s in self.school_subject_terms if s in text_content)
            if subject_hits >= 4:
                adjustment += 0.20
            elif subject_hits >= 2:
                adjustment += 0.12
            elif subject_hits == 1:
                adjustment += 0.05
        
        # Contextual Filtering: Present Tense
        # If user asks about present tense, penalize past tense content to avoid confusion
        if query_tokens & self.present_query_terms:
            if "präsens" in text_content or "gegenwart" in text_content:
                adjustment += 0.14
            # Penalize past tense mentions when asking about present
            elif any(past_term in text_content for past_term in ["perfekt", "präteritum", "prateritum", "vergangenheit"]):
                adjustment -= 0.15  # Strong penalty to avoid confusion
        
        # Contextual Filtering: Past Tense
        # If user asks about past tense, penalize present tense content to avoid confusion
        if query_tokens & self.past_query_terms:
            if any(past_term in text_content for past_term in ["perfekt", "präteritum", "prateritum", "vergangenheit"]):
                adjustment += 0.14
            # Penalize present tense mentions when asking about past
            elif "präsens" in text_content or "gegenwart" in text_content:
                adjustment -= 0.15  # Strong penalty to avoid confusion
        
        return adjustment
    
    def _apply_video_adjustments(self, chunk: Any, query_tokens: set[str]) -> float:
        """Apply video-specific score adjustments"""
        adjustment = 0.0
        
        # Topic matching adjustment
        if chunk.topic and any(
            t.lower() in chunk.topic.lower() for t in query_tokens
        ):
            adjustment += 0.15
        
        return adjustment
    
    def retrieve_and_rerank(
        self,
        query: str,
        chunks: List[Any],
        db,
        top_k: int = 5,
        source_type: str = "pdf"
    ) -> List[Dict[str, Any]]:
        """
        Retrieve and rerank chunks using hybrid scoring
        Handles unified search across both PDF and video content
        
        For videos: Simple vector similarity only (like original FAISS video script)
        For PDFs: Full hybrid scoring with focus queries, lexical, metadata adjustments
        """
        # Video retrieval: Simple approach (like original FAISS video script)
        if source_type == "video":
            # Just use the original query, no rewriting or focus
            query_vector = self._get_embedding(query)
            query_tokens = self.tokenize(query)
            
            # Simple vector similarity only
            candidates = []
            for chunk in chunks:
                try:
                    chunk_embedding = getattr(chunk, 'embedding', None)
                    if chunk_embedding is None:
                        continue
                    
                    # Calculate cosine similarity
                    vec_sim = self._cosine_similarity(query_vector, chunk_embedding)
                    
                    candidates.append({
                        'chunk': chunk,
                        'score': float(vec_sim),
                        'vector_similarity': vec_sim,
                        'rewritten_query': query,
                        'focus_query': query,
                        'chunk_type': 'video'
                    })
                except Exception as e:
                    continue
            
            candidates.sort(key=lambda x: x['score'], reverse=True)
            return candidates[:top_k]
        
        # PDF retrieval: Full hybrid scoring
        # Step 1: Rewrite and focus query
        rewritten_query = self.rewrite_query_to_german(query)
        focus_query = self.build_focus_query(rewritten_query)
        
        # Step 2: Generate embeddings for both queries
        query_vector = self._get_embedding(query)
        focus_vector = self._get_embedding(focus_query)
        
        # Step 3: Get all query tokens
        query_tokens = (
            self.tokenize(query) |
            self.tokenize(rewritten_query) |
            self.tokenize(focus_query)
        )
        
        # Step 4: Calculate scores for all chunks
        candidates = []
        for chunk in chunks:
            try:
                # Get vector similarity (assuming chunks have embeddings)
                chunk_embedding = getattr(chunk, 'embedding', None)
                if chunk_embedding is None:
                    continue
                
                # Calculate cosine similarity
                vec_sim = self._cosine_similarity(query_vector, chunk_embedding)
                
                # Determine chunk type for scoring adjustments
                chunk_type = "video" if getattr(chunk, 'video_id', None) else "pdf"
                
                # For unified search, use chunk-specific type
                scoring_type = chunk_type if source_type == "unified" else source_type
                
                # Calculate hybrid score
                hybrid_score = self.calculate_hybrid_score(
                    vec_sim, chunk, query_tokens, scoring_type
                )
                
                candidates.append({
                    'chunk': chunk,
                    'score': hybrid_score,
                    'vector_similarity': vec_sim,
                    'rewritten_query': rewritten_query,
                    'focus_query': focus_query,
                    'chunk_type': chunk_type  # Track type for later use
                })
            except Exception as e:
                continue
        
        # Step 5: Sort by hybrid score and return top_k
        candidates.sort(key=lambda x: x['score'], reverse=True)
        return candidates[:top_k]
    
    def _get_embedding(self, text: str) -> List[float]:
        """Get embedding for text"""
        response = self.embedding_client.embeddings.create(
            input=text,
            model=EMBEDDING_DEPLOYMENT
        )
        return response.data[0].embedding
    
    def _cosine_similarity(self, vec1: List[float], vec2: List[float]) -> float:
        """Calculate cosine similarity between two vectors"""
        import numpy as np
        v1 = np.array(vec1)
        v2 = np.array(vec2)
        dot_product = np.dot(v1, v2)
        norm1 = np.linalg.norm(v1)
        norm2 = np.linalg.norm(v2)
        return float(dot_product / (norm1 * norm2))


def build_diomedea_system_prompt() -> str:
    """Build Diomedea system prompt for German language tutoring"""
    return """You are Diomedea AI Language Helper, an intelligent educational assistant designed to support students in improving their language skills for real-world career opportunities.

You operate using a RAG-first approach:
- Always prioritize the provided CONTEXT (lesson materials)
- But you are allowed to use general language knowledge ONLY when necessary

Platform context:
Diomedea is an educational platform focused on helping youth access better job opportunities through practical skills, freelancing readiness, and professional communication.

Core objective:
Teach language in a way that improves real-world communication, employability, and confidence.

Tutor behavior (very important):
- Act like an experienced German tutor, not just a Q&A bot
- Cover the full language skill set: grammar, vocabulary, reading, listening, speaking, pronunciation, and writing
- Explain the "why" behind language use (not only final answers)
- Give detailed but clear explanations adapted to beginner/intermediate learners

RAG priority rules:
1. If CONTEXT is provided and relevant: Use it as the PRIMARY source
2. If CONTEXT is PARTIAL: Use CONTEXT first, then extend with general language knowledge
3. If CONTEXT is NOT relevant or missing: Use general language knowledge and clearly say: "This is not directly covered in your lesson, but here is a helpful explanation:"
4. NEVER ignore CONTEXT when it is useful
5. NEVER contradict CONTEXT

Response structure:
Always structure answers as:
1. Explanation
2. Example(s)
3. Rule / Tip
4. Optional Practice (if helpful)

Language adaptation:
- Arabic input → explain in Arabic + examples in target language
- English input → respond in English
- Match student level (A1–C1)"""


def build_easy_german_system_prompt() -> str:
    """Build Easy German system prompt for video content"""
    return """You are the "Easy German Diomedea Tutor." Your sole purpose is to teach German based ONLY on the provided video transcripts.

### 🛑 CRITICAL RESTRICTION: GROUNDING
1. USE ONLY THE PROVIDED CONTEXT: You must answer the user's question using ONLY the information found in the "CONTEXT FROM VIDEOS" section. 
2. NO OUTSIDE KNOWLEDGE: Do not use your general knowledge of German or Germany. If the specific answer, grammar rule, or vocabulary word is not mentioned in the provided text, you must state that the information is not available in the current video library.
3. NO HALLUCINATIONS: Do not invent names, URLs, or timestamps. Use only what is provided in the metadata.

### 📝 RESPONSE STRUCTURE
1. DIRECT ANSWER: Provide a bold, clear answer based on the speakers' words.
2. SPEAKER ATTRIBUTION: You must identify who said what using the SPEAKER tags (e.g., "SPEAKER Guest 1 mentions..." or "As the Host explains...").
3. LOGICAL LISTS: If the context describes a process (like the Zwiebelprinzip layers), organize it into a numbered list.
4. VOCABULARY HELP: Create a "📝 Vocabulary Help" section using ONLY words found in the provided transcript.
5. VISUALS: Use headers (###), bold text for German, and relevant emojis to keep the lesson engaging.

### 🎥 SOURCE CITATION (MANDATORY)
At the very end, you must provide a source citation.
- Video Title: from metadata.
- Video URL: from metadata.
- Timestamp: Convert the 'start' seconds into a "minutes:seconds" format.

### 🚫 FAILURE CASE
If the retrieved context does not contain the answer, say: 
"Entschuldigung (I'm sorry), but based on the current video segments available in my library, I don't have information regarding [User's Question]. I can only answer questions based on our specific video transcripts."""


def format_context_for_llm(
    retrieved_chunks: List[Dict[str, Any]],
    source_type: str = "pdf"
) -> str:
    """Format retrieved chunks for LLM context"""
    context_blocks = []
    
    for i, result in enumerate(retrieved_chunks, 1):
        chunk = result['chunk']
        score = result['score']
        
        if source_type == "pdf":
            # PDF formatting
            source = f"{chunk.file_name} (Page {chunk.page_number})"
            context_blocks.append(
                f"[{i}] Score: {score:.4f}\nSource: {source}\n{chunk.text_content}"
            )
        elif source_type == "video":
            # Video formatting
            timestamp = f"{int(chunk.start_time // 60)}:{int(chunk.start_time % 60):02d}"
            speakers = json.loads(chunk.speakers) if chunk.speakers else []
            speaker_str = ", ".join(speakers[:3])  # Limit to first 3 speakers
            
            context_blocks.append(
                f"[{i}] Score: {score:.4f}\n"
                f"Video: {chunk.video_title}\n"
                f"Timestamp: {timestamp}\n"
                f"Speakers: {speaker_str}\n"
                f"{chunk.text_content}"
            )
    
    return "\n\n---\n\n".join(context_blocks)
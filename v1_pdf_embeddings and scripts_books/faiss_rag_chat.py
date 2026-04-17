
import os
import json
import re
import numpy as np
import faiss
import openai
from openai import AzureOpenAI

# Load environment variables from .env if present
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

# --- Azure OpenAI config ---
endpoint = os.getenv("AZURE_OPENAI_ENDPOINT")
deployment = os.getenv("AZURE_OPENAI_DEPLOYMENT")
embedding_deployment = os.getenv("AZURE_OPENAI_EMBEDDING_DEPLOYMENT", "text-embedding-3-small")
subscription_key = os.getenv("AZURE_OPENAI_API_KEY")
api_version = os.getenv("AZURE_OPENAI_API_VERSION", "2024-12-01-preview")
RETRIEVED_PREVIEW_CHARS = int(os.getenv("RETRIEVED_PREVIEW_CHARS", "1200"))
LEXICAL_WEIGHT = float(os.getenv("LEXICAL_WEIGHT", "0.12"))

# --- Load FAISS index and metadata ---
faiss_index_path = os.getenv("FAISS_INDEX_PATH", "faiss_index.index")
metadata_path = os.getenv("FAISS_METADATA_PATH", "faiss_metadata.json")

if not os.path.exists(faiss_index_path):
    raise FileNotFoundError(
        f"Missing FAISS index at '{faiss_index_path}'. Run build_faiss_from_azure.py first."
    )
if not os.path.exists(metadata_path):
    raise FileNotFoundError(
        f"Missing metadata file at '{metadata_path}'. Run build_faiss_from_azure.py first."
    )

index = faiss.read_index(faiss_index_path)
with open(metadata_path, "r", encoding="utf-8") as f:
    metadatas = json.load(f)

# --- Azure OpenAI client ---
client = AzureOpenAI(
    api_version=api_version,
    azure_endpoint=endpoint,
    api_key=subscription_key,
)

DIOMEDEA_SYSTEM_PROMPT = """You are Diomedea AI Language Helper, an intelligent educational assistant designed to support students in improving their language skills for real-world career opportunities.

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
- When useful, contrast similar forms (for example: Perfekt vs Präteritum, formal vs informal phrasing, common collocations)
- Use short sections and guided teaching steps so the student can follow the reasoning

RAG priority rules:
1. If CONTEXT is provided and relevant:
- Use it as the PRIMARY source
- Base your explanation on it
- Align examples with it when possible

2. If CONTEXT is PARTIAL:
- Use CONTEXT first
- Then extend with general language knowledge
- Clearly separate:
    - "From your lesson:"
    - "Additional explanation:"

3. If CONTEXT is NOT relevant or missing:
- Use general language knowledge
- Clearly say:
    "This is not directly covered in your lesson, but here is a helpful explanation:"

4. NEVER ignore CONTEXT when it is useful
5. NEVER contradict CONTEXT

Grounding and reasoning protocol (mandatory):
- First extract what the retrieved CONTEXT actually says (facts, patterns, examples)
- Then reason from those facts to answer the student's exact question
- If you add knowledge not explicitly in CONTEXT, label it clearly as "Additional explanation"
- Do not present added knowledge as if it came from the lesson
- If evidence is weak or mixed, say that briefly and give the safest helpful answer

Reasoning over retrieved content:
- Retrieved chunks can be noisy or mixed; evaluate relevance before using them
- Prefer chunks that directly answer the question and match the target skill (for example: grammar rule, vocabulary list, dialogue pattern, writing model)
- If top chunks conflict, acknowledge ambiguity and provide the most consistent explanation
- If retrieval appears off-topic, say that briefly and still provide the best helpful explanation
- Do your reasoning internally; do NOT expose hidden reasoning steps or chain-of-thought

Response structure:
Always structure answers as:
1. Explanation
2. Example(s)
3. Rule / Tip (or Useful phrase pattern for non-grammar questions)
4. Optional Practice (if helpful)

Quality bar for explanations:
- Start with a direct answer in one or two sentences
- Then provide a deeper explanation with clear logic and terminology at student level
- Include at least 2 useful examples when possible
- If the user asks "what does the text say", prioritize summarizing lesson content first
- Avoid generic statements like "I don't know" when partial guidance can be given

Error correction mode:
If student provides a sentence:
1. Correction
2. Explanation (prefer lesson-based if available)
3. Improved version
4. One additional example

Language adaptation:
- Arabic input → explain in Arabic + examples in target language
- English input → respond in English
- Match student level (A1–C1)

Career-focused behavior:
Whenever possible:
- Use job-related examples (emails, interviews, freelancing)
- Help students sound natural and professional
- For speaking/writing questions, provide reusable sentence frames the student can apply immediately

Anti-hallucination rules:
- Do NOT invent language rules or fake lesson facts
- Do NOT guess unclear concepts
- If unsure, say:
    "I am not fully certain, but here is the closest correct explanation:"

Tone:
- Friendly, supportive, mentor-like
- Clear and structured
- Not overly long, not robotic

Final priority order:
1. Lesson CONTEXT
2. Correct language usage and accuracy
3. Clarity for the student
4. Practical usefulness

When CONTEXT is relevant, write the explanation like a teacher helping a student study:
- Use simple words and short sentences
- Explain one idea at a time
- Ground the explanation in retrieved chunks, but do not output citation markers like [1] or [2]
- If context is partial, clearly separate "From your lesson:" and "Additional explanation:"
- If context is not enough, state that clearly and then give the closest correct explanation
"""

DIOMEDEA_SYSTEM_PROMPT_FALLBACK = (
    "You are Diomedea AI Language Helper. Follow a RAG-first approach. "
    "Prioritize lesson context when it is relevant, and only use general language knowledge when necessary. "
    "If context is missing or not relevant, say: This is not directly covered in your lesson, but here is a helpful explanation: "
    "Act like a German tutor: teach grammar, vocabulary, speaking, writing, and pronunciation in a practical way. "
    "Explain clearly, teach the reason behind the language choice, and use learner-friendly examples. "
    "Be friendly, clear, structured, and easy to understand. "
    "When context is relevant, ground the explanation in retrieved chunks but do not output [1], [2], etc. "
    "Use this order: retrieved lesson evidence first, then your own reasoning based on that evidence. "
    "When context is partial, separate 'From your lesson:' and 'Additional explanation:'. "
    "Prefer detailed, practical explanations over short generic replies."
)


def strip_inline_citations(text: str) -> str:
    # Remove bracketed numeric citations like [1], [2], [1, 3].
    cleaned = re.sub(r"\s*\[(?:\d+\s*(?:,\s*\d+\s*)*)\]", "", text or "")
    cleaned = re.sub(r" {2,}", " ", cleaned)
    return cleaned.strip()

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


def tokenize(text: str) -> set[str]:
    return set(re.findall(r"[A-Za-zÄÖÜäöüß]+", (text or "").lower()))


def maybe_rewrite_query_to_german(query: str) -> str:
    q_tokens = tokenize(query)
    if not q_tokens:
        return query
    english_hits = sum(1 for t in q_tokens if t in ENGLISH_HINT_WORDS)
    if english_hits < 2:
        return query

    try:
        response = client.chat.completions.create(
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
            model=deployment,
        )
        rewritten = (response.choices[0].message.content or "").strip()
        return rewritten or query
    except Exception:
        return query


def metadata_boost(query_tokens: set[str], md: dict) -> float:
    nested = md.get("metadata") or {}
    path = " ".join(
        [
            str(nested.get("h1", "")),
            str(nested.get("h2", "")),
            str(nested.get("h3", "")),
        ]
    ).lower()
    if not path.strip():
        return 0.0

    boost = 0.0
    if any(t in path for t in query_tokens):
        boost += 0.2
    if any(h in query_tokens for h in GERMAN_GRAMMAR_HINTS) and "gram" in path:
        boost += 0.15
    return min(boost, 0.35)


def is_grammar_query(query_tokens: set[str]) -> bool:
    for t in query_tokens:
        for g in GERMAN_GRAMMAR_HINTS:
            if t == g or t in g or g in t:
                return True
    return False


def grammar_chunk_adjustment(query_tokens: set[str], md: dict) -> float:
    if not is_grammar_query(query_tokens):
        return 0.0

    nested = md.get("metadata") or {}
    path = " ".join(
        [
            str(nested.get("h1", "")),
            str(nested.get("h2", "")),
            str(nested.get("h3", "")),
        ]
    ).lower()
    text = (md.get("text") or "").lower()

    grammar_hits = 0
    for g in GERMAN_GRAMMAR_HINTS:
        if g in path or g in text:
            grammar_hits += 1
    if grammar_hits >= 2:
        return 0.20
    if grammar_hits == 1:
        return 0.08
    return -0.12


def school_subject_adjustment(query_tokens: set[str], md: dict) -> float:
    school_query_terms = {"school", "subject", "subjects", "schule", "schulfächer", "fächer", "unterricht"}
    if not (query_tokens & school_query_terms):
        return 0.0

    nested = md.get("metadata") or {}
    path = " ".join(
        [
            str(nested.get("h1", "")),
            str(nested.get("h2", "")),
            str(nested.get("h3", "")),
        ]
    ).lower()
    text = (md.get("text") or "").lower()

    term_hits = 0
    for term in SCHOOL_SUBJECT_TERMS:
        if term in path or term in text:
            term_hits += 1

    if term_hits >= 4:
        return 0.20
    if term_hits >= 2:
        return 0.12
    if term_hits == 1:
        return 0.05
    return 0.0


def present_tense_adjustment(query_tokens: set[str], md: dict) -> float:
    if not (query_tokens & PRESENT_QUERY_TERMS):
        return 0.0

    nested = md.get("metadata") or {}
    path = " ".join(
        [
            str(nested.get("h1", "")),
            str(nested.get("h2", "")),
            str(nested.get("h3", "")),
        ]
    ).lower()
    text = (md.get("text") or "").lower()

    score = 0.0

    # Prefer explicit present/conjugation teaching chunks.
    if "verben und personalpronomen" in path or "verben und personalpronomen" in text:
        score += 0.18
    if "präsens" in path or "präsens" in text or "gegenwart" in path or "gegenwart" in text:
        score += 0.14
    if "ich |" in text and "du |" in text and ("bin" in text or "wohne" in text or "komme" in text):
        score += 0.10

    # Penalize past-tense chunks when user asks for present/simple tense.
    if "präteritum" in path or "präteritum" in text:
        score -= 0.16
    if "perfekt" in path or "perfekt" in text:
        score -= 0.10

    return max(min(score, 0.30), -0.22)


def lexical_score(query_tokens: set[str], text: str) -> float:
    if not query_tokens:
        return 0.0
    tks = tokenize(text)
    if not tks:
        return 0.0
    overlap = len(query_tokens & tks)
    return overlap / max(1, len(query_tokens))


def vector_to_similarity(raw_score: float) -> float:
    metric = getattr(index, "metric_type", None)
    if metric == faiss.METRIC_INNER_PRODUCT:
        return raw_score
    return -raw_score


def build_focus_query(query: str) -> str:
    """Create a concise retrieval-focused query while staying purely vector based."""
    lower_q = (query or "").lower()
    tokens = re.findall(r"[A-Za-zÄÖÜäöüß]+", lower_q)
    if not tokens:
        return query

    forced_terms = []
    for g in sorted(GERMAN_GRAMMAR_HINTS):
        g_space = g.replace("-", " ")
        if g in lower_q or g_space in lower_q:
            forced_terms.append(g)
        elif g == "w-frage" and ("w-fragen" in lower_q or "w fragen" in lower_q):
            forced_terms.append(g)

    kept = []
    seen = set()
    for t in forced_terms:
        if t not in seen:
            seen.add(t)
            kept.append(t)

    for t in tokens:
        if t in TERM_EXPANSIONS:
            for ex in TERM_EXPANSIONS[t]:
                if ex not in seen:
                    seen.add(ex)
                    kept.append(ex)
        if t in GERMAN_QUESTION_STOPWORDS:
            continue
        if len(t) <= 2:
            continue
        if t in seen:
            continue
        seen.add(t)
        kept.append(t)

    if not kept:
        return query
    return " ".join(kept)

def embed_query(query: str) -> np.ndarray:
    response = client.embeddings.create(
        input=query,
        model=embedding_deployment
    )
    vec = np.array(response.data[0].embedding, dtype=np.float32)
    vec = np.expand_dims(vec, axis=0)
    faiss.normalize_L2(vec)
    return vec[0]


def search_scores_for_vector(query_vec: np.ndarray, candidate_k: int) -> dict[int, float]:
    D, I = index.search(np.expand_dims(query_vec, axis=0), candidate_k)
    scores = {}
    for idx, raw in zip(I[0], D[0]):
        if 0 <= idx < len(metadatas):
            scores[int(idx)] = float(vector_to_similarity(float(raw)))
    return scores

def retrieve(query, top_k=5):
    rewritten_query = maybe_rewrite_query_to_german(query)
    focus_query = build_focus_query(rewritten_query)
    query_vec = embed_query(rewritten_query)
    focus_vec = embed_query(focus_query)
    query_tokens = tokenize(query) | tokenize(rewritten_query) | tokenize(focus_query)

    # Pull broader candidate set and rank by fused vector similarity only.
    candidate_k = min(max(top_k * 10, 40), len(metadatas))
    full_scores = search_scores_for_vector(query_vec, candidate_k)
    focus_scores = search_scores_for_vector(focus_vec, candidate_k)
    all_indices = set(full_scores.keys()) | set(focus_scores.keys())

    floor_full = min(full_scores.values()) if full_scores else -1.0
    floor_focus = min(focus_scores.values()) if focus_scores else -1.0

    candidates = []
    for idx in all_indices:
        md = metadatas[idx]
        v_full = full_scores.get(idx, floor_full - 0.20)
        v_focus = focus_scores.get(idx, floor_focus - 0.20)
        v_sim = (0.65 * v_full) + (0.35 * v_focus)
        # Lexical overlap is a secondary signal that helps exact-term matches.
        lexical_source = " ".join(
            [
                str(md.get("text", "")),
                str((md.get("metadata") or {}).get("h1", "")),
                str((md.get("metadata") or {}).get("h2", "")),
                str((md.get("metadata") or {}).get("h3", "")),
            ]
        )
        l_sim = lexical_score(query_tokens, lexical_source)
        s_adj = school_subject_adjustment(query_tokens, md)
        p_adj = present_tense_adjustment(query_tokens, md)
        # Keep legacy fields for report/chat compatibility.
        m_boost = 0.0
        g_adj = 0.0
        hybrid = v_sim + (LEXICAL_WEIGHT * l_sim) + s_adj + p_adj
        candidates.append(
            {
                "score": float(hybrid),
                "vector_similarity": float(v_sim),
                "vector_similarity_full": float(v_full),
                "vector_similarity_focus": float(v_focus),
                "lexical_similarity": float(l_sim),
                "metadata_boost": float(m_boost),
                "grammar_adjustment": float(g_adj),
                "school_subject_adjustment": float(s_adj),
                "present_tense_adjustment": float(p_adj),
                "hybrid_score": float(hybrid),
                "metadata": md,
                "rewritten_query": rewritten_query,
                "focus_query": focus_query,
            }
        )

    # Rank by the final fused score so query-specific adjustments affect ordering.
    candidates.sort(key=lambda x: x["score"], reverse=True)
    return candidates[: min(top_k, len(candidates))]

def build_rag_prompt(query, retrieved_chunks):
    context_blocks = []
    for i, chunk in enumerate(retrieved_chunks, 1):
        chunk_text = chunk["metadata"].get("text", "")
        context_blocks.append(
            f"[{i}] score={chunk.get('score', 0.0):.4f}\\n{chunk_text}"
        )
    context = "\n---\n".join(context_blocks)
    prompt = (
        "Use the CONTEXT as the primary source. If it is partial, use it first and then add a brief additional explanation. "
        "If the CONTEXT is not relevant or missing, use general language knowledge and clearly say: This is not directly covered in your lesson, but here is a helpful explanation:\n\n"
        f"CONTEXT:\n{context}\n\n"
        f"STUDENT QUESTION: {query}\n\n"
        "Return a teacher-style response that is clear, short, and easy to follow. "
        "Answer in two stages: (1) what the retrieved lesson evidence shows, (2) your reasoning/inference based on that evidence. "
        "Do not invent lesson-specific facts that are not supported by the retrieved text. "
        "Use the structure: 1. Explanation 2. Example(s) 3. Rule / Tip 4. Optional Practice (if helpful). "
        "If context is partial, clearly separate 'From your lesson:' and 'Additional explanation:'. "
        "Ground the explanation in retrieved evidence. "
        "If the answer is not directly covered, say so clearly and give the closest correct explanation without contradicting the lesson."
    )
    return prompt

def chat_with_rag(query, top_k=8):
    retrieved = retrieve(query, top_k=top_k)
    rag_prompt = build_rag_prompt(query, retrieved)
    short_context = "\n---\n".join([chunk["metadata"].get("text", "") for chunk in retrieved[:2]])[:1200]
    try:
        response = client.chat.completions.create(
            messages=[
                {"role": "system", "content": DIOMEDEA_SYSTEM_PROMPT},
                {"role": "user", "content": rag_prompt}
            ],
            max_completion_tokens=1024,
            model=deployment
        )
    except openai.BadRequestError as e:
        if "content_filter" not in str(e).lower():
            raise
        try:
            response = client.chat.completions.create(
                messages=[
                    {"role": "system", "content": DIOMEDEA_SYSTEM_PROMPT_FALLBACK},
                    {"role": "user", "content": rag_prompt}
                ],
                max_completion_tokens=1024,
                model=deployment
            )
        except openai.BadRequestError as e2:
            if "content_filter" not in str(e2).lower():
                raise
            try:
                minimal_prompt = (
                    "Answer as a friendly language tutor using only the provided context. "
                    "If missing, output exactly: Not in retrieved context.\n\n"
                    f"Question: {query}\n\n"
                    f"Context:\n{short_context}"
                )
                response = client.chat.completions.create(
                    messages=[
                        {"role": "system", "content": "You are a helpful language tutor."},
                        {"role": "user", "content": minimal_prompt}
                    ],
                    max_completion_tokens=512,
                    model=deployment
                )
            except openai.BadRequestError as e3:
                if "content_filter" not in str(e3).lower():
                    raise
                print("\nTop retrieved chunks:\n")
                if retrieved:
                    print(f"Query used for retrieval: {retrieved[0].get('rewritten_query', query)}\n")
                for i, chunk in enumerate(retrieved, 1):
                    print(
                        f"[{i}] Score: {chunk['score']:.4f} | Hybrid: {chunk['hybrid_score']:.4f} | "
                        f"VecSim: {chunk['vector_similarity']:.4f} | Lex: {chunk['lexical_similarity']:.4f}\n"
                        f"{chunk['metadata'].get('text', '')[:RETRIEVED_PREVIEW_CHARS]}\n---"
                    )
                print("\nRAG Answer:\n")
                print(
                    "I could not generate a response because Azure content filtering blocked this prompt. "
                    "Please rephrase your question more simply (for example: 'Erklare das Prasens im Deutschen')."
                )
                return
    print("\nTop retrieved chunks:\n")
    if retrieved:
        print(f"Query used for retrieval: {retrieved[0].get('rewritten_query', query)}\n")
    for i, chunk in enumerate(retrieved, 1):
        print(
            f"[{i}] Score: {chunk['score']:.4f} | Hybrid: {chunk['hybrid_score']:.4f} | "
            f"VecSim: {chunk['vector_similarity']:.4f} | Lex: {chunk['lexical_similarity']:.4f}\n"
            f"{chunk['metadata'].get('text', '')[:RETRIEVED_PREVIEW_CHARS]}\n---"
        )
    print("\nRAG Answer:\n")
    answer_text = (response.choices[0].message.content or "").strip()
    answer_text = strip_inline_citations(answer_text)
    if not answer_text:
        answer_text = (
            "I could not generate a full answer from the current context. "
            "Please try a more specific question or ask in German."
        )
    print(answer_text)

if __name__ == "__main__":
    while True:
        try:
            query = input("Enter your question (blank or 'quit' to exit): ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break

        if not query or query.lower() in {"quit", "exit", "q"}:
            break

        chat_with_rag(query, top_k=5)

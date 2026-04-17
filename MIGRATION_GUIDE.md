# Migration Guide: FAISS to pgvector with Unified Chat

This guide explains how to migrate your existing FAISS-based embeddings to PostgreSQL pgvector and use the unified chat system that searches both PDF and video content.

## Overview

The migration moves your embeddings from:
- **PDFs**: `v1_pdf_embeddings and scripts_books/` → PostgreSQL pgvector
- **Videos**: `v1_vedios_embeddings and script/` → PostgreSQL pgvector

The new system provides:
- ✅ Unified search across both PDF and video content
- ✅ Advanced retrieval with hybrid scoring (vector + lexical + metadata)
- ✅ Automatic query rewriting and optimization
- ✅ Context-aware LLM responses
- ✅ Persistent vector storage in PostgreSQL

## Prerequisites

1. **PostgreSQL with pgvector extension installed**
2. **Azure OpenAI credentials** configured in `.env` file
3. **Python dependencies** installed (see `backend/requirements.txt`)

## Step 1: Database Setup

Ensure your PostgreSQL database has the pgvector extension:

```sql
-- Connect to your database
\c shala_database

-- Enable pgvector extension
CREATE EXTENSION IF NOT EXISTS vector;
```

## Step 2: Run PDF Migration

Migrate PDF embeddings from FAISS to pgvector:

```bash
# From the project root directory
cd backend
python migration/migrate_pdf_faiss_to_pgvector.py
```

**What this does:**
- Loads FAISS index and metadata from `v1_pdf_embeddings and scripts_books/`
- Extracts vectors and metadata for each chunk
- Stores them in `DocumentChunk` table with:
  - `source_folder`, `file_name`, `page_number`
  - `text_content`, `embedding` (pgvector)
  - German language metadata for advanced retrieval

## Step 3: Run Video Migration

Migrate video embeddings from FAISS to pgvector:

```bash
python migration/migrate_video_faiss_to_pgvector.py
```

**What this does:**
- Loads FAISS index and metadata from `v1_vedios_embeddings and script/`
- Extracts vectors and metadata for each transcript segment
- Stores them in `DocumentChunk` table with:
  - `video_id`, `video_title`, `video_url`
  - `start_time`, `end_time`, `speakers`
  - `topic` metadata for better retrieval
  - `text_content`, `embedding` (pgvector)

## Step 4: Verify Migration

Check that chunks were successfully migrated:

```python
from database import SessionLocal, DocumentChunk

db = SessionLocal()

# Count total chunks
total_chunks = db.query(DocumentChunk).count()
print(f"Total chunks: {total_chunks}")

# Count PDF chunks
pdf_chunks = db.query(DocumentChunk).filter(
    DocumentChunk.video_id.is_(None)
).count()
print(f"PDF chunks: {pdf_chunks}")

# Count video chunks
video_chunks = db.query(DocumentChunk).filter(
    DocumentChunk.video_id.isnot(None)
).count()
print(f"Video chunks: {video_chunks}")

db.close()
```

## Step 5: Start the Backend Server

```bash
# From project root
cd backend
uvicorn main:app --reload
```

## Step 6: Test Unified Chat

The chat endpoint now automatically searches both PDF and video content:

```bash
curl -X POST http://localhost:8000/api/chat/ \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "content": "What is the Präsens tense in German?",
    "session_id": null
  }'
```

**How it works:**

1. **Unified Search**: Searches across ALL chunks (PDF + video)
2. **Advanced Retrieval**: Uses hybrid scoring:
   - Vector similarity (primary)
   - Lexical overlap (word matching)
   - Metadata adjustments (grammar, topics, etc.)
3. **Query Optimization**: 
   - Rewrites English queries to German
   - Builds focused queries for better retrieval
4. **Context Selection**: Automatically chooses the best system prompt:
   - **Diomedea prompt** for PDF-heavy results
   - **Easy German prompt** for video-heavy results
   - **Mixed handling** for balanced results
5. **LLM Response**: Generates context-aware answer

## Advanced Features

### 1. Query Rewriting

The system automatically rewrites English queries to German:

**Input:** "How do I use the present tense in German?"
**Rewritten:** "Wie benutze ich das Präsens im Deutschen?"

This improves retrieval accuracy for German content.

### 2. Hybrid Scoring

Each chunk receives a composite score:

```
hybrid_score = vector_similarity 
             + (lexical_weight × lexical_overlap)
             + metadata_adjustments
```

**Metadata Adjustments:**
- **PDF**: Grammar hints, school subjects, tense matching
- **Video**: Topic matching, speaker attribution

### 3. Smart Context Formatting

The retrieved context is formatted differently based on content type:

**PDF Context:**
```
[1] Score: 0.8542
Source: german_grammar.pdf (Page 23)
Das Präsens wird verwendet, um Gegenwart zu beschreiben...
```

**Video Context:**
```
[1] Score: 0.8123
Video: A1 German Grammar
Timestamp: 12:34
Speakers: Host, Guest 1
Das Präsens ist wichtig für die Grundlagen...
```

## Troubleshooting

### Issue: FAISS index not found
**Solution:** Check the paths in migration scripts match your actual folder structure.

### Issue: Embedding dimension mismatch
**Solution:** Ensure your pgvector column dimension matches your embedding model (typically 1536 for text-embedding-3-small).

### Issue: Low retrieval quality
**Solution:**
- Check that embeddings are correctly migrated
- Verify vector similarity scores in logs
- Adjust `LEXICAL_WEIGHT` in `.env` file
- Review metadata adjustments in `advanced_retrieval.py`

### Issue: Re-embedding takes too long
**Solution:** The scripts use batch processing. You can adjust batch sizes in the migration scripts.

## Architecture

### Database Schema

```python
class DocumentChunk(Base):
    id: int
    source_folder: str          # "pdf_German" or "video_123"
    file_name: str
    page_number: Optional[int]  # NULL for videos
    video_id: Optional[str]     # NULL for PDFs
    video_title: Optional[str]
    video_url: Optional[str]
    topic: Optional[str]
    start_time: Optional[float] # Videos only
    end_time: Optional[float]   # Videos only
    speakers: Optional[str]     # JSON array
    text_content: str
    embedding: Vector(1536)     # pgvector
```

### API Endpoints

- `POST /api/chat/` - Unified chat (searches both PDF and video)
- `GET /api/chat/sessions` - List chat sessions
- `GET /api/chat/history/{session_id}` - Get session history
- `GET /api/chat/metrics` - Get student metrics

### File Structure

```
backend/
├── advanced_retrieval.py       # Hybrid scoring & query optimization
├── database.py                 # Database models & pgvector setup
├── routes/
│   └── chat.py                 # Unified chat endpoint
└── migration/
    ├── migrate_pdf_faiss_to_pgvector.py
    └── migrate_video_faiss_to_pgvector.py
```

## Benefits of Unified Approach

1. **Simpler User Experience**: Single chat interface for all content
2. **Better Retrieval**: Hybrid scoring combines multiple signals
3. **Automatic Optimization**: Query rewriting and focus queries
4. **Context Awareness**: Different prompts for different content types
5. **Scalability**: PostgreSQL handles large datasets better than FAISS files
6. **Persistence**: Data stored in database, not separate files
7. **Real-time Updates**: Add new content without rebuilding indices

## Next Steps

1. **Migrate your data**: Run both migration scripts
2. **Test retrieval**: Try various queries about German grammar
3. **Monitor performance**: Check retrieval quality and response times
4. **Fine-tune parameters**: Adjust weights and prompts as needed
5. **Scale up**: Add more PDF and video content as needed

## Support

If you encounter issues:
1. Check the console logs for error messages
2. Verify your `.env` configuration
3. Ensure pgvector extension is enabled
4. Review migration script outputs

For questions or improvements, refer to:
- `backend/advanced_retrieval.py` - Retrieval logic
- `backend/routes/chat.py` - API implementation
- `backend/migration/` - Migration scripts
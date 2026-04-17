#!/usr/bin/env python3
"""
Migration Script: Video FAISS Embeddings to pgvector
Migrates video transcript embeddings from FAISS to PostgreSQL pgvector
"""

import os
import sys
import json
import faiss
import numpy as np
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from database import SessionLocal, VideoDocumentChunk
from dotenv import load_dotenv
from openai import AzureOpenAI

load_dotenv()

# Configuration
FAISS_INDEX_PATH = "../../v1_vedios_embeddings and script/faiss_embeddings/german_learning.faiss"
FAISS_METADATA_PATH = "../../v1_vedios_embeddings and script/faiss_embeddings/metadata.json"

# Azure OpenAI configuration for re-embedding if needed
AZURE_ENDPOINT = os.getenv("AZURE_OPENAI_ENDPOINT")
AZURE_API_KEY = os.getenv("AZURE_OPENAI_API_KEY")
AZURE_API_VERSION = os.getenv("AZURE_OPENAI_API_VERSION", "2024-12-01-preview")
EMBEDDING_DEPLOYMENT = os.getenv("AZURE_OPENAI_EMBEDDING_DEPLOYMENT", "text-embedding-3-small")


def load_faiss_index(index_path, metadata_path):
    """Load FAISS index and metadata with proper index type handling"""
    print(f"Loading FAISS index from {index_path}...")
    
    if not os.path.exists(index_path):
        raise FileNotFoundError(f"FAISS index not found: {index_path}")
    if not os.path.exists(metadata_path):
        raise FileNotFoundError(f"FAISS metadata not found: {metadata_path}")
    
    # Load FAISS index
    index = faiss.read_index(index_path)
    print(f"✓ Loaded FAISS index with {index.ntotal} vectors")
    print(f"✓ Index type: {type(index).__name__}")
    
    # Enable direct map for IVF indices if needed
    if hasattr(index, 'nlist'):
        print(f"✓ Detected IVF index with {index.nlist} clusters")
        print("  Enabling direct map for vector extraction...")
        try:
            index.make_direct_map()
            print("  ✓ Direct map enabled successfully")
        except Exception as e:
            print(f"  ⚠ Warning: Could not enable direct map: {e}")
            print("  Will use re-embedding fallback if needed")
    
    # Load metadata
    with open(metadata_path, 'r', encoding='utf-8') as f:
        metadata_data = json.load(f)
    
    # Handle both formats: direct array or nested structure
    if isinstance(metadata_data, list):
        metadata = metadata_data
    elif isinstance(metadata_data, dict) and 'metadata' in metadata_data:
        metadata = metadata_data['metadata']
    else:
        raise ValueError("Unknown metadata format")
    
    print(f"✓ Loaded {len(metadata)} metadata entries")
    
    return index, metadata


def migrate_to_pgvector(index, metadata, db):
    """Migrate FAISS data to PostgreSQL pgvector"""
    print("\nStarting migration to pgvector...")
    
    # Check if FAISS index contains vectors
    if hasattr(index, 'code'):
        # For IndexFlatIP or similar, vectors are stored internally
        print("Note: Vectors stored in FAISS index structure")
        # For this migration, we'll need to re-embed text
        return reembed_and_migrate(metadata, db)
    
    # If vectors are directly accessible
    vectors = index.reconstruct_n(0, index.ntotal)
    print(f"✓ Retrieved {len(vectors)} vectors from FAISS")
    
    success_count = 0
    error_count = 0
    
    for i, meta in enumerate(metadata):
        try:
            # Extract metadata
            meta_data = meta.get('metadata', {})
            
            # Video-specific fields
            video_title = meta_data.get('video_title', '')
            video_id = meta_data.get('video_id', '')
            video_url = meta_data.get('video_url', '')
            topic = meta_data.get('topic', '')
            
            # Timing fields
            start_time = meta.get('start', 0.0)
            end_time = meta.get('end', 0.0)
            
            # Speakers
            speakers_list = meta.get('speakers', [])
            speakers_json = json.dumps(speakers_list)
            
            # Get text content
            text_content = meta.get('text', '')
            
            # Get vector
            vector = vectors[i] if i < len(vectors) else None
            
            if vector is None:
                print(f"⚠ Missing vector for chunk {i}")
                error_count += 1
                continue
            
            # Create VideoDocumentChunk
            chunk = VideoDocumentChunk(
                video_id=video_id,
                video_title=video_title,
                video_url=video_url,
                topic=topic,
                start_time=float(start_time),
                end_time=float(end_time),
                speakers=speakers_json,
                text_content=text_content,
                embedding=vector.tolist()  # Convert numpy array to list
            )
            
            db.add(chunk)
            success_count += 1
            
            if success_count % 50 == 0:
                db.commit()
                print(f"  Migrated {success_count} video chunks...")
                
        except Exception as e:
            print(f"✗ Error migrating video chunk {i}: {e}")
            error_count += 1
            db.rollback()
    
    # Final commit
    db.commit()
    print(f"\n✓ Migration complete!")
    print(f"  Successfully migrated: {success_count} video chunks")
    print(f"  Errors: {error_count}")


def reembed_and_migrate(metadata, db):
    """
    Alternative approach: Re-embed text content using Azure OpenAI
    Use this if FAISS vectors are not directly accessible
    """
    print("\nRe-embedding content using Azure OpenAI...")
    
    # Initialize Azure OpenAI client
    client = AzureOpenAI(
        api_key=AZURE_API_KEY,
        api_version=AZURE_API_VERSION,
        azure_endpoint=AZURE_ENDPOINT
    )
    
    success_count = 0
    error_count = 0
    
    for i, meta in enumerate(metadata):
        try:
            # Extract metadata
            file_name = meta.get('file', '')
            meta_data = meta.get('metadata', {})
            
            # Video-specific fields
            video_title = meta_data.get('video_title', '')
            video_id = meta_data.get('video_id', '')
            video_url = meta_data.get('video_url', '')
            topic = meta_data.get('topic', '')
            
            # Timing fields
            start_time = meta.get('start', 0.0)
            end_time = meta.get('end', 0.0)
            
            # Speakers
            speakers_list = meta.get('speakers', [])
            speakers_json = json.dumps(speakers_list)
            
            # Get text content
            text_content = meta.get('text', '')
            
            # Generate embedding
            response = client.embeddings.create(
                input=text_content,
                model=EMBEDDING_DEPLOYMENT
            )
            embedding = response.data[0].embedding
            
            # Create VideoDocumentChunk
            chunk = VideoDocumentChunk(
                video_id=video_id,
                video_title=video_title,
                video_url=video_url,
                topic=topic,
                start_time=float(start_time),
                end_time=float(end_time),
                speakers=speakers_json,
                text_content=text_content,
                embedding=embedding
            )
            
            db.add(chunk)
            success_count += 1
            
            if success_count % 10 == 0:
                db.commit()
                print(f"  Re-embedded and migrated {success_count} video chunks...")
                
        except Exception as e:
            print(f"✗ Error re-embedding video chunk {i}: {e}")
            error_count += 1
            db.rollback()
    
    # Final commit
    db.commit()
    print(f"\n✓ Re-embedding and migration complete!")
    print(f"  Successfully migrated: {success_count} video chunks")
    print(f"  Errors: {error_count}")


def main():
    """Main migration function"""
    print("=" * 60)
    print("Video FAISS to pgvector Migration")
    print("=" * 60)
    
    # Load FAISS data
    index, metadata = load_faiss_index(FAISS_INDEX_PATH, FAISS_METADATA_PATH)
    
    # Initialize database session
    db = SessionLocal()
    
    try:
        # Migrate to pgvector
        migrate_to_pgvector(index, metadata, db)
        
    except Exception as e:
        print(f"\n✗ Migration failed: {e}")
        db.rollback()
        import traceback
        traceback.print_exc()
        sys.exit(1)
    
    finally:
        db.close()
    
    print("\n" + "=" * 60)
    print("Migration completed successfully!")
    print("=" * 60)


if __name__ == "__main__":
    main()
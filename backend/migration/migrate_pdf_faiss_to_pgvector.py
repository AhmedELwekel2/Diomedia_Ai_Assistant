#!/usr/bin/env python3
"""
Migration Script: PDF FAISS Embeddings to pgvector
"""

import os
import sys
import json
import faiss
import numpy as np
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from database import SessionLocal, PDFDocumentChunk
from dotenv import load_dotenv
from openai import AzureOpenAI

load_dotenv()

FAISS_INDEX_PATH = "../../v1_pdf_embeddings and scripts_books/v1_faiss_embeddings/faiss_index_v5.index"
FAISS_METADATA_PATH = "../../v1_pdf_embeddings and scripts_books/v1_faiss_embeddings/faiss_metadata_v5.json"

AZURE_ENDPOINT = os.getenv("AZURE_OPENAI_ENDPOINT")
AZURE_API_KEY = os.getenv("AZURE_OPENAI_API_KEY")
AZURE_API_VERSION = os.getenv("AZURE_OPENAI_API_VERSION", "2024-12-01-preview")
EMBEDDING_DEPLOYMENT = os.getenv("AZURE_OPENAI_EMBEDDING_DEPLOYMENT", "text-embedding-3-small")


def load_faiss_index(index_path, metadata_path):
    print(f"Loading FAISS index from {index_path}...")
    
    if not os.path.exists(index_path):
        raise FileNotFoundError(f"FAISS index not found: {index_path}")
    if not os.path.exists(metadata_path):
        raise FileNotFoundError(f"FAISS metadata not found: {metadata_path}")
    
    index = faiss.read_index(index_path)
    print(f"Loaded FAISS index with {index.ntotal} vectors")
    print(f"Index type: {type(index).__name__}")
    
    if hasattr(index, 'nlist'):
        print(f"Detected IVF index with {index.nlist} clusters")
        print("Enabling direct map for vector extraction...")
        try:
            index.make_direct_map()
            print("Direct map enabled successfully")
        except Exception as e:
            print(f"Warning: Could not enable direct map: {e}")
            print("Will use re-embedding fallback if needed")
    
    with open(metadata_path, 'r', encoding='utf-8') as f:
        metadata = json.load(f)
    print(f"Loaded {len(metadata)} metadata entries")
    
    return index, metadata


def extract_page_number(file_name):
    parts = file_name.rsplit('_', 1)
    if len(parts) == 2:
        try:
            return int(parts[1])
        except ValueError:
            return None
    return None


def migrate_to_pgvector(index, metadata, db):
    print("\nStarting migration to pgvector...")
    
    if hasattr(index, 'code'):
        print("Note: Vectors stored in FAISS index structure")
        print("Re-embedding text using Azure OpenAI...")
        return reembed_and_migrate(metadata, db)
    
    vectors = index.reconstruct_n(0, index.ntotal)
    print(f"Retrieved {len(vectors)} vectors from FAISS")
    
    success_count = 0
    error_count = 0
    
    for i, meta in enumerate(metadata):
        try:
            file_name = meta.get('file', '')
            meta_data = meta.get('metadata', {})
            
            source_file = meta_data.get('source_file', '')
            source_path = meta_data.get('source_path', '')
            
            if source_path:
                parts = source_path.split('/')
                if len(parts) >= 2:
                    source_folder = parts[1]
                else:
                    source_folder = "unknown"
            else:
                source_folder = "unknown"
            
            page_number = extract_page_number(file_name)
            text_content = meta.get('text', '')
            vector = vectors[i] if i < len(vectors) else None
            
            if vector is None:
                print(f"Missing vector for chunk {i}")
                error_count += 1
                continue
            
            chunk = PDFDocumentChunk(
                source_folder=source_folder,
                file_name=file_name,
                page_number=page_number,
                text_content=text_content,
                embedding=vector.tolist()
            )
            
            db.add(chunk)
            success_count += 1
            
            if success_count % 100 == 0:
                db.commit()
                print(f"Migrated {success_count} chunks...")
                
        except Exception as e:
            print(f"Error migrating chunk {i}: {e}")
            error_count += 1
            db.rollback()
    
    db.commit()
    print(f"\nMigration complete!")
    print(f"Successfully migrated: {success_count} chunks")
    print(f"Errors: {error_count}")


def reembed_and_migrate(metadata, db):
    print("\nRe-embedding content using Azure OpenAI...")
    
    client = AzureOpenAI(
        api_key=AZURE_API_KEY,
        api_version=AZURE_API_VERSION,
        azure_endpoint=AZURE_ENDPOINT
    )
    
    success_count = 0
    error_count = 0
    
    for i, meta in enumerate(metadata):
        try:
            file_name = meta.get('file', '')
            meta_data = meta.get('metadata', {})
            
            source_file = meta_data.get('source_file', '')
            source_path = meta_data.get('source_path', '')
            
            if source_path:
                parts = source_path.split('/')
                if len(parts) >= 2:
                    source_folder = parts[1]
                else:
                    source_folder = "unknown"
            else:
                source_folder = "unknown"
            
            page_number = extract_page_number(file_name)
            text_content = meta.get('text', '')
            
            response = client.embeddings.create(
                input=text_content,
                model=EMBEDDING_DEPLOYMENT
            )
            embedding = response.data[0].embedding
            
            chunk = PDFDocumentChunk(
                source_folder=source_folder,
                file_name=file_name,
                page_number=page_number,
                text_content=text_content,
                embedding=embedding
            )
            
            db.add(chunk)
            success_count += 1
            
            if success_count % 10 == 0:
                db.commit()
                print(f"Re-embedded and migrated {success_count} chunks...")
                
        except Exception as e:
            print(f"Error re-embedding chunk {i}: {e}")
            error_count += 1
            db.rollback()
    
    db.commit()
    print(f"\nRe-embedding and migration complete!")
    print(f"Successfully migrated: {success_count} chunks")
    print(f"Errors: {error_count}")


def main():
    print("=" * 60)
    print("PDF FAISS to pgvector Migration")
    print("=" * 60)
    
    index, metadata = load_faiss_index(FAISS_INDEX_PATH, FAISS_METADATA_PATH)
    db = SessionLocal()
    
    try:
        migrate_to_pgvector(index, metadata, db)
    except Exception as e:
        print(f"\nMigration failed: {e}")
        db.rollback()
        sys.exit(1)
    finally:
        db.close()
    
    print("\n" + "=" * 60)
    print("Migration completed successfully!")
    print("=" * 60)


if __name__ == "__main__":
    main()
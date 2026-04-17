#!/usr/bin/env python3
"""
Verify that the FAISS to pgvector migration was successful.
Checks that vectors are present in the database.
"""

import sys
import os

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database import engine
from sqlalchemy import text

def verify_migration():
    """Verify that vectors exist in the database after migration."""
    try:
        with engine.connect() as conn:
            # Check if document_embeddings table exists
            result = conn.execute(text("""
                SELECT EXISTS (
                    SELECT FROM information_schema.tables 
                    WHERE table_name = 'document_embeddings'
                );
            """))
            table_exists = result.scalar()
            
            if not table_exists:
                print("✗ document_embeddings table not found. Migration may have failed.")
                return 1
            
            # Count vectors in the database
            result = conn.execute(text("""
                SELECT COUNT(*) FROM document_embeddings;
            """))
            vector_count = result.scalar()
            
            if vector_count > 0:
                print(f"✓ Migration verified successfully. Found {vector_count} vectors in database.")
                return 0
            else:
                print("✗ Migration verification failed. No vectors found in database.")
                print("   The migration may have completed but no data was transferred.")
                return 1
                
    except Exception as e:
        print(f"Error verifying migration: {e}")
        return 1

if __name__ == "__main__":
    sys.exit(verify_migration())
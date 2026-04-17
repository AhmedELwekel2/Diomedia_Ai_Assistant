#!/usr/bin/env python3
"""
Mark migration as completed in the database.
"""

import sys
import os

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database import engine
from sqlalchemy import text

def mark_migration_complete():
    """Mark the FAISS to pgvector migration as complete."""
    try:
        with engine.connect() as conn:
            # Create migration_marker table if it doesn't exist
            conn.execute(text("""
                CREATE TABLE IF NOT EXISTS migration_marker (
                    id SERIAL PRIMARY KEY,
                    migration_completed BOOLEAN DEFAULT FALSE,
                    completed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """))
            conn.commit()
            
            # Mark migration as complete
            conn.execute(text("""
                INSERT INTO migration_marker (id, migration_completed, completed_at)
                VALUES (1, TRUE, CURRENT_TIMESTAMP)
                ON CONFLICT (id) DO UPDATE SET
                    migration_completed = TRUE,
                    completed_at = CURRENT_TIMESTAMP;
            """))
            conn.commit()
            
            print("✓ Migration marked as complete.")
            return 0
            
    except Exception as e:
        print(f"Error marking migration as complete: {e}")
        return 1

if __name__ == "__main__":
    sys.exit(mark_migration_complete())
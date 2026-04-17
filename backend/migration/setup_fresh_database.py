#!/usr/bin/env python3
"""
Setup Fresh Database
Drops old tables and creates new separate tables for PDF and video chunks
"""

import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from database import engine, SessionLocal, Base, PDFDocumentChunk, VideoDocumentChunk
from sqlalchemy import text, inspect

def drop_table_if_exists(table_name):
    """Drop a table if it exists"""
    with engine.connect() as conn:
        # Check if table exists
        inspector = inspect(engine)
        if table_name in inspector.get_table_names():
            print(f"Dropping table: {table_name}")
            conn.execute(text(f"DROP TABLE {table_name} CASCADE"))
            conn.commit()
            print(f"✓ Dropped {table_name}")
        else:
            print(f"Table {table_name} does not exist, skipping")

def main():
    print("=" * 60)
    print("Setting up Fresh Database")
    print("=" * 60)
    
    # Drop old tables
    print("\nDropping old tables...")
    drop_table_if_exists('document_chunks')
    
    # Create new tables
    print("\nCreating new tables...")
    Base.metadata.create_all(bind=engine)
    print("✓ Created pdf_document_chunks table")
    print("✓ Created video_document_chunks table")
    
    # Verify tables
    print("\nVerifying tables...")
    db = SessionLocal()
    try:
        pdf_count = db.query(PDFDocumentChunk).count()
        video_count = db.query(VideoDocumentChunk).count()
        print(f"✓ PDF chunks in database: {pdf_count}")
        print(f"✓ Video chunks in database: {video_count}")
    finally:
        db.close()
    
    print("\n" + "=" * 60)
    print("Fresh database setup complete!")
    print("=" * 60)

if __name__ == "__main__":
    main()
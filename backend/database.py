import os
from sqlalchemy import create_engine, Column, Integer, String, Float, Text, text
from sqlalchemy.orm import declarative_base, sessionmaker
from pgvector.sqlalchemy import Vector
from dotenv import load_dotenv

load_dotenv()

database_url = os.environ.get("DATABASE_URL", "postgresql://postgres:postgrespassword@localhost:5432/diomedia_db")
engine = create_engine(database_url)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

class PDFDocumentChunk(Base):
    """Table for PDF document chunks (from v1_pdf_embeddings)"""
    __tablename__ = 'pdf_document_chunks'

    id = Column(Integer, primary_key=True, index=True)
    source_folder = Column(String(255), index=True)
    file_name = Column(String(255), index=True)
    page_number = Column(Integer)
    
    # Content
    text_content = Column(Text)
    # The text-embedding-3-small model outputs 1536 dimensions
    embedding = Column(Vector(1536))


class VideoDocumentChunk(Base):
    """Table for video transcript chunks (from v1_vedios_embeddings)"""
    __tablename__ = 'video_document_chunks'

    id = Column(Integer, primary_key=True, index=True)
    
    # Video-specific fields
    video_id = Column(String(255), index=True)
    video_title = Column(String(500), index=True)
    video_url = Column(Text)
    topic = Column(String(255), index=True)
    start_time = Column(Float)
    end_time = Column(Float)
    speakers = Column(Text)  # JSON array of speakers
    
    # Content
    text_content = Column(Text)
    # The text-embedding-3-small model outputs 1536 dimensions
    embedding = Column(Vector(1536))

def init_db():
    with engine.connect() as conn:
        conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
        conn.commit()
    
    Base.metadata.create_all(bind=engine)
    print("Database tables initialized successfully.")

if __name__ == "__main__":
    init_db()
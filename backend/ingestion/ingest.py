import os
import glob
import fitz  # PyMuPDF
from dotenv import load_dotenv
from langchain_text_splitters import RecursiveCharacterTextSplitter
from openai import AzureOpenAI
from azure.ai.documentintelligence import DocumentIntelligenceClient
from azure.core.credentials import AzureKeyCredential
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Import our DB models (we will run this from the backend root)
import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from database import DocumentChunk, init_db

# Load environment variables
load_dotenv()

# Setup Azure OpenAI Client
client = AzureOpenAI(
    api_key=os.environ["AZURE_OPENAI_API_KEY"],  
    api_version=os.environ["AZURE_OPENAI_API_VERSION"],
    azure_endpoint=os.environ["AZURE_OPENAI_ENDPOINT"]
)

# Setup Azure Document Intelligence Client (OCR)
doc_intel_endpoint = os.environ.get("AZURE_DOCUMENT_INTELLIGENCE_ENDPOINT", "")
doc_intel_key = os.environ.get("AZURE_DOCUMENT_INTELLIGENCE_KEY", "")

doc_client = None
if doc_intel_endpoint and doc_intel_key and doc_intel_endpoint != "enter-your-endpoint-here":
    doc_client = DocumentIntelligenceClient(
        endpoint=doc_intel_endpoint, 
        credential=AzureKeyCredential(doc_intel_key)
    )

# Setup Database Session
DATABASE_URL = os.environ.get("DATABASE_URL", "postgresql://postgres:postgrespassword@localhost:5434/shala_db")
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def get_embedding(text):
    """Get the embedding vector from Azure OpenAI."""
    response = client.embeddings.create(
        input=text,
        model=os.environ.get("AZURE_OPENAI_EMBEDDING_DEPLOYMENT", "text-embedding-3-small")
    )
    return response.data[0].embedding

def process_pdf(file_path):
    """Extract text from a PDF, chunk it, generate embeddings, and save to DB."""
    # Split path to get folder and filename
    parts = os.path.normpath(file_path).split(os.sep)
    file_name = parts[-1]
    source_folder = parts[-2]
    
    # Check if this file has already been processed
    with SessionLocal() as db:
        existing = db.query(DocumentChunk).filter(DocumentChunk.file_name == file_name).first()
        if existing:
            print(f"Skipping (already processed): {source_folder}/{file_name}")
            return
            
    print(f"Processing: {source_folder}/{file_name}")
    
    # Configure semantic text splitter
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=200,
        length_function=len,
        is_separator_regex=False,
    )
    
    chunks_to_insert = []
    
    try:
        doc = fitz.open(file_path)
        for page_num in range(len(doc)):
            page = doc.load_page(page_num)
            text = page.get_text("text").strip()
            
            if not text:
                # Fallback to Azure Document Intelligence OCR
                if doc_client is None:
                    print(f"    Page {page_num + 1} has no text and OCR is not configured. Skipping.")
                    continue
                    
                print(f"    Page {page_num + 1} is an image. Running Azure OCR...")
                
                try:
                    # Get the page as a high-quality image byte stream
                    pix = page.get_pixmap(dpi=150)
                    img_bytes = pix.tobytes("png")
                    
                    # Send to Azure Document Intelligence
                    poller = doc_client.begin_analyze_document(
                        "prebuilt-read", 
                        body=img_bytes,
                        content_type="application/octet-stream"
                    )
                    result = poller.result()
                    text = result.content
                except Exception as ocr_err:
                    print(f"    -> OCR Failed on Page {page_num + 1}: {ocr_err}")
                    continue
                
                if not text or not text.strip():
                    continue
                
            # Split the text from the page into overlapping chunks
            page_chunks = text_splitter.split_text(text)
            
            for chunk_text in page_chunks:
                # Get vector embedding for this chunk
                vector = get_embedding(chunk_text)
                
                # Append to our list of chunks to insert
                db_chunk = DocumentChunk(
                    source_folder=source_folder,
                    file_name=file_name,
                    page_number=page_num + 1,  # 1-indexed
                    text_content=chunk_text,
                    embedding=vector
                )
                chunks_to_insert.append(db_chunk)
                
        doc.close()
        
        # Batch insert into the database
        if chunks_to_insert:
            with SessionLocal() as db:
                db.add_all(chunks_to_insert)
                db.commit()
            print(f"  -> Inserted {len(chunks_to_insert)} chunks into pgvector.")
            
    except Exception as e:
        print(f"  -> Error processing {file_name}: {e}")
        # Log failure
        with open("ingest_errors.log", "a", encoding="utf-8") as f:
            f.write(f"Failed to process {file_path}: {str(e)}\n")

def main():
    material_dir = r"e:\transformix\dr fathy\material"
    
    # Find all PDFs recursively
    pdf_files = glob.glob(os.path.join(material_dir, "**", "*.pdf"), recursive=True)
    
    print(f"Found {len(pdf_files)} PDF files to process.")
    
    # Initialize DB (creates tables if they don't exist)
    init_db()
    
    # Process files
    for pdf_file in pdf_files:
        process_pdf(pdf_file)

if __name__ == "__main__":
    main()

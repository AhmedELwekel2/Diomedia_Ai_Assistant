from database import SessionLocal, DocumentChunk

db = SessionLocal()

# Get sample chunks
chunks = db.query(DocumentChunk).limit(5).all()
print('Sample chunks:')
for i, c in enumerate(chunks):
    chunk_type = 'Video' if c.video_id else 'PDF'
    print(f'{i+1}. Type: {chunk_type}, Text: {c.text_content[:100]}...')

# Check what topics are in video chunks
video_chunks = db.query(DocumentChunk).filter(DocumentChunk.video_id.isnot(None)).limit(3).all()
print('\nVideo chunk topics:')
for c in video_chunks:
    print(f'  Topic: {c.topic}')
    print(f'  Title: {c.video_title}')
    print(f'  Text: {c.text_content[:150]}...')
    print()

# Check PDF chunk content
pdf_chunks = db.query(DocumentChunk).filter(DocumentChunk.video_id.is_(None)).limit(3).all()
print('PDF chunk content:')
for c in pdf_chunks:
    print(f'  File: {c.file_name}, Page: {c.page_number}')
    print(f'  Text: {c.text_content[:150]}...')
    print()

db.close()
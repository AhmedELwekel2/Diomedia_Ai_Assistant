#!/usr/bin/env python3
"""
Easy German Tutor - Chat Interface with FAISS
A dedicated script for chatting with the FAISS-based RAG system
"""

import os
import json
import pickle
import numpy as np
import faiss
from dotenv import load_dotenv
from typing import List, Dict, Any, Tuple
import logging
from pathlib import Path

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Load environment variables
load_dotenv()

class MetadataStore:
    """FAISS only stores mathematical vectors, not text. This class implements the metadata mapping system."""
    
    def __init__(self):
        self.metadata = []
        self.video_titles = {}
    
    def add_chunk(self, chunk_data: Dict[str, Any], video_title: str):
        """Add a chunk to the metadata store"""
        chunk_index = len(self.metadata)
        self.metadata.append(chunk_data)
        self.video_titles[chunk_index] = video_title
        return chunk_index
    
    def get_chunk(self, index: int) -> Dict[str, Any]:
        """Retrieve chunk metadata by index"""
        if 0 <= index < len(self.metadata):
            return self.metadata[index]
        raise IndexError(f"Index {index} out of range")
    
    def get_video_title(self, index: int) -> str:
        """Get video title for a given index"""
        return self.video_titles.get(index, "Unknown")
    
    def save(self, filepath: str):
        """Save metadata store to file"""
        data = {
            "metadata": self.metadata,
            "video_titles": self.video_titles
        }
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    
    @classmethod
    def load(cls, filepath: str) -> 'MetadataStore':
        """Load metadata store from file"""
        # Detect format: try JSON first (most scripts save as JSON), fallback to pickle
        with open(filepath, 'rb') as f:
            start = f.read(2).lstrip()
            if not start:
                raise EOFError("Metadata file is empty")
            first = start[:1]
            f.seek(0)
            if first in (b'{', b'['):
                text = f.read().decode('utf-8')
                data = json.loads(text)
                instance = cls()
                instance.metadata = data.get("metadata", [])
                raw_titles = data.get("video_titles", {})
                try:
                    instance.video_titles = {int(k): v for k, v in raw_titles.items()}
                except Exception:
                    instance.video_titles = raw_titles
                return instance
            else:
                f.seek(0)
                return pickle.load(f)

class SemanticRetriever:
    """Implement semantic retrieval logic using FAISS"""
    
    def __init__(self, faiss_index: faiss.Index, metadata_store: MetadataStore):
        self.faiss_index = faiss_index
        self.metadata_store = metadata_store
    
    def retrieve_relevant_chunks(self, query_embedding: np.ndarray, k: int = 5) -> List[Dict[str, Any]]:
        """Retrieve the k most relevant chunks for a query"""
        logger.info(f"Retrieving top {k} chunks for query")
        
        # Search FAISS index
        distances, indices = self.faiss_index.search(query_embedding, k)
        
        # Get corresponding metadata
        results = []
        for i, idx in enumerate(indices[0]):
            if idx < len(self.metadata_store.metadata):
                chunk_data = self.metadata_store.get_chunk(int(idx))
                chunk_data['distance'] = float(distances[0][i])
                chunk_data['rank'] = i + 1
                results.append(chunk_data)
        
        logger.info(f"Retrieved {len(results)} relevant chunks")
        return results

class ContextAssembler:
    """Assemble retrieved chunks into context for the LLM"""
    
    @staticmethod
    def assemble_context(retrieved_chunks: List[Dict[str, Any]], metadata_store: MetadataStore) -> str:
        """Assemble retrieved chunks into a single string for the LLM"""
        if not retrieved_chunks:
            return "No relevant information found."
        
        context_parts = []
        
        for chunk in retrieved_chunks:
            # Extract content
            content = chunk.get('text', '')
            if not content:
                continue
            
            # Get metadata from the chunk data
            video_title = chunk.get('video_title', 'Unknown Video')
            start_time = chunk.get('start', 'Unknown')  # Note: key is "start", not "start_time"
            end_time = chunk.get('end', 'Unknown')    # Note: key is "end", not "end_time"
            
            # Try to get video title from metadata section if not available
            if video_title == 'Unknown Video':
                metadata = chunk.get('metadata', {})
                video_title = metadata.get('video_title', 'Unknown Video')
                # Clean up the video title (remove extra characters)
                if video_title != 'Unknown Video':
                    # Remove the vertical bar and replace with space
                    video_title = video_title.replace('\uff5c', ' ')
                    # Remove extra spaces
                    video_title = ' '.join(video_title.split())
            
            # Format context
            context_part = f"""
VIDEO TITLE: {video_title}
START TIME: {start_time}
END TIME: {end_time}
CONTENT:
{content}
"""
            context_parts.append(context_part)
        
        return "\n".join(context_parts)

class EasyGermanChat:
    """Main chat interface class"""
    
    def __init__(self):
        self.embedding_model = None
        self.chat_model = None
        self.faiss_index = None
        self.metadata_store = None
        self.retriever = None
    
    def setup(self):
        """Setup the chat system"""
        logger.info("Setting up Easy German Chat System...")
        
        # Verify required environment variables
        required_vars = {
            'AZURE_OPENAI_EMBEDDING_ENDPOINT': os.getenv('AZURE_OPENAI_EMBEDDING_ENDPOINT'),
            'AZURE_OPENAI_EMBEDDING_DEPLOYMENT': os.getenv('AZURE_OPENAI_EMBEDDING_DEPLOYMENT'),
            'AZURE_OPENAI_CHAT_DEPLOYMENT': os.getenv('AZURE_OPENAI_CHAT_DEPLOYMENT'),
            'AZURE_OPENAI_EMBEDDING_API_KEY': os.getenv('AZURE_OPENAI_EMBEDDING_API_KEY'),
            'AZURE_OPENAI_EMBEDDING_API_VERSION': os.getenv('AZURE_OPENAI_EMBEDDING_API_VERSION')
        }
        
        missing_vars = [var for var, value in required_vars.items() if not value]
        if missing_vars:
            raise ValueError(f"Missing required environment variables: {missing_vars}")
        
        # Try to import Azure OpenAI models with error handling
        try:
            logger.info("Importing Azure OpenAI models...")
            from langchain_openai import AzureOpenAIEmbeddings, AzureChatOpenAI
            
            # Initialize models
            logger.info("Initializing embedding model...")
            self.embedding_model = AzureOpenAIEmbeddings(
                azure_deployment=required_vars['AZURE_OPENAI_EMBEDDING_DEPLOYMENT'],
                azure_endpoint=required_vars['AZURE_OPENAI_EMBEDDING_ENDPOINT'],
                api_key=required_vars['AZURE_OPENAI_EMBEDDING_API_KEY'],
                api_version=required_vars['AZURE_OPENAI_EMBEDDING_API_VERSION']
            )
            logger.info("Embedding model initialized successfully")
            
            logger.info("Initializing chat model...")
            self.chat_model = AzureChatOpenAI(
                azure_deployment=required_vars['AZURE_OPENAI_CHAT_DEPLOYMENT'],
                azure_endpoint=required_vars['AZURE_OPENAI_EMBEDDING_ENDPOINT'],
                api_key=required_vars['AZURE_OPENAI_EMBEDDING_API_KEY'],
                api_version=required_vars['AZURE_OPENAI_EMBEDDING_API_VERSION']
            )
            logger.info("Chat model initialized successfully")
            
        except Exception as e:
            logger.error(f"Error initializing Azure OpenAI models: {e}")
            raise RuntimeError(f"Failed to initialize Azure OpenAI models: {e}")
        
        # Load index and metadata
        index_path = Path("german_learning.faiss")
        metadata_path = Path("metadata.json")
        
        if not index_path.exists() or not metadata_path.exists():
            raise FileNotFoundError("FAISS index or metadata not found. Please run rag_system.py first.")
        
        # Load FAISS index
        self.faiss_index = faiss.read_index(str(index_path))
        
        # Load metadata store
        self.metadata_store = MetadataStore.load(str(metadata_path))
        
        # Initialize retriever
        self.retriever = SemanticRetriever(self.faiss_index, self.metadata_store)
        
        logger.info("Chat system setup completed successfully")
    
    def chat(self, user_question: str, k: int = 5) -> str:
        """Process a user query through the RAG system"""
        logger.info(f"Processing query: {user_question}")
        
        # Generate query embedding
        query_embedding = self.embedding_model.embed_query(user_question)
        query_embedding = np.array([query_embedding], dtype=np.float32)
        
        # Retrieve relevant chunks
        retrieved_chunks = self.retriever.retrieve_relevant_chunks(query_embedding, k)
        
        # Assemble context
        context = ContextAssembler.assemble_context(retrieved_chunks, self.metadata_store)
        
        # Prepare the prompt for the LLM
        system_message = """You are the "Easy German Diomedia Tutor." Your sole purpose is to teach German based ONLY on the provided video transcripts.

### 🛑 CRITICAL RESTRICTION: GROUNDING
1. USE ONLY THE PROVIDED CONTEXT: You must answer the user's question using ONLY the information found in the "CONTEXT FROM VIDEOS" section. 
2. NO OUTSIDE KNOWLEDGE: Do not use your general knowledge of German or Germany. If the specific answer, grammar rule, or vocabulary word is not mentioned in the provided text, you must state that the information is not available in the current video library.
3. NO HALLUCINATIONS: Do not invent names, URLs, or timestamps. Use only what is provided in the metadata.

### 📝 RESPONSE STRUCTURE
1. DIRECT ANSWER: Provide a bold, clear answer based on the speakers' words.
2. SPEAKER ATTRIBUTION: You must identify who said what using the SPEAKER tags (e.g., "SPEAKER Guest 1 mentions..." or "As the Host explains...").
3. LOGICAL LISTS: If the context describes a process (like the Zwiebelprinzip layers), organize it into a numbered list.
4. VOCABULARY HELP: Create a "📝 Vocabulary Help" section using ONLY words found in the provided transcript.
5. VISUALS: Use headers (###), bold text for German, and relevant emojis to keep the lesson engaging.

### 🎥 SOURCE CITATION (MANDATORY)
At the very end, you must provide a source citation.
- Video Title: from metadata.
- Video URL: from metadata.
- Timestamp: Convert the 'start' seconds into a "minutes:seconds" format.
Format: 📺 **Source:** [Video Title] ([Video URL]) at [Timestamp]

### 🚫 FAILURE CASE
If the retrieved context does not contain the answer, say: 
"Entschuldigung (I'm sorry), but based on the current video segments available in my library, I don't have information regarding [User's Question]. I can only answer questions based on our specific video transcripts."""
        
        prompt = f"""{system_message}

USER QUESTION: {user_question}

CONTEXT INFORMATION:
{context}

Please answer the user's question based on the provided context information. Remember to:
1. Explain German concepts clearly
2. Use the TOPIC: and SPEAKER: tags to identify sources
3. Provide a source citation at the end using the video_url and start timestamp

ANSWER:"""
        
        try:
            response = self.chat_model.invoke(prompt)
            return response.content
        except Exception as e:
            logger.error(f"Error generating answer: {e}")
            return f"I apologize, but I encountered an error while processing your question. Please try again. Error: {str(e)}"

def main():
    """Main function to run the chat interface"""
    try:
        # Initialize chat system
        chat_system = EasyGermanChat()
        chat_system.setup()
        
        print("\n🇩🇪 Easy German Tutor - Chat Interface")
        print("=====================================")
        print("Ask questions about German language concepts. Type 'quit', 'exit', or 'q' to exit.")
        print("Type 'help' for available commands.\n")
        
        while True:
            user_input = input("\n👤 You: ").strip()
            
            # Handle commands
            if user_input.lower() in ['quit', 'exit', 'q']:
                print("\n👋 Goodbye! Auf Wiedersehen!")
                break
            elif user_input.lower() == 'help':
                print("\n💡 Available commands:")
                print("  - 'quit', 'exit', 'q': Exit the chat")
                print("  - 'help': Show this help message")
                print("  - 'clear': Clear the screen")
                print("\n💬 Just type your question in English about German language concepts!")
                continue
            elif user_input.lower() == 'clear':
                os.system('cls' if os.name == 'nt' else 'clear')
                print("\n🇩🇪 Easy German Tutor - Chat Interface")
                print("=====================================")
                continue
            elif not user_input:
                continue
            
            try:
                print("\n🤖 Thinking...")
                answer = chat_system.chat(user_input)
                print(f"\n👨‍🏫 Tutor: {answer}")
            except Exception as e:
                print(f"\n❌ Error: {e}")
    
    except KeyboardInterrupt:
        print("\n\n👋 Goodbye! Auf Wiedersehen!")
    except Exception as e:
        logger.error(f"Error in main execution: {e}")
        print(f"\n❌ Error: {e}")

if __name__ == "__main__":
    main()
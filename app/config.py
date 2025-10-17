"""
Configuration management for RAG System
Loads settings from .env file
"""
import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

class Config:
    """Central configuration for the RAG system"""
    
    # OpenAI Configuration
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
    EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "text-embedding-3-small")
    LLM_MODEL = os.getenv("LLM_MODEL", "gpt-4-turbo-preview")
    TEMPERATURE = float(os.getenv("TEMPERATURE", "0.7"))
    MAX_TOKENS = 2000
    
    # MongoDB Configuration
    MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017/")
    MONGO_DB_NAME = "rag_system"
    MONGO_COLLECTION = "conversations"
    
    # PostgreSQL Configuration
    POSTGRES_HOST = os.getenv("POSTGRES_HOST", "localhost")
    POSTGRES_PORT = os.getenv("POSTGRES_PORT", "5432")
    POSTGRES_DB = os.getenv("POSTGRES_DB", "ragdb")
    POSTGRES_USER = os.getenv("POSTGRES_USER", "postgres")
    POSTGRES_PASSWORD = os.getenv("POSTGRES_PASSWORD", "password")
    
    @property
    def POSTGRES_URI(self):
        """Build PostgreSQL connection string"""
        return (f"postgresql://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}"
                f"@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}")
    
    # ChromaDB Configuration
    CHROMA_PERSIST_DIR = "./chroma_db"
    
    # RAG Settings
    SIMILARITY_TOP_K = 5
    CHUNK_SIZE = 1000
    CHUNK_OVERLAP = 200
    
    def validate(self):
        """Validate that required configuration is present"""
        if not self.OPENAI_API_KEY:
            raise ValueError("❌ OPENAI_API_KEY not found in .env file!")
        print("✅ Configuration validated successfully")
        return True

# Create a single instance to use throughout the app
config = Config()
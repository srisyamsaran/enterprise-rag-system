"""
Vector Store using ChromaDB for document embeddings and similarity search
This is the core RAG component that stores and retrieves relevant document chunks
"""
import chromadb
from chromadb.config import Settings
from langchain_openai import OpenAIEmbeddings
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_community.document_loaders import PyPDFLoader
from typing import List, Dict
from config import config
import os

class VectorStore:
    """Manages ChromaDB vector store for document embeddings"""
    
    def __init__(self):
        """Initialize ChromaDB and OpenAI embeddings"""
        print("🔧 Initializing Vector Store...")
        
        # Initialize OpenAI embeddings
        self.embeddings = OpenAIEmbeddings(
            openai_api_key=config.OPENAI_API_KEY,
            model="text-embedding-ada-002"
        )
        
        # Create ChromaDB directory if it doesn't exist
        os.makedirs(config.CHROMA_PERSIST_DIR, exist_ok=True)
        
        # Initialize ChromaDB client
        self.client = chromadb.PersistentClient(
            path=config.CHROMA_PERSIST_DIR
        )
        
        # Get or create collection
        self.collection = self.client.get_or_create_collection(
            name="documents",
            metadata={"hnsw:space": "cosine"}
        )
        
        print(f"✅ Vector Store initialized with {self.collection.count()} existing chunks")
    
    def load_documents(self, file_paths: List[str]) -> Dict:
        """
        Load PDF documents, chunk them, create embeddings, and store in ChromaDB
        
        Args:
            file_paths: List of PDF file paths to load
            
        Returns:
            Dict with success status and number of chunks created
        """
        print(f"\n📄 Loading {len(file_paths)} document(s)...")
        
        all_docs = []
        
        # Load all PDFs
        for file_path in file_paths:
            if not os.path.exists(file_path):
                print(f"❌ File not found: {file_path}")
                continue
                
            try:
                loader = PyPDFLoader(file_path)
                documents = loader.load()
                all_docs.extend(documents)
                print(f"✅ Loaded {len(documents)} pages from {os.path.basename(file_path)}")
            except Exception as e:
                print(f"❌ Error loading {file_path}: {str(e)}")
                continue
        
        if not all_docs:
            return {
                "success": False,
                "num_chunks": 0,
                "message": "No documents were loaded"
            }
        
        # Split documents into chunks
        print("✂️  Splitting documents into chunks...")
        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=config.CHUNK_SIZE,
            chunk_overlap=config.CHUNK_OVERLAP,
            length_function=len,
            separators=["\n\n", "\n", " ", ""]
        )
        splits = text_splitter.split_documents(all_docs)
        print(f"✅ Created {len(splits)} chunks")
        
        # Generate embeddings and add to ChromaDB
        print("🧠 Generating embeddings and storing in ChromaDB...")
        
        documents_text = []
        metadatas = []
        ids = []
        
        for idx, doc in enumerate(splits):
            documents_text.append(doc.page_content)
            metadatas.append({
                "source": os.path.basename(doc.metadata.get("source", "unknown")),
                "page": doc.metadata.get("page", 0)
            })
            ids.append(f"doc_{idx}_{hash(doc.page_content)}")
        
        # Generate embeddings using OpenAI
        try:
            embeddings_list = self.embeddings.embed_documents(documents_text)
        except Exception as e:
            print(f"❌ Error generating embeddings: {str(e)}")
            return {
                "success": False,
                "num_chunks": 0,
                "message": f"Failed to generate embeddings: {str(e)}"
            }
        
        # Add to ChromaDB
        self.collection.add(
            embeddings=embeddings_list,
            documents=documents_text,
            metadatas=metadatas,
            ids=ids
        )
        
        print(f"✅ Successfully stored {len(splits)} chunks in vector database")
        
        return {
            "success": True,
            "num_chunks": len(splits),
            "message": f"Loaded {len(splits)} chunks from {len(file_paths)} document(s)"
        }
    
    def similarity_search(self, query: str, k: int = None) -> List[Dict]:
        """
        Search for similar documents using semantic similarity
        
        Args:
            query: Search query text
            k: Number of results to return (default: config.SIMILARITY_TOP_K)
            
        Returns:
            List of documents with content, metadata, and similarity scores
        """
        k = k or config.SIMILARITY_TOP_K
        
        # Check if collection has documents
        if self.collection.count() == 0:
            print("⚠️  No documents in vector store")
            return []
        
        # Generate query embedding
        try:
            query_embedding = self.embeddings.embed_query(query)
        except Exception as e:
            print(f"❌ Error generating query embedding: {str(e)}")
            return []
        
        # Search in ChromaDB
        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=k
        )
        
        # Format results
        documents = []
        if results['documents'] and results['documents'][0]:
            for i in range(len(results['documents'][0])):
                documents.append({
                    "content": results['documents'][0][i],
                    "metadata": results['metadatas'][0][i],
                    "distance": results['distances'][0][i],
                    "similarity_score": 1 - results['distances'][0][i]
                })
        
        return documents
    
    def get_stats(self) -> Dict:
        """Get statistics about the vector store"""
        return {
            "total_chunks": self.collection.count(),
            "collection_name": self.collection.name
        }
    
    def clear(self):
        """Clear all documents from the vector store"""
        self.client.delete_collection(name="documents")
        self.collection = self.client.get_or_create_collection(
            name="documents",
            metadata={"hnsw:space": "cosine"}
        )
        print("🗑️  Vector store cleared")
"""
RAG Engine - Main orchestrator for multi-modal RAG system
Handles query routing, RAG workflow, and response generation
"""
from langchain_openai import ChatOpenAI
from langchain.prompts import ChatPromptTemplate
from vector_store import VectorStore
from memory import ConversationMemory
from sql_agent import SQLAgent
from config import config
from typing import Dict, List

class RAGEngine:
    """Main orchestrator for RAG system with intelligent query routing"""
    
    def __init__(self):
        """Initialize RAG Engine with vector store, memory, SQL agent, and LLM"""
        print("🧠 Initializing RAG Engine...")
        
        # Initialize components
        self.vector_store = VectorStore()
        self.memory = ConversationMemory()
        self.sql_agent = SQLAgent()
        
        # Initialize OpenAI LLM
        self.llm = ChatOpenAI(
            model=config.LLM_MODEL,
            temperature=config.TEMPERATURE,
            max_tokens=config.MAX_TOKENS,
            openai_api_key=config.OPENAI_API_KEY
        )
        
        print("✅ RAG Engine initialized successfully")
    
    def classify_query(self, query: str) -> str:
        """
        Classify query type for routing
        
        Args:
            query: User query
            
        Returns:
            'sql' for database queries, 'vector' for document queries
        """
        # SQL query indicators
        sql_indicators = [
            "how many", "count", "average", "sum", "total",
            "statistics", "number of", "calculate", "compute",
            "maximum", "minimum", "highest", "lowest", "list all",
            "show me", "what is the", "top", "bottom"
        ]
        
        query_lower = query.lower()
        
        # Check for SQL indicators
        if any(indicator in query_lower for indicator in sql_indicators):
            return "sql"
        
        # Default to vector search for document questions
        return "vector"
    
    def query(self, user_query: str, session_id: str = "default") -> Dict:
        """
        Main query handler - routes to appropriate method
        
        Args:
            user_query: User's question
            session_id: Session identifier for conversation tracking
            
        Returns:
            Response dictionary with answer and metadata
        """
        # Classify query
        query_type = self.classify_query(user_query)
        
        print(f"\n🔍 Query classified as: {query_type.upper()}")
        
        # Route to appropriate handler
        if query_type == "sql":
            return self._handle_sql_query(user_query, session_id)
        else:
            return self._handle_rag_query(user_query, session_id)
    
    def _handle_rag_query(self, query: str, session_id: str) -> Dict:
        """
        Handle document-based queries using RAG
        
        This implements the core RAG workflow:
        1. Retrieve relevant documents from vector store
        2. Get conversation history for context
        3. Inject context into prompt
        4. Generate response using LLM with chain-of-thought reasoning
        5. Save conversation to memory
        6. Return answer with source citations
        """
        print("📚 Processing RAG query...")
        
        # Step 1: Retrieve relevant documents
        relevant_docs = self.vector_store.similarity_search(query, k=config.SIMILARITY_TOP_K)
        
        if not relevant_docs:
            return {
                "answer": "I don't have any relevant documents to answer this question. Please upload documents first using the Streamlit interface.",
                "sources": [],
                "query_type": "rag",
                "success": False
            }
        
        print(f"✅ Found {len(relevant_docs)} relevant document chunks")
        
        # Step 2: Build context with source citations
        context_parts = []
        for i, doc in enumerate(relevant_docs, 1):
            source = doc['metadata'].get('source', 'Unknown')
            page = doc['metadata'].get('page', 'N/A')
            similarity = doc.get('similarity_score', 0)
            
            context_parts.append(
                f"[Source {i}] (File: {source}, Page: {page}, Relevance: {similarity:.2%})\n"
                f"{doc['content']}\n"
            )
        
        context = "\n---\n".join(context_parts)
        
        # Step 3: Get conversation history for multi-turn dialogue
        history = self.memory.get_conversation_history(session_id, limit=3)
        history_text = ""
        if history:
            history_text = "\n".join([
                f"{msg['role'].capitalize()}: {msg['content'][:200]}"
                for msg in history
            ])
            print(f"📝 Retrieved {len(history)} previous messages for context")
        
        # Step 4: Create prompt with chain-of-thought reasoning
        prompt = ChatPromptTemplate.from_template("""You are an intelligent AI assistant helping users understand documents.

Previous conversation:
{history}

Context from relevant documents:
{context}

User Question: {question}

Instructions for answering:
1. **Analysis**: First, identify which sources are most relevant to the question
2. **Reasoning**: Think through the answer step-by-step using the provided context
3. **Answer**: Provide a clear, comprehensive answer based on the context
4. **Citations**: Always cite your sources using [Source X] notation when referencing information
5. **Honesty**: If the context doesn't fully answer the question, acknowledge what's missing

Provide your response now:""")
        
        # Step 5: Generate response
        try:
            print("🤖 Generating response with LLM...")
            chain = prompt | self.llm
            response = chain.invoke({
                "history": history_text if history_text else "No previous conversation",
                "context": context,
                "question": query
            })
            
            answer = response.content
            print("✅ Response generated successfully")
            
            # Step 6: Save to memory
            self.memory.save_message(session_id, "user", query)
            self.memory.save_message(
                session_id,
                "assistant",
                answer,
                metadata={
                    "query_type": "rag",
                    "sources": [doc['metadata']['source'] for doc in relevant_docs],
                    "num_sources": len(relevant_docs)
                }
            )
            
            return {
                "answer": answer,
                "sources": relevant_docs,
                "query_type": "rag",
                "success": True,
                "num_sources": len(relevant_docs)
            }
            
        except Exception as e:
            print(f"❌ Error generating response: {str(e)}")
            return {
                "answer": f"Error generating response: {str(e)}",
                "sources": relevant_docs,
                "query_type": "rag",
                "success": False
            }
    
    def _handle_sql_query(self, query: str, session_id: str) -> Dict:
        """
        Handle SQL-based queries using SQL Agent
        """
        print("🗄️  Processing SQL query...")
        
        # Query the SQL agent
        result = self.sql_agent.query(query)
        
        answer = result["result"]
        
        # Save to memory
        self.memory.save_message(session_id, "user", query)
        self.memory.save_message(
            session_id,
            "assistant",
            answer,
            metadata={"query_type": "sql", "success": result["success"]}
        )
        
        return {
            "answer": answer,
            "sources": [],
            "query_type": "sql",
            "success": result["success"]
        }
    
    def load_documents(self, file_paths: List[str]) -> Dict:
        """
        Load documents into vector store
        
        Args:
            file_paths: List of file paths to load
            
        Returns:
            Result dictionary
        """
        return self.vector_store.load_documents(file_paths)
    
    def get_stats(self) -> Dict:
        """Get system statistics"""
        return {
            "vector_store": self.vector_store.get_stats(),
            "llm_model": config.LLM_MODEL,
            "embedding_model": config.EMBEDDING_MODEL
        }
    
    def clear_conversation(self, session_id: str) -> bool:
        """Clear conversation history for a session"""
        return self.memory.clear_conversation(session_id)
    
    def get_conversation_stats(self, session_id: str) -> Dict:
        """Get conversation statistics for a session"""
        return self.memory.get_session_stats(session_id)
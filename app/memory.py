"""
Conversation Memory using MongoDB
Stores and retrieves conversation history for multi-turn dialogue
"""
from pymongo import MongoClient
from datetime import datetime
from typing import List, Dict, Optional
from config import config

class ConversationMemory:
    """Manages conversation history using MongoDB"""
    
    def __init__(self):
        """Initialize MongoDB connection"""
        self.enabled = False
        try:
            self.client = MongoClient(config.MONGO_URI, serverSelectionTimeoutMS=5000)
            # Test connection
            self.client.server_info()
            
            self.db = self.client[config.MONGO_DB_NAME]
            self.conversations = self.db[config.MONGO_COLLECTION]
            
            # Create indexes for faster queries
            self.conversations.create_index("session_id")
            self.conversations.create_index("timestamp")
            
            self.enabled = True
            print("✅ Connected to MongoDB for conversation memory")
        except Exception as e:
            print(f"⚠️  MongoDB not available: {str(e)}")
            print("   Conversation memory will be disabled (graceful degradation)")
            self.conversations = None
    
    def save_message(
        self, 
        session_id: str, 
        role: str, 
        content: str, 
        metadata: Optional[Dict] = None
    ) -> bool:
        """
        Save a message to conversation history
        
        Args:
            session_id: Unique session identifier
            role: 'user' or 'assistant'
            content: Message content
            metadata: Additional metadata (sources, query type, etc.)
            
        Returns:
            Success status
        """
        if not self.enabled:
            return False
        
        try:
            message = {
                "session_id": session_id,
                "role": role,
                "content": content,
                "metadata": metadata or {},
                "timestamp": datetime.utcnow()
            }
            self.conversations.insert_one(message)
            return True
        except Exception as e:
            print(f"❌ Failed to save message: {str(e)}")
            return False
    
    def get_conversation_history(
        self, 
        session_id: str, 
        limit: int = 10
    ) -> List[Dict]:
        """
        Retrieve conversation history
        
        Args:
            session_id: Session identifier
            limit: Maximum number of messages to retrieve
            
        Returns:
            List of messages in chronological order
        """
        if not self.enabled:
            return []
        
        try:
            messages = self.conversations.find(
                {"session_id": session_id}
            ).sort("timestamp", -1).limit(limit)
            
            # Reverse to get chronological order
            return list(reversed([{
                "role": msg["role"],
                "content": msg["content"],
                "metadata": msg.get("metadata", {}),
                "timestamp": msg["timestamp"]
            } for msg in messages]))
        except Exception as e:
            print(f"❌ Failed to retrieve history: {str(e)}")
            return []
    
    def clear_conversation(self, session_id: str) -> bool:
        """Clear conversation history for a session"""
        if not self.enabled:
            return False
        
        try:
            self.conversations.delete_many({"session_id": session_id})
            print(f"🗑️  Cleared conversation for session {session_id}")
            return True
        except Exception as e:
            print(f"❌ Failed to clear conversation: {str(e)}")
            return False
    
    def get_session_stats(self, session_id: str) -> Dict:
        """Get statistics for a session"""
        if not self.enabled:
            return {"total_messages": 0, "user_messages": 0, "assistant_messages": 0}
        
        try:
            total_messages = self.conversations.count_documents({"session_id": session_id})
            user_messages = self.conversations.count_documents({
                "session_id": session_id,
                "role": "user"
            })
            
            return {
                "total_messages": total_messages,
                "user_messages": user_messages,
                "assistant_messages": total_messages - user_messages
            }
        except Exception as e:
            print(f"❌ Failed to get stats: {str(e)}")
            return {"total_messages": 0, "user_messages": 0, "assistant_messages": 0}
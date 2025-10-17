"""
SQL Agent for natural language to SQL query generation
Uses LangChain SQL Agent with PostgreSQL
"""
from langchain_openai import ChatOpenAI
from langchain_community.utilities import SQLDatabase
from langchain.agents import create_sql_agent
from langchain.agents.agent_toolkits import SQLDatabaseToolkit
from langchain.agents.agent_types import AgentType
from config import config
from typing import Dict

class SQLAgent:
    """Handles natural language to SQL conversion and execution"""
    
    def __init__(self):
        """Initialize SQL Agent with PostgreSQL connection"""
        self.enabled = False
        
        try:
            # Connect to PostgreSQL
            self.db = SQLDatabase.from_uri(config.POSTGRES_URI)
            
            # Initialize LLM for SQL generation (temperature=0 for deterministic SQL)
            self.llm = ChatOpenAI(
                model=config.LLM_MODEL,
                temperature=0,
                openai_api_key=config.OPENAI_API_KEY
            )
            
            # Create SQL toolkit
            toolkit = SQLDatabaseToolkit(db=self.db, llm=self.llm)
            
            # Create SQL agent
            self.agent = create_sql_agent(
                llm=self.llm,
                toolkit=toolkit,
                agent_type=AgentType.ZERO_SHOT_REACT_DESCRIPTION,
                verbose=True,
                handle_parsing_errors=True
            )
            
            self.enabled = True
            print("✅ SQL Agent connected to PostgreSQL")
            
        except Exception as e:
            print(f"⚠️  PostgreSQL not available: {str(e)}")
            print("   SQL query functionality will be disabled")
            self.db = None
            self.agent = None
    
    def query(self, natural_language_query: str) -> Dict:
        """
        Convert natural language to SQL and execute
        
        Args:
            natural_language_query: User's question in natural language
            
        Returns:
            Dict with query result and metadata
        """
        if not self.enabled:
            return {
                "success": False,
                "result": "SQL functionality is not available. PostgreSQL database is not connected.",
                "query_type": "sql"
            }
        
        try:
            print(f"🗄️  Processing SQL query: {natural_language_query}")
            result = self.agent.run(natural_language_query)
            
            return {
                "success": True,
                "result": result,
                "query_type": "sql"
            }
            
        except Exception as e:
            print(f"❌ SQL query failed: {str(e)}")
            return {
                "success": False,
                "result": f"SQL query error: {str(e)}",
                "query_type": "sql"
            }
    
    def get_table_info(self) -> str:
        """Get information about database tables"""
        if not self.enabled:
            return "Database not connected"
        
        try:
            return self.db.get_table_info()
        except Exception as e:
            return f"Error getting table info: {str(e)}"
    
    def get_table_names(self) -> list:
        """Get list of table names"""
        if not self.enabled:
            return []
        
        try:
            return self.db.get_usable_table_names()
        except Exception as e:
            print(f"Error getting table names: {str(e)}")
            return []
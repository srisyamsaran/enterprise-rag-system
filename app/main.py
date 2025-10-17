"""
Streamlit UI for Enterprise RAG System
Interactive chat interface with document upload
"""
import streamlit as st
import sys
import os

# Add parent directory to path so we can import from app folder
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from rag_engine import RAGEngine
import uuid
import os

# Page configuration
st.set_page_config(
    page_title="Enterprise RAG System",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for better styling
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 0.5rem;
    }
    .sub-header {
        font-size: 1.2rem;
        color: #666;
        text-align: center;
        margin-bottom: 2rem;
    }
    .source-box {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        margin: 0.5rem 0;
        border-left: 4px solid #1f77b4;
    }
    .stat-card {
        background-color: #e8f4f8;
        padding: 1rem;
        border-radius: 0.5rem;
        text-align: center;
    }
    .success-message {
        padding: 1rem;
        background-color: #d4edda;
        border-left: 4px solid #28a745;
        border-radius: 0.25rem;
        margin: 1rem 0;
    }
</style>
""", unsafe_allow_html=True)

# Initialize session state
if 'session_id' not in st.session_state:
    st.session_state.session_id = str(uuid.uuid4())
    print(f"New session: {st.session_state.session_id}")

if 'rag_engine' not in st.session_state:
    with st.spinner("🔧 Initializing RAG Engine..."):
        st.session_state.rag_engine = RAGEngine()

if 'messages' not in st.session_state:
    st.session_state.messages = []

if 'document_count' not in st.session_state:
    st.session_state.document_count = 0

# Sidebar
with st.sidebar:
    st.markdown("### 📁 Document Management")
    
    # File uploader
    uploaded_files = st.file_uploader(
        "Upload PDF Documents",
        type=['pdf'],
        accept_multiple_files=True,
        help="Upload one or more PDF files to add to the knowledge base"
    )
    
    if uploaded_files and st.button("📤 Process Documents", use_container_width=True):
        with st.spinner("Processing documents..."):
            # Save uploaded files
            file_paths = []
            os.makedirs("./data/documents", exist_ok=True)
            
            for uploaded_file in uploaded_files:
                file_path = f"./data/documents/{uploaded_file.name}"
                with open(file_path, "wb") as f:
                    f.write(uploaded_file.getbuffer())
                file_paths.append(file_path)
            
            # Load into vector store
            result = st.session_state.rag_engine.load_documents(file_paths)
            
            if result["success"]:
                st.success(f"✅ {result['message']}")
                st.session_state.document_count += result['num_chunks']
            else:
                st.error(f"❌ {result['message']}")
    
    st.markdown("---")
    
    # System Stats
    st.markdown("### 📊 System Statistics")
    stats = st.session_state.rag_engine.get_stats()
    
    col1, col2 = st.columns(2)
    with col1:
        st.metric("Document Chunks", stats['vector_store']['total_chunks'])
    with col2:
        st.metric("Messages", len(st.session_state.messages))
    
    st.markdown("---")
    
    # Controls
    st.markdown("### ⚙️ Controls")
    
    if st.button("🗑️ Clear Chat", use_container_width=True):
        st.session_state.messages = []
        st.rerun()
    
    if st.button("🔄 New Session", use_container_width=True):
        st.session_state.session_id = str(uuid.uuid4())
        st.session_state.messages = []
        st.rerun()
    
    st.markdown("---")
    
    # Example queries
    st.markdown("### 💡 Example Queries")
    st.markdown("""
    **Document Questions:**
    - What is the main topic?
    - Summarize the key findings
    - What are the recommendations?
    
    **Data Questions (when SQL enabled):**
    - How many items in total?
    - What's the average value?
    """)
    
    st.markdown("---")
    st.markdown("### 🛠️ Tech Stack")
    st.markdown(f"""
    - **LLM:** {stats['llm_model']}
    - **Embeddings:** {stats['embedding_model']}
    - **Vector DB:** ChromaDB
    - **Framework:** LangChain
    """)

# Main content area
st.markdown('<p class="main-header">🤖 Enterprise RAG System</p>', unsafe_allow_html=True)
st.markdown(
    '<p class="sub-header">Multi-Modal Intelligence with Vector Search & SQL Capabilities</p>',
    unsafe_allow_html=True
)

# Display chat history
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.write(message["content"])
        
        # Display sources if available
        if "sources" in message and message["sources"]:
            with st.expander(f"📚 View {len(message['sources'])} Sources", expanded=False):
                for i, source in enumerate(message["sources"], 1):
                    st.markdown(f"""
                    <div class="source-box">
                        <strong>Source {i}</strong><br>
                        <strong>📄 File:</strong> {source['metadata']['source']}<br>
                        <strong>📄 Page:</strong> {source['metadata'].get('page', 'N/A')}<br>
                        <strong>🎯 Relevance:</strong> {source.get('similarity_score', 0):.1%}<br>
                        <details>
                            <summary><strong>View Content</strong></summary>
                            <p style="margin-top: 0.5rem; font-size: 0.9rem;">{source['content'][:500]}...</p>
                        </details>
                    </div>
                    """, unsafe_allow_html=True)

# Chat input
if prompt := st.chat_input("Ask a question about your documents..."):
    # Add user message to chat
    st.session_state.messages.append({"role": "user", "content": prompt})
    
    # Display user message
    with st.chat_message("user"):
        st.write(prompt)
    
    # Generate response
    with st.chat_message("assistant"):
        with st.spinner("🤔 Thinking..."):
            response = st.session_state.rag_engine.query(
                prompt,
                st.session_state.session_id
            )
            
            answer = response.get("answer", "I couldn't generate a response.")
            query_type = response.get("query_type", "unknown")
            
            # Display answer
            st.write(answer)
            
            # Display query type badge
            badge_color = "#28a745" if query_type == "rag" else "#007bff"
            st.markdown(
                f'<span style="background-color: {badge_color}; color: white; '
                f'padding: 0.25rem 0.75rem; border-radius: 1rem; font-size: 0.85rem; '
                f'font-weight: 500;">{query_type.upper()} Query</span>',
                unsafe_allow_html=True
            )
            
            # Display sources if available
            if "sources" in response and response["sources"]:
                with st.expander(f"📚 View {len(response['sources'])} Sources", expanded=False):
                    for i, source in enumerate(response["sources"], 1):
                        st.markdown(f"""
                        <div class="source-box">
                            <strong>Source {i}</strong><br>
                            <strong>📄 File:</strong> {source['metadata']['source']}<br>
                            <strong>📄 Page:</strong> {source['metadata'].get('page', 'N/A')}<br>
                            <strong>🎯 Relevance:</strong> {source.get('similarity_score', 0):.1%}<br>
                            <details>
                                <summary><strong>View Content</strong></summary>
                                <p style="margin-top: 0.5rem; font-size: 0.9rem;">{source['content'][:500]}...</p>
                            </details>
                        </div>
                        """, unsafe_allow_html=True)
            
            # Save assistant message
            message_data = {
                "role": "assistant",
                "content": answer,
                "query_type": query_type
            }
            if "sources" in response:
                message_data["sources"] = response["sources"]
            
            st.session_state.messages.append(message_data)

# Footer
st.markdown("---")
st.markdown(
    '<p style="text-align: center; color: #666; font-size: 0.9rem;">'
    'Built with LangChain, OpenAI GPT-4, ChromaDB, and Streamlit | '
    'Ready to migrate to AWS Bedrock'
    '</p>',
    unsafe_allow_html=True
)
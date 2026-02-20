import streamlit as st
import requests
import os

API_URL = os.getenv("API_URL", "http://localhost:8000")

st.set_page_config(page_title="RAG Q&A", page_icon="🤖", layout="wide")

st.title("🤖 RAG Document Q&A")

with st.sidebar:
    st.header("🔑 Authentication")
    
    api_key = st.text_input(
        "API Key",
        type="password",
        help="Enter your API key (starts with 'rag_')",
        value=st.session_state.get("api_key", "")
    )
    
    if api_key:
        st.session_state["api_key"] = api_key
        st.success("✓ API key set")
    else:
        st.warning("⚠ Enter API key to continue")
    
    st.markdown("---")
    
    st.header("📄 Document Upload")
    
    uploaded_file = st.file_uploader(
        "Upload Document",
        type=["pdf", "txt", "docx"],
        help="Max 50MB",
    )
    
    if uploaded_file and st.button("📤 Upload"):
        if not api_key:
            st.error("Set API key first")
        else:
            with st.spinner("Uploading..."):
                try:
                    files = {"file": (uploaded_file.name, uploaded_file, uploaded_file.type)}
                    headers = {"X-API-Key": api_key}
                    
                    response = requests.post(
                        f"{API_URL}/api/upload",
                        files=files,
                        headers=headers,
                    )
                    
                    if response.status_code == 200:
                        result = response.json()
                        st.success(f"✅ Uploaded: {result['chunks_created']} chunks")
                        st.info(f"Version: {result['version']}, Module: {result['module']}")
                    elif response.status_code == 401:
                        st.error("❌ Invalid API key")
                    elif response.status_code == 429:
                        st.error("❌ Rate limit exceeded")
                    else:
                        st.error(f"❌ Error: {response.text}")
                except requests.exceptions.ConnectionError:
                    st.error("❌ Cannot connect to API. Is the server running?")
                except Exception as e:
                    st.error(f"❌ Error: {str(e)}")
    
    st.markdown("---")
    
    if api_key:
        try:
            headers = {"X-API-Key": api_key}
            stats = requests.get(f"{API_URL}/api/stats", headers=headers)
            if stats.status_code == 200:
                data = stats.json()
                st.metric("📚 Total Chunks", data["total_chunks"])
                st.metric("📄 Documents", data["total_documents"])
        except:
            pass
    
    st.markdown("---")
    
    if st.button("🗑️ Clear All Documents"):
        if not api_key:
            st.error("Set API key first")
        elif st.checkbox("Confirm deletion"):
            try:
                headers = {"X-API-Key": api_key}
                response = requests.delete(f"{API_URL}/api/clear", headers=headers)
                if response.status_code == 200:
                    st.success("✅ Documents cleared")
                    st.rerun()
                else:
                    st.error(f"❌ Error: {response.text}")
            except Exception as e:
                st.error(f"❌ Error: {str(e)}")

st.header("💬 Ask Questions")

if "session_id" not in st.session_state:
    import uuid
    st.session_state["session_id"] = str(uuid.uuid4())

if "messages" not in st.session_state:
    st.session_state.messages = []

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

if prompt := st.chat_input("Ask about your documents..."):
    if not api_key:
        st.error("Set API key in sidebar first")
    else:
        st.session_state.messages.append({"role": "user", "content": prompt})
        
        with st.chat_message("user"):
            st.markdown(prompt)
        
        with st.chat_message("assistant"):
            with st.spinner("Thinking..."):
                try:
                    headers = {"X-API-Key": api_key, "Content-Type": "application/json"}
                    payload = {
                        "question": prompt,
                        "session_id": st.session_state["session_id"],
                    }
                    
                    response = requests.post(
                        f"{API_URL}/api/chat",
                        json=payload,
                        headers=headers,
                    )
                    
                    if response.status_code == 200:
                        result = response.json()
                        answer = result["answer"]
                        
                        st.markdown(answer)
                        
                        if result.get("confidence"):
                            st.caption(f"Confidence: {result['confidence']}")
                        
                        st.session_state.messages.append({
                            "role": "assistant",
                            "content": answer,
                        })
                    elif response.status_code == 401:
                        st.error("❌ Invalid API key")
                    elif response.status_code == 429:
                        st.error("❌ Rate limit exceeded. Wait 1 minute.")
                    else:
                        st.error(f"❌ Error: {response.text}")
                        
                except requests.exceptions.ConnectionError:
                    st.error("❌ Cannot connect to API")
                    st.info("Make sure server is running: `uvicorn app.main:app --reload`")
                except Exception as e:
                    st.error(f"❌ Error: {str(e)}")

if st.button("🔄 New Conversation"):
    st.session_state.messages = []
    st.session_state["session_id"] = str(uuid.uuid4())
    st.rerun()

st.markdown("---")
st.markdown(
    """
    <div style='text-align: center; color: #666;'>
        <p>Multi-tenant RAG System with Authentication</p>
        <p>📖 <a href='http://localhost:8000/docs'>API Docs</a> · 
           🏥 <a href='http://localhost:8000/health'>Health</a></p>
    </div>
    """,
    unsafe_allow_html=True,
)

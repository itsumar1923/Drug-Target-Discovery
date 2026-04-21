import os
import streamlit as st
from pathlib import Path

from graph_builder.build_knowledge_graph import fnc
from services.chat_graph_service import search_graph_entities
from services.chat_llm_service import answer_from_graph, answer_from_combined_methods
from services.query_rewrite_service import get_recent_messages, rewrite_question_with_context
from services.graphrag_service import get_graphrag_service, initialize_graphrag
from summary_module.pdf_summary_service import generate_summary_from_pdf
from document_preprocessing.delete_previous_data import clear_existing_pdfs, save_uploaded_pdfs
from neo4j_client.delete_db import wipe_neo4j_graph
from agents.qa_agent import (
    ask_agent, 
    ask_graphrag_vector_agent, 
    ask_graphrag_graph_agent, 
    ask_graphrag_dual_agent
)
from agents.kg_agent import build_kg
DATA_DIR = Path("data")

### Page Config

st.set_page_config(page_title="Drug Knowledge Chatbot", layout="wide")
st.title("AI Drug Evaluation System")

def save_uploaded_file(uploaded_file, subdir="data/"):
    """
    Saves the uploaded file to a temp folder under the project.
    Returns the full file path.
    """
    os.makedirs(subdir, exist_ok=True)
    file_path = os.path.join(subdir, uploaded_file.name)
    with open(file_path, "wb") as f:
        f.write(uploaded_file.getbuffer())
    return file_path

mode = st.sidebar.radio("Select Mode", ["Docs Upload", "Chatbot"])

if mode == "Chatbot":
    st.header("Biomedical Chatbot")
    
    # Retrieval method selector
    retrieval_method = st.sidebar.radio(
        "Select Retrieval Method",
        [
            "Entity Search",
            "RAG",
            "Entity Search + RAG Combined"
        ],
        help="Choose how the system retrieves and answers questions"
    )
    if "messages" not in st.session_state:
        st.session_state.messages = []

    ### replay messages
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    ### input
    if prompt := st.chat_input("Ask a biomedical question..."):
        st.session_state.messages.append({"role": "user", "content": prompt})

        with st.chat_message("user"):
            st.markdown(prompt)

        window_size = 4
        chat_history = get_recent_messages(st.session_state, window_size)

        with st.chat_message("assistant"):
            try:
                if retrieval_method == "Entity Search":
                    with st.spinner("Searching knowledge graph entities..."):
                        answer_text = ask_agent(prompt, chat_history, window_size)
                        response = "📊 **Entity Search**\n\n" + answer_text
                
                elif retrieval_method == "RAG":
                    with st.spinner("Searching with GraphRAG..."):
                        answer_text = ask_graphrag_dual_agent(prompt, chat_history, window_size)
                        response = "🤖 **RAG (Graph-Aware Retrieval)**\n\n" + answer_text
                
                else:  # Entity Search + RAG Combined
                    with st.spinner("Combining entity search and RAG..."):
                        entity_result = ask_agent(prompt, chat_history, window_size)
                        rag_result = ask_graphrag_dual_agent(prompt, chat_history, window_size)
                        
                        combined_answer = answer_from_combined_methods(entity_result, rag_result, prompt)
                        response = "🎯 **Entity Search + RAG Combined**\n\n" + combined_answer


                        
            
            except Exception as e:                    
                response = f"Sorry, something went wrong while generating the answer: {e}"
            
            st.markdown(response)
        
        # Save assistant response to chat history for context in future interactions
        st.session_state.messages.append({"role": "assistant", "content": response})

elif mode == "Docs Upload":
    st.header("Upload biomedical PDFs")

    # Let users upload multiple PDFs
    uploaded_files = st.file_uploader(
        "Upload one or more PDF files",
        type=["pdf"],
        accept_multiple_files=True,
        help="This will replace any existing PDFs in the data/ folder."
    )

    # A batch key (name + size) prevents re-processing on every Streamlit rerun
    if "last_upload_key" not in st.session_state:
        st.session_state.last_upload_key = None

    # Compute a stable signature for current uploads
    current_key = None
    if uploaded_files:
        current_key = tuple((uf.name, uf.size) for uf in uploaded_files)

    if uploaded_files:

        # Run processing only if this is a new batch
        if st.session_state.last_upload_key != current_key:

            # Clean data/ PDFs
            with st.spinner("Cleaning old PDFs from data/ ..."):
                clear_existing_pdfs()

            # Save new PDFs
            with st.spinner("Saving uploaded PDFs to data/ ..."):
                try:
                    saved_paths = save_uploaded_pdfs(uploaded_files)
                    st.success(f"Saved {len(saved_paths)} PDF(s) to data/:")
                    for p in saved_paths:
                        st.write(f"- {Path(p).name}")
                except Exception as e:
                    st.error(f"Failed to save PDFs: {e}")
                    st.stop()

            with st.spinner("Resetting Neo4j graph ..."):
                try:
                    # Full wipe (recommended in your case since it's single-db and you want a fresh rebuild)
                    wipe_neo4j_graph()
                    # If sharing DB with others, use: wipe_app_subgraph()
                    st.success("Neo4j graph wiped.")
                except Exception as e:
                    st.error(f"Failed to reset Neo4j: {e}")
                    st.stop()

            # Build knowledge graph
            with st.spinner("Building knowledge graph from the uploaded PDFs ..."):
                try:
                    build_kg(DATA_DIR)
                    st.success("Knowledge graph created from the new PDF set!")
                except Exception as e:
                    st.error(f"Failed to build knowledge graph: {e}")
                    st.stop()
            
            # Initialize GraphRAG (create vector index)
            with st.spinner("Initializing GraphRAG with vector embeddings ..."):
                try:
                    initialize_graphrag(force_reinit=True)
                    st.success("✓ GraphRAG initialized with vector index!")
                except Exception as e:
                    st.warning(f"GraphRAG initialization warning (you can still use the system): {e}")

            # Mark this batch as processed so it doesn't repeat on rerun
            st.session_state.last_upload_key = current_key

        else:
            st.info("These PDFs are already processed. Upload a different set to rebuild.")

    # Generate summaries (per PDF)
    st.markdown("---")
    st.subheader("Generate summaries")

    if st.button("Generate Summaries for All PDFs"):
        try:
            pdf_paths = [str(p.resolve()) for p in DATA_DIR.glob("*.pdf")]

            if not pdf_paths:
                st.warning("No PDFs found in data/. Upload PDFs first.")
            else:
                with st.spinner("Generating summaries using LLM ..."):
                    for p in pdf_paths:
                        try:
                            summary = generate_summary_from_pdf(p)
                            st.write(f"### Summary of {Path(p).name}:")
                            st.markdown(summary)
                        except Exception as se:
                            st.error(f"Failed to summarize {Path(p).name}: {se}")

                st.success("Summaries completed.")

        except Exception as e:
            st.error(f"Summary generation failed: {e}")
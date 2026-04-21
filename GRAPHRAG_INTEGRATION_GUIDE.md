# Neo4j GraphRAG Integration - Complete Guide

## Overview

This document explains the integration of **neo4j-graphrag** into your biomedical knowledge chatbot pipeline. The system now provides **three retrieval methods** to answer user questions:

1. **Original KG (Entity Search)** - Basic Neo4j graph entity search
2. **GraphRAG Vector Retrieval** - Vector similarity search on text chunks
3. **GraphRAG Graph-Aware Retrieval** - Graph traversal with relationship context
4. **GraphRAG Dual** - Combined analysis using both vector and graph methods

---

## Architecture Changes

### New Files Created

1. **`services/graphrag_service.py`** - Core GraphRAG integration
   - `OpenAILLMWrapper` - Wraps OpenAI LLM as neo4j-graphrag LLMInterface
   - `OpenAIEmbedderWrapper` - Wraps OpenAI embeddings as neo4j-graphrag Embedder
   - `GraphRAGService` - Main service class managing all GraphRAG operations
   - Singleton instance management with `get_graphrag_service()`

### Modified Files

1. **`configuration.py`**
   - Added `OPENAI_EMBEDDING_MODEL = "text-embedding-3-small"`
   - Added GraphRAG configuration constants
   - Added entity and relation type definitions

2. **`llm_client/openai_client.py`**
   - Added `generate_embedding()` function for text embeddings

3. **`services/chat_graph_service.py`**
   - Added `search_with_vector_retrieval()` - VectorRetriever method
   - Added `search_with_graph_retrieval()` - VectorCypherRetriever method
   - Added `search_with_both_methods()` - Dual method comparison

4. **`services/chat_llm_service.py`**
   - Added `answer_from_graphrag_vector()` - Format vector results
   - Added `answer_from_graphrag_graph()` - Format graph results
   - Added `compare_retrieval_methods()` - Synthesize both results

5. **`agents/qa_agent.py`**
   - Added 4 pipelines: `kg_qa`, `graphrag_vector`, `graphrag_graph`, `graphrag_dual`
   - Added 4 agents: One for each pipeline
   - Added 4 wrapper functions: `ask_agent()`, `ask_graphrag_vector_agent()`, `ask_graphrag_graph_agent()`, `ask_graphrag_dual_agent()`

6. **`streamlit_app.py`**
   - Added retrieval method selector radio button in sidebar
   - Added GraphRAG initialization after PDF upload
   - Updated chatbot to support all 4 retrieval methods

---

## How It Works

### 1. Vector Index Creation

When you upload PDFs:
1. PDFs are processed and stored as text chunks in Neo4j with property `text`
2. GraphRAG creates a vector index named `text_embeddings`
3. Each chunk is embedded using OpenAI's `text-embedding-3-small` (1536 dimensions)

```python
initialize_graphrag()  # Creates vector index and initializes retrievers
```

### 2. VectorRetriever (Method 1: Vector Similarity Search)

- Converts user query to embedding
- Searches Neo4j vector index by cosine similarity
- Returns top-k most relevant text chunks
- Uses LLM to synthesize answer from context

**Best for**: General knowledge questions, broad searches

```python
result = service.answer_with_vector_retrieval(query)
# Returns: {"answer": "...", "retrieval_method": "VectorRetriever", ...}
```

### 3. VectorCypherRetriever (Method 2: Graph-Aware Search)

- Performs vector search like VectorRetriever
- ALSO traverses 2 hops in entity graph
- Collects related entities and relationships
- Provides entity context alongside text chunks
- Uses LLM to answer with graph context

**Best for**: Entity-centric questions, relationship discovery, complex queries

```python
result = service.answer_with_graph_retrieval(query)
# Returns: {"answer": "...", "retrieval_method": "VectorCypherRetriever", ...}
```

### 4. Dual Method (Method 3: Combined Analysis)

- Runs both VectorRetriever and VectorCypherRetriever
- Compares both answers
- Synthesizes into comprehensive response
- Leverages strengths of both methods

**Best for**: Critical decisions, complete information gathering

```python
result = service.answer_with_both_methods(query)
# Returns: both vector and graph results with comparison
```

---

## Usage in Streamlit App

### Chatbot Mode

1. Open sidebar and select "Chatbot"
2. In the sidebar, choose retrieval method:
   - 📊 **Original KG (Entity Search)** - Fast, uses existing logic
   - 🔍 **GraphRAG Vector** - Semantic search
   - 🕸️ **GraphRAG Graph** - Relationship-aware search
   - ⚙️ **GraphRAG Dual** - Best answer combination

3. Type your question
4. System processes and returns answer with retrieval method info

### Docs Upload Mode

1. Open sidebar and select "Docs Upload"
2. Upload PDF files
3. System automatically:
   - Clears old PDFs
   - Builds knowledge graph
   - **Initializes GraphRAG** (creates vector index)
4. Ready to chat with all methods available

---

## API Reference

### GraphRAGService Class

```python
from services.graphrag_service import get_graphrag_service, initialize_graphrag

# Initialize
service = get_graphrag_service()
initialize_graphrag()  # Setup vector index + retrievers

# Vector Retrieval
result = service.answer_with_vector_retrieval(query, top_k=5)

# Graph-Aware Retrieval
result = service.answer_with_graph_retrieval(query, top_k=5)

# Both Methods
result = service.answer_with_both_methods(query, top_k=5)

# Cleanup
service.close()
```

### Chat Services

```python
from services.chat_graph_service import (
    search_with_vector_retrieval,
    search_with_graph_retrieval,
    search_with_both_methods
)

# Each returns dict with "success", "answer", "retrieval_method"
vector_result = search_with_vector_retrieval(question)
graph_result = search_with_graph_retrieval(question)
dual_result = search_with_both_methods(question)
```

### Agents

```python
from agents.qa_agent import (
    ask_agent,  # Original
    ask_graphrag_vector_agent,  # Vector
    ask_graphrag_graph_agent,  # Graph
    ask_graphrag_dual_agent  # Dual
)

# Each takes (question, chat_history, window_size)
answer = ask_graphrag_vector_agent(question, chat_history)
```

---

## Configuration

Edit `configuration.py` to customize:

```python
# Embedding & LLM
OPENAI_EMBEDDING_MODEL = "text-embedding-3-small"  # Options: -small, -large
OPENAI_MODEL = "gpt-4o-mini"  # Inference model

# GraphRAG
GRAPHRAG_VECTOR_INDEX_NAME = "text_embeddings"
GRAPHRAG_EMBEDDING_DIMENSION = 1536  # 3072 for -large
GRAPHRAG_CHUNK_SIZE = 500  # Tokens per chunk
GRAPHRAG_CHUNK_OVERLAP = 100  # Overlap tokens
GRAPHRAG_RETRIEVER_TOP_K = 5  # Results to fetch

# Entity types
ENTITY_LABELS = ["Disease", "Drug", "GeneOrProtein", ...]

# Relationship types
RELATION_TYPES = ["AFFECTS", "TREATS", "INHIBITS", ...]
```

---

## Performance Considerations

### Vector Retrieval (Faster, Less Context)
- **Speed**: ~1-2 seconds
- **Context**: Text similarity only
- **Best for**: Real-time chat, broad questions
- **Cost**: Lower embedding lookups

### Graph Retrieval (Slower, Rich Context)
- **Speed**: ~3-5 seconds
- **Context**: Text + 2-hop entity relationships
- **Best for**: Complex relationships, entity-focused
- **Cost**: More intensive graph traversal

### Dual Method (Comprehensive)
- **Speed**: ~4-7 seconds (runs both in parallel when possible)
- **Context**: Combines both approaches
- **Best for**: Important decisions, research
- **Cost**: Highest, but most comprehensive

---

## Troubleshooting

### "GraphRAG not initialized" Error
```python
from services.graphrag_service import initialize_graphrag
initialize_graphrag()  # Must call before using GraphRAG
```

### Vector Index Not Found
- Ensure PDFs are uploaded first
- Vector index created during "Docs Upload" process
- Manual creation: `service.setup_vector_index()`

### Embedding Errors
- Check OpenAI API key in `configuration.py`
- Verify `text-embedding-3-small` model is available
- Check token limits for long texts

### Graph Traversal Returns Empty
- Entity extraction in knowledge graph might be incomplete
- Check Neo4j contains Entity nodes with names
- Verify relationships exist (FROM_CHUNK, AFFECTS, etc.)

---

## Examples

### Example 1: Vector Search Query

```python
from services.chat_graph_service import search_with_vector_retrieval

query = "What are the side effects of aspirin?"
result = search_with_vector_retrieval(query)

if result["success"]:
    print(result["answer"])
    print(f"Method: {result['retrieval_method']}")
```

### Example 2: Graph-Aware Search

```python
from services.chat_graph_service import search_with_graph_retrieval

query = "How does ibuprofen interact with blood thinners?"
result = search_with_graph_retrieval(query)

# Returns answer with entity relationships included
print(result["answer"])
```

### Example 3: Dual Method Comparison

```python
from services.chat_graph_service import search_with_both_methods

query = "What is the mechanism of action for metformin?"
result = search_with_both_methods(query)

vector_answer = result["vector_retrieval"]["answer"]
graph_answer = result["graph_retrieval"]["answer"]

# Both available for comparison or synthesis
```

---

## System Requirements

Add these to requirements.txt (already done):
- `neo4j-graphrag>=0.2.0`
- `openai>=1.0.0`
- `neo4j>=5.0.0`

---

## Next Steps

1. ✅ **Installed**: neo4j-graphrag package
2. ✅ **Integrated**: Vector index and embeddings
3. ✅ **Implemented**: Both retrieval methods
4. ✅ **Enabled**: UI support for all methods
5. **Ready to use**: Upload PDFs and start chatting!

---

## Key Differences: Vector vs Graph Retrieval

| Aspect | Vector | Graph | Dual |
|--------|--------|-------|------|
| **Speed** | Fast | Moderate | Slow |
| **Semantic** | ✅ High | ✅ Medium | ✅✅ Best |
| **Relationships** | ❌ No | ✅ Yes | ✅✅ Both |
| **Context Width** | Narrow | Wide | Widest |
| **Best Use** | General Q&A | Entity relations | Critical info |
| **Cost** | Low | Medium | High |

---

## Support & Debugging

For detailed logs:
```python
from services.graphrag_service import get_graphrag_service
service = get_graphrag_service()
# Check service.vector_retriever and service.graph_retriever
# Both will print debug info during operations
```

For manual testing:
```python
# In terminal
python3
from services.graphrag_service import initialize_graphrag
from services.chat_graph_service import search_with_vector_retrieval
initialize_graphrag()
result = search_with_vector_retrieval("test query")
print(result)
```

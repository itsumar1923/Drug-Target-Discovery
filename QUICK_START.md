# Quick Start Guide - Neo4j GraphRAG Chatbot

## Prerequisites

1. Python 3.8+ installed
2. Neo4j running at `neo4j://127.0.0.1:7687`
3. Valid OpenAI API key in `configuration.py`

## Installation & Setup

### 1. Install Dependencies
```bash
cd /Users/umarfaruksarkar/Desktop/demo
pip install -r requirements.txt
```

### 2. Verify Configuration
Edit `configuration.py` and confirm:
```python
OPENAI_API_KEY = "your-key-here"  # Must be set
NEO4J_URI = "neo4j://127.0.0.1:7687"
NEO4J_USERNAME = "neo4j"
NEO4J_PASSWORD = "first@123"  # Adjust if needed
```

### 3. Start Streamlit App
```bash
streamlit run streamlit_app.py
```
Opens at: `http://localhost:8501`

---

## Workflow

### Step 1: Upload Documents

1. Select **"Docs Upload"** in sidebar
2. Click **"Upload one or more PDF files"**
3. Select your biomedical PDFs
4. Wait for:
   - ✓ PDFs saved
   - ✓ Neo4j reset
   - ✓ Knowledge graph built
   - ✓ GraphRAG initialized (vector index created)

### Step 2: Ask Questions

1. Select **"Chatbot"** in sidebar
2. Choose retrieval method from **"Select Retrieval Method"**:
   - 📊 **Original KG** - Entity-based search (fastest)
   - 🔍 **GraphRAG Vector** - Semantic search (balanced)
   - 🕸️ **GraphRAG Graph** - Relationship-aware (most context)
   - ⚙️ **GraphRAG Dual** - Both methods combined (best answer)
3. Type your question in the chat input
4. Get answer with source information

---

## Method Comparison

### Use Original KG When:
- ✓ You need fast responses
- ✓ Searching for specific entities
- ✓ Questions are entity-centric
- Time: ~1-2 seconds

### Use GraphRAG Vector When:
- ✓ Questions are semantic/general
- ✓ Need semantic understanding
- ✓ Good balance of speed & quality
- Time: ~2-3 seconds

### Use GraphRAG Graph When:
- ✓ Need relationship context
- ✓ Questions span multiple entities
- ✓ Want complete picture
- ✓ Willing to wait for comprehensive answer
- Time: ~3-5 seconds

### Use GraphRAG Dual When:
- ✓ Making important decisions
- ✓ Research purposes
- ✓ Need validation from multiple approaches
- ✓ Time is not critical
- Time: ~4-7 seconds

---

## Example Questions

### For Drug/Disease Database:
1. "What are the side effects of metformin?"
2. "Which drugs treat Type 2 diabetes?"
3. "How does lisinopril work?"
4. "What interactions exist between aspirin and warfarin?"
5. "List contraindications for ACE inhibitors"

### Testing Each Method:

**Try Vector Search for:**
```
"What are the primary uses of statins?"
→ Returns semantic matches from text chunks
```

**Try Graph Search for:**
```
"Which genes are affected by diabetes?"
→ Returns entity relationships + text
```

**Try Dual for:**
```
"Explain the mechanism of insulin resistance in obesity"
→ Returns comprehensive analysis from both perspectives
```

---

## Python API Usage

### Direct Service Usage
```python
from services.graphrag_service import get_graphrag_service, initialize_graphrag

# Initialize
initialize_graphrag()
service = get_graphrag_service()

# Query with vector retrieval
result = service.answer_with_vector_retrieval("What causes hypertension?")
print(result["answer"])

# Query with graph retrieval
result = service.answer_with_graph_retrieval("What are ACE inhibitors?")
print(result["answer"])

# Query with both
result = service.answer_with_both_methods("Drug interactions")
print(result["vector_retrieval"]["answer"])
print(result["graph_retrieval"]["answer"])
```

### Agent Usage
```python
from agents.qa_agent import (
    ask_agent,
    ask_graphrag_vector_agent,
    ask_graphrag_graph_agent,
    ask_graphrag_dual_agent
)

question = "What is the treatment for hypertension?"
chat_history = []  # Empty for first question

# Use different agents
answer1 = ask_agent(question, chat_history)
answer2 = ask_graphrag_vector_agent(question, chat_history)
answer3 = ask_graphrag_graph_agent(question, chat_history)
answer4 = ask_graphrag_dual_agent(question, chat_history)
```

### Service-Level Usage
```python
from services.chat_graph_service import (
    search_with_vector_retrieval,
    search_with_graph_retrieval,
    search_with_both_methods
)

query = "drug interactions"

result1 = search_with_vector_retrieval(query)
result2 = search_with_graph_retrieval(query)
result3 = search_with_both_methods(query)

if result1["success"]:
    print(result1["answer"])
```

---

## Troubleshooting

### Issue: "VectorRetriever not initialized"
**Solution**: 
```python
from services.graphrag_service import initialize_graphrag
initialize_graphrag()  # Must run before queries
```

### Issue: "OpenAI API error"
**Solution**:
- Check API key in `configuration.py`
- Verify account has credits
- Test: `python -c "import openai; print('OK')"`

### Issue: "No results found"
**Possible causes**:
- PDFs not uploaded yet
- Knowledge graph building incomplete
- Empty PDFs
**Solution**: Re-upload PDFs and wait for full processing

### Issue: "Neo4j connection failed"
**Solution**:
- Verify Neo4j is running: `neo4j start`
- Check URI in `configuration.py`
- Test connection manually

---

## Performance Tips

### To Speed Up Responses:
1. Use **Original KG** method (fastest)
2. Use **Vector Search** with lower top_k (default: 5)
3. Reduce GRAPHRAG_CHUNK_SIZE in configuration.py

### To Improve Answer Quality:
1. Use **Graph Search** or **Dual** method
2. Ensure PDFs have good content
3. Upload more comprehensive documents

### To Save API Costs:
1. Use **Vector** method (fewer LLM calls)
2. Reduce `top_k` parameter
3. Use smaller models in configuration

---

## Advanced Configuration

Edit `configuration.py`:

```python
# Switch to faster but simpler model
OPENAI_MODEL = "gpt-4o-mini"  # or "gpt-3.5-turbo"

# Adjust retrieval parameters
GRAPHRAG_RETRIEVER_TOP_K = 3  # Lower = faster, fewer results
GRAPHRAG_CHUNK_SIZE = 250  # Lower = more chunks, more context

# Use larger embeddings for better quality
OPENAI_EMBEDDING_MODEL = "text-embedding-3-large"  # Default: -small
GRAPHRAG_EMBEDDING_DIMENSION = 3072  # Update if using -large

# Deeper graph traversal (slower but more context)
# Modify VectorCypherRetriever in graphrag_service.py
# Change: max_knowledge_distance=2 → 3 or 4
```

---

## File Structure

```
/Users/umarfaruksarkar/Desktop/demo/
├── streamlit_app.py                    # Main UI
├── configuration.py                    # Settings
├── requirements.txt                    # Dependencies
│
├── services/
│   ├── graphrag_service.py            # ← CORE GraphRAG logic
│   ├── chat_graph_service.py           # Retrieval methods
│   ├── chat_llm_service.py             # LLM formatting
│   └── query_rewrite_service.py        # Question rewriting
│
├── agents/
│   ├── qa_agent.py                     # ← 4 pipelines + agents
│   └── kg_agent.py
│
├── llm_client/
│   └── openai_client.py                # ← Embeddings added
│
├── neo4j_client/
│   └── neo4j_client.py
│
├── graph_builder/
│   └── build_knowledge_graph.py
│
├── GRAPHRAG_INTEGRATION_GUIDE.md       # ← Documentation
└── ARCHITECTURE.md                     # ← System design
```

---

## Support

For detailed documentation:
- **Integration Guide**: `GRAPHRAG_INTEGRATION_GUIDE.md`
- **Architecture**: `ARCHITECTURE.md`

For source code:
- **GraphRAG Core**: `services/graphrag_service.py` (400 lines)
- **Agents**: `agents/qa_agent.py` (300+ lines)

---

## Key Takeaways

✅ **Two retrieval methods** working in parallel:
  - Vector similarity (fast, semantic)
  - Graph-aware (comprehensive, context-rich)

✅ **Four query modes** available:
  - Original entity search
  - Vector only
  - Graph only
  - Combined dual analysis

✅ **Fully integrated** with existing pipeline:
  - Uses OpenAI models
  - Runs in Streamlit UI
  - Works with existing PDF upload flow

✅ **Production ready**:
  - Error handling
  - Singleton pattern for service
  - Configurable parameters
  - Clear logging

---

## Next Steps

1. Run `streamlit run streamlit_app.py`
2. Upload sample PDFs
3. Try each retrieval method
4. Compare results
5. Choose preferred method(s) for your use case

Enjoy your enhanced biomedical chatbot! 🚀

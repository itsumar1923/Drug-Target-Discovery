# Neo4j GraphRAG API Reference

## Quick API Lookup

### GraphRAG Service

```python
from services.graphrag_service import get_graphrag_service, initialize_graphrag

# Initialize (call once)
initialize_graphrag(force_reinit: bool = False) -> None

# Get service instance
service = get_graphrag_service() -> GraphRAGService

# Vector retrieval
service.answer_with_vector_retrieval(
    query: str, 
    top_k: int = 5
) -> Dict[str, Any]

# Graph retrieval  
service.answer_with_graph_retrieval(
    query: str,
    top_k: int = 5
) -> Dict[str, Any]

# Both methods
service.answer_with_both_methods(
    query: str,
    top_k: int = 5
) -> Dict[str, Any]

# Setup (manual)
service.setup_vector_index() -> None
service.initialize_retrievers() -> None

# Cleanup
service.close() -> None
```

### Chat Graph Service

```python
from services.chat_graph_service import (
    search_with_vector_retrieval,
    search_with_graph_retrieval,
    search_with_both_methods,
    search_graph_entities,
    extract_entities_from_question
)

# Vector retrieval
search_with_vector_retrieval(question: str) -> Dict
# Returns: {"success": bool, "answer": str, "retrieval_method": str, "error": str}

# Graph retrieval
search_with_graph_retrieval(question: str) -> Dict
# Returns: {"success": bool, "answer": str, "retrieval_method": str, "error": str}

# Both methods
search_with_both_methods(question: str) -> Dict
# Returns: {
#   "query": str,
#   "vector_retrieval": {...},
#   "graph_retrieval": {...},
#   "retrieval_methods": str
# }

# Original methods (still available)
search_graph_entities(question: str) -> List[str]
extract_entities_from_question(question: str) -> List[str]
```

### Chat LLM Service

```python
from services.chat_llm_service import (
    answer_from_graphrag_vector,
    answer_from_graphrag_graph,
    compare_retrieval_methods,
    answer_from_graph,
    summarize_text
)

# Format vector result
answer_from_graphrag_vector(
    question: str,
    answer_dict: Dict,
    chat_history: Optional[List] = None
) -> str

# Format graph result
answer_from_graphrag_graph(
    question: str,
    answer_dict: Dict,
    chat_history: Optional[List] = None
) -> str

# Synthesize both results
compare_retrieval_methods(
    question: str,
    vector_result: Dict,
    graph_result: Dict
) -> str

# Original LLM methods
answer_from_graph(
    question: str,
    graph_context: str,
    chat_history: Optional[List] = None
) -> str

summarize_text(text: str) -> str
```

### QA Agents

```python
from agents.qa_agent import (
    ask_agent,
    ask_graphrag_vector_agent,
    ask_graphrag_graph_agent,
    ask_graphrag_dual_agent
)

# Original KG agent
ask_agent(
    question: str,
    chat_history: Optional[List[Dict]] = None,
    window_size: int = 4
) -> str

# Vector retrieval agent
ask_graphrag_vector_agent(
    question: str,
    chat_history: Optional[List[Dict]] = None,
    window_size: int = 4
) -> str

# Graph retrieval agent
ask_graphrag_graph_agent(
    question: str,
    chat_history: Optional[List[Dict]] = None,
    window_size: int = 4
) -> str

# Dual retrieval agent
ask_graphrag_dual_agent(
    question: str,
    chat_history: Optional[List[Dict]] = None,
    window_size: int = 4
) -> str
```

### OpenAI Client

```python
from llm_client.openai_client import (
    generate_text_response,
    generate_json_response,
    generate_embedding
)

# Text generation
generate_text_response(
    prompt: str,
    temperature: float = 0.2
) -> str

# JSON generation
generate_json_response(
    prompt: str,
    temperature: float = 0.0
) -> str

# Embedding generation (NEW)
generate_embedding(text: str) -> List[float]
# Returns: 1536-dimensional embedding vector
```

---

## Return Value Structures

### Vector/Graph Retrieval Result

```python
{
    "answer": str,                          # The generated answer
    "retrieval_method": str,                # Method name (e.g., "VectorRetriever (Vector Similarity Search)")
    "top_k": int,                          # Number of results used
    "success": bool,                        # Operation status
    "error": Optional[str]                  # Error message if failed
}
```

### Dual Method Result

```python
{
    "query": str,
    "vector_retrieval": {
        "answer": str,
        "retrieval_method": str,
        "top_k": int,
        "success": bool,
        "error": Optional[str]
    },
    "graph_retrieval": {
        "answer": str,
        "retrieval_method": str,
        "top_k": int,
        "success": bool,
        "error": Optional[str]
    },
    "retrieval_methods": str                # "Both VectorRetriever and VectorCypherRetriever"
}
```

### Embedding Result

```python
[
    0.001234,
    -0.005678,
    0.002341,
    ...
    # Total 1536 floats for text-embedding-3-small
]
```

---

## Usage Examples

### Example 1: Basic Vector Search
```python
from services.graphrag_service import get_graphrag_service, initialize_graphrag

# Initialize once
initialize_graphrag()

# Get service
service = get_graphrag_service()

# Ask question
query = "What are the side effects of aspirin?"
result = service.answer_with_vector_retrieval(query, top_k=5)

print(result["answer"])
print(f"Method: {result['retrieval_method']}")
```

### Example 2: Graph-Aware Search
```python
from services.chat_graph_service import search_with_graph_retrieval

query = "How do statins interact with other medications?"
result = search_with_graph_retrieval(query)

if result["success"]:
    print(result["answer"])
else:
    print(f"Error: {result['error']}")
```

### Example 3: Using Both Methods
```python
from agents.qa_agent import ask_graphrag_dual_agent

question = "Explain the pathophysiology of type 2 diabetes"
chat_history = []

answer = ask_graphrag_dual_agent(question, chat_history)
print(answer)
```

### Example 4: Text Embedding
```python
from llm_client.openai_client import generate_embedding

text = "Metformin is used to treat type 2 diabetes"
embedding = generate_embedding(text)

print(f"Embedding dimensions: {len(embedding)}")  # 1536
print(f"First 5 values: {embedding[:5]}")
```

### Example 5: Complete Pipeline
```python
from services.graphrag_service import initialize_graphrag, get_graphrag_service
from services.chat_graph_service import search_with_both_methods
from services.chat_llm_service import compare_retrieval_methods

# Initialize
initialize_graphrag()

# Get both results
dual_result = search_with_both_methods("What is insulin resistance?")

vector_result = dual_result["vector_retrieval"]
graph_result = dual_result["graph_retrieval"]

# Synthesize
if vector_result["success"] and graph_result["success"]:
    synthesis = compare_retrieval_methods(
        "What is insulin resistance?",
        vector_result,
        graph_result
    )
    print(synthesis)
```

### Example 6: In Streamlit App
```python
import streamlit as st
from agents.qa_agent import (
    ask_graphrag_vector_agent,
    ask_graphrag_graph_agent,
    ask_graphrag_dual_agent
)

method = st.selectbox("Choose method", 
    ["Vector", "Graph", "Dual"])

question = st.text_input("Your question")

if question:
    if method == "Vector":
        answer = ask_graphrag_vector_agent(question, None)
    elif method == "Graph":
        answer = ask_graphrag_graph_agent(question, None)
    else:
        answer = ask_graphrag_dual_agent(question, None)
    
    st.write(answer)
```

---

## Configuration Parameters

### In `configuration.py`

```python
# LLM Configuration
OPENAI_API_KEY = "sk-..."                           # Your API key
OPENAI_MODEL = "gpt-4o-mini"                       # LLM model
OPENAI_EMBEDDING_MODEL = "text-embedding-3-small" # Embedding model

# Neo4j Configuration  
NEO4J_URI = "neo4j://127.0.0.1:7687"               # Connection
NEO4J_USERNAME = "neo4j"                            # Username
NEO4J_PASSWORD = "first@123"                        # Password

# GraphRAG Configuration
GRAPHRAG_VECTOR_INDEX_NAME = "text_embeddings"      # Index name
GRAPHRAG_EMBEDDING_DIMENSION = 1536                 # Embedding size
GRAPHRAG_CHUNK_SIZE = 500                           # Tokens/chunk
GRAPHRAG_CHUNK_OVERLAP = 100                        # Overlap tokens
GRAPHRAG_RETRIEVER_TOP_K = 5                        # Results to fetch

# Entity/Relationship Types
ENTITY_LABELS = [
    "Disease", "Drug", "GeneOrProtein", "Molecule",
    "SideEffect", "Indication", "Mechanism"
]

RELATION_TYPES = [
    "AFFECTS", "ASSOCIATED_WITH", "AUTHORED", "CAUSES",
    "CORRELATES_WITH", "DESCRIBED_IN", "DIAGNOSES",
    "TREATS", "INHIBITS", "ACTIVATES", "INTERACTS_WITH"
]
```

---

## Error Handling

### Common Errors and Solutions

```python
# Error: GraphRAG not initialized
try:
    result = service.answer_with_vector_retrieval(query)
except AttributeError:
    initialize_graphrag()  # Must call first

# Error: Vector index not found
try:
    result = service.answer_with_vector_retrieval(query)
except Exception as e:
    if "vector" in str(e).lower():
        service.setup_vector_index()  # Create index
        service.initialize_retrievers()  # Reinit retrievers

# Error: OpenAI API limit
try:
    result = search_with_vector_retrieval(query)
except Exception as e:
    if "rate_limit" in str(e):
        # Wait and retry
        import time
        time.sleep(60)

# Check success before using result
result = search_with_graph_retrieval(query)
if result.get("success"):
    print(result["answer"])
else:
    print(f"Error: {result.get('error')}")
```

---

## Best Practices

### 1. Initialize Once
```python
# Good
initialize_graphrag()  # Call once at startup
for query in queries:
    result = search_with_vector_retrieval(query)

# Bad
for query in queries:
    initialize_graphrag()  # Wasteful!
    result = search_with_vector_retrieval(query)
```

### 2. Check Success Status
```python
result = search_with_graph_retrieval(query)
if result["success"]:
    use_answer(result["answer"])
else:
    handle_error(result["error"])
```

### 3. Use Appropriate Method
```python
# Fast queries: Use vector
result = service.answer_with_vector_retrieval(query)

# Entity relations: Use graph
result = service.answer_with_graph_retrieval(query)

# Important decisions: Use dual
result = service.answer_with_both_methods(query)
```

### 4. Handle Chat History
```python
# Maintain history for context
chat_history = [
    {"role": "user", "content": "What is diabetes?"},
    {"role": "assistant", "content": "Diabetes is..."}
]

# Pass to agent
answer = ask_graphrag_vector_agent(
    "What about treatment?",
    chat_history
)
```

### 5. Cleanup Resources
```python
# At application shutdown
service = get_graphrag_service()
service.close()  # Close driver connection
```

---

## Performance Tuning

### For Speed
```python
# Reduce results
result = service.answer_with_vector_retrieval(query, top_k=3)

# Use smaller chunks
GRAPHRAG_CHUNK_SIZE = 250  # in configuration.py

# Use vector only (not graph)
answer = service.answer_with_vector_retrieval(query)
```

### For Quality
```python
# More results
result = service.answer_with_graph_retrieval(query, top_k=10)

# Use dual method
result = service.answer_with_both_methods(query)

# Larger chunks
GRAPHRAG_CHUNK_SIZE = 750  # in configuration.py
```

### For Cost Optimization
```python
# Use smaller embedding model (if possible)
OPENAI_EMBEDDING_MODEL = "text-embedding-3-small"  # Default

# Reduce top_k
service.answer_with_vector_retrieval(query, top_k=3)

# Avoid dual method for non-critical queries
```

---

## Integration Checklist

- [ ] Updated `requirements.txt`
- [ ] Updated `configuration.py` with API key
- [ ] Imported GraphRAG service in your code
- [ ] Called `initialize_graphrag()` at startup
- [ ] Tested `search_with_vector_retrieval()`
- [ ] Tested `search_with_graph_retrieval()`
- [ ] Tested `ask_graphrag_dual_agent()`
- [ ] Integrated with your UI/workflow
- [ ] Set appropriate `top_k` for your use case
- [ ] Configured embedding model for your needs

---

## Troubleshooting Guide

| Error | Cause | Solution |
|-------|-------|----------|
| "GraphRAG not initialized" | Missing `initialize_graphrag()` | Call `initialize_graphrag()` once at startup |
| "Vector index not found" | PDFs not uploaded/indexed | Upload PDFs via "Docs Upload" mode |
| "OpenAI API error" | Invalid key or rate limit | Check API key in configuration.py |
| "Neo4j connection failed" | Neo4j not running | Start Neo4j: `neo4j start` |
| "No results returned" | Empty knowledge graph | Ensure PDFs uploaded and processed |
| "Timeout error" | Slow graph traversal | Use smaller top_k or vector method |

---

## Version Info

- **neo4j-graphrag**: >= 0.2.0
- **openai**: >= 1.0.0
- **neo4j**: >= 5.0.0
- **Python**: >= 3.8

---

## Additional Resources

- **Guide**: `GRAPHRAG_INTEGRATION_GUIDE.md`
- **Architecture**: `ARCHITECTURE.md`
- **Quick Start**: `QUICK_START.md`
- **Implementation**: `IMPLEMENTATION_SUMMARY.md`

---

*Last Updated: April 2026*
*For questions: Check documentation files*

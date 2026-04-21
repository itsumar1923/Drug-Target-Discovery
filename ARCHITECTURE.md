# Neo4j GraphRAG Pipeline - Architecture Overview

## Data Flow Diagram

```
┌─────────────────────────────────────────────────────────────┐
│                      USER INPUT (Question)                   │
└────────────────────────┬────────────────────────────────────┘
                         │
        ┌────────────────┼────────────────┐
        │                │                │
        ▼                ▼                ▼
    [KG Lookup]    [Vector Search]  [Graph Search]
        │                │                │
        │         ┌──────▼───────┐  ┌────▼──────────┐
        │         │  Embedding   │  │  Embedding    │
        │         │  (OpenAI)    │  │  (OpenAI)     │
        │         └──────┬───────┘  └────┬──────────┘
        │                │               │
        │         ┌──────▼───────────────▼─────┐
        │         │   Neo4j Vector Index      │
        │         │   (text_embeddings)       │
        │         └──────┬────────────────────┘
        │                │
        ▼                ▼
    [Entity       [Text Chunks    [Related Entities
     Context]      + Embeddings]    + Relationships]
        │                │                │
        └────────────────┼────────────────┘
                         │
                ┌────────▼──────────┐
                │   OpenAI LLM      │
                │   (Synthesis)     │
                └────────┬──────────┘
                         │
                         ▼
           ┌─────────────────────────────┐
           │    FINAL ANSWER + METADATA   │
           │  - Source                    │
           │  - Retrieval Method          │
           │  - Confidence/Context        │
           └─────────────────────────────┘
```

## Processing Pipeline

### Mode 1: Original KG (Entity Search)
```
User Question
    ↓
Extract Entities (LLM)
    ↓
Neo4j Graph Lookup (match entities + relationships)
    ↓
Format Results
    ↓
LLM Answer Generation
    ↓
Response
```

### Mode 2: VectorRetriever (Vector Similarity)
```
User Question
    ↓
Generate Query Embedding (OpenAI)
    ↓
Vector Search in Neo4j Index (Cosine Similarity)
    ↓
Retrieve Top-k Text Chunks
    ↓
LLM Answer Generation from Chunks
    ↓
Response (+ retrieval metadata)
```

### Mode 3: VectorCypherRetriever (Graph-Aware)
```
User Question
    ↓
Generate Query Embedding (OpenAI)
    ↓
Vector Search + Cypher Traversal (2 hops)
    ├─→ Find nearest text chunks
    └─→ Traverse entity graph (MATCH relationships)
    ↓
Collect Text + Entity Context + Relationships
    ↓
LLM Answer Generation with Full Context
    ↓
Response (+ enriched metadata)
```

### Mode 4: Dual Method (Combined)
```
User Question
    ├─→ [VectorRetriever Pipeline]
    │   ↓
    │   [Answer A + Context A]
    │
    └─→ [VectorCypherRetriever Pipeline]
        ↓
        [Answer B + Context B]
    
    ↓
    Synthesize Both Answers (LLM)
    ↓
    Final Comprehensive Response
```

## System Architecture

```
┌──────────────────────────────────────────────────────────────────┐
│                       STREAMLIT APP                              │
│  ┌────────────────────────────────────────────────────────────┐  │
│  │ Sidebar: Retrieval Method Selector                        │  │
│  │  • Original KG                                            │  │
│  │  • GraphRAG Vector                                        │  │
│  │  • GraphRAG Graph                                         │  │
│  │  • GraphRAG Dual                                          │  │
│  └────────────────────────────────────────────────────────────┘  │
└────────┬─────────────────────────────────────────────────────────┘
         │
    ┌────▼──────────────────────────────────────────┐
    │           QA AGENTS (agents/qa_agent.py)      │
    │                                               │
    │  • Original KG Agent                         │
    │  • GraphRAG Vector Agent                     │
    │  • GraphRAG Graph Agent                      │
    │  • GraphRAG Dual Agent                       │
    │                                               │
    │  Each agent has corresponding pipeline       │
    └────┬──────────────────────────────────────────┘
         │
    ┌────▼──────────────────────────────────────────┐
    │      CHAT SERVICES (services/)                │
    │                                               │
    │  • chat_graph_service.py                     │
    │    - search_with_vector_retrieval()          │
    │    - search_with_graph_retrieval()           │
    │    - search_with_both_methods()              │
    │                                               │
    │  • chat_llm_service.py                       │
    │    - answer_from_graphrag_vector()           │
    │    - answer_from_graphrag_graph()            │
    │    - compare_retrieval_methods()             │
    │                                               │
    │  • graphrag_service.py (CORE)                │
    │    - GraphRAGService class                   │
    │    - OpenAILLMWrapper                        │
    │    - OpenAIEmbedderWrapper                   │
    │    - Retriever management                    │
    └────┬──────────────────────────────────────────┘
         │
    ┌────▼──────────────────────────────────────────┐
    │      EXTERNAL SERVICES                        │
    │                                               │
    │  ┌──────────────────────────────────────────┐ │
    │  │ OpenAI API                              │ │
    │  │ - LLM: gpt-4o-mini                      │ │
    │  │ - Embeddings: text-embedding-3-small   │ │
    │  └──────────────────────────────────────────┘ │
    │                                               │
    │  ┌──────────────────────────────────────────┐ │
    │  │ Neo4j Graph Database                    │ │
    │  │ - Knowledge Graph (entities + rels)     │ │
    │  │ - Vector Index (text_embeddings)        │ │
    │  │ - Text Chunks (with embeddings)         │ │
    │  └──────────────────────────────────────────┘ │
    └────────────────────────────────────────────────┘
```

## Key Components

### 1. GraphRAGService (Main Orchestrator)
- **Location**: `services/graphrag_service.py`
- **Responsibility**: Manage retrievers, coordinate search
- **Methods**:
  - `setup_vector_index()` - Create vector index
  - `initialize_retrievers()` - Initialize both retrievers
  - `answer_with_vector_retrieval()` - VectorRetriever search
  - `answer_with_graph_retrieval()` - VectorCypherRetriever search
  - `answer_with_both_methods()` - Dual search

### 2. OpenAILLMWrapper
- **Purpose**: Implement neo4j-graphrag LLMInterface with OpenAI
- **Used by**: Entity extraction, answer generation

### 3. OpenAIEmbedderWrapper
- **Purpose**: Implement neo4j-graphrag Embedder with OpenAI
- **Used by**: Vector index creation, query embedding

### 4. VectorRetriever
- **From**: neo4j-graphrag library
- **Input**: Query embedding
- **Process**: Vector similarity search on chunks
- **Output**: Top-k relevant text chunks

### 5. VectorCypherRetriever
- **From**: neo4j-graphrag library
- **Input**: Query embedding + Cypher template
- **Process**: Vector search + 2-hop entity traversal
- **Output**: Text chunks + entity relationships

## Data Structures

### Vector Index
```
Neo4j Vector Index: "text_embeddings"
├─ Index Type: Vector (cosine similarity)
├─ Indexed On: Chunk nodes
├─ Property: embedding (1536 dims)
├─ Similarity: cosine
└─ Vector Space: OpenAI embeddings
```

### Knowledge Graph Structure
```
Entities (nodes):
├─ Disease
├─ Drug
├─ GeneOrProtein
├─ Molecule
├─ SideEffect
├─ Indication
└─ Mechanism

Relationships:
├─ AFFECTS
├─ ASSOCIATED_WITH
├─ CAUSES
├─ TREATS
├─ INHIBITS
├─ ACTIVATES
└─ INTERACTS_WITH

Special:
├─ Chunk (text segments)
├─ FROM_CHUNK (links entities to source chunks)
└─ Text chunks contain embedding property
```

## Configuration Flow

```
configuration.py
├─ OPENAI_API_KEY
├─ OPENAI_MODEL (gpt-4o-mini)
├─ OPENAI_EMBEDDING_MODEL (text-embedding-3-small)
├─ GRAPHRAG_VECTOR_INDEX_NAME (text_embeddings)
├─ GRAPHRAG_EMBEDDING_DIMENSION (1536)
├─ GRAPHRAG_RETRIEVER_TOP_K (5)
├─ GRAPHRAG_CHUNK_SIZE (500)
├─ GRAPHRAG_CHUNK_OVERLAP (100)
├─ ENTITY_LABELS (Disease, Drug, ...)
└─ RELATION_TYPES (AFFECTS, TREATS, ...)
     ↓
     Used by: GraphRAGService, Agents, Services
```

## Query Processing Timeline

```
T=0ms    User enters question
T=10ms   Question sent to agent
T=50ms   Query rewritten with context
T=100ms  ┌─ Vector method:
         │  • Generate embedding: ~200ms
         │  • Search vector index: ~50ms
T=350ms  │  • LLM synthesis: ~300ms
T=350ms  └─ Total: ~400-500ms

T=100ms  ┌─ Graph method:
         │  • Generate embedding: ~200ms
         │  • Vector search: ~50ms
         │  • Cypher traversal (2 hops): ~150ms
T=500ms  │  • LLM synthesis: ~350ms
T=500ms  └─ Total: ~600-700ms

T=50ms   ┌─ Dual method:
         │  • Run both in parallel: ~700ms
         │  • Combine results: ~100ms
T=800ms  └─ Total: ~700-800ms
```

## Error Handling Flow

```
            ┌─────────────────────┐
            │   User Query        │
            └────────┬────────────┘
                     │
         ┌───────────▼───────────┐
         │ Validate Vector Index │
         └─────────┬─────┬───────┘
                   │     │
              [OK] │     │ [Error]
                   │     └──→ Try manual init
                   │
         ┌─────────▼──────────┐
         │ Try Vector Search  │
         └─────────┬──────────┘
                   │
         ┌─────────▼──────────────┐
         │ Success? Fallback?     │
         │ (Vector → Graph → KG)  │
         └──────────┬─────────────┘
                    │
         ┌──────────▼──────────┐
         │ Format & Return     │
         └─────────────────────┘
```

## Performance Characteristics

| Operation | Time | Resources |
|-----------|------|-----------|
| Generate Embedding | ~50-200ms | API call to OpenAI |
| Vector Search | ~50-100ms | Neo4j index lookup |
| Graph Traversal (2-hop) | ~150-250ms | Neo4j pattern match |
| LLM Synthesis | ~300-500ms | OpenAI API call |
| Total Vector Method | ~400-600ms | Low |
| Total Graph Method | ~600-900ms | Medium |
| Total Dual Method | ~900-1200ms | High |

---

## Next Steps for Production

1. **Caching**: Add Redis for embedding cache
2. **Batch Processing**: Handle multiple queries in parallel
3. **Monitoring**: Add metrics for performance tracking
4. **Indexing**: Create additional indices for common queries
5. **Fine-tuning**: Optimize prompt templates for your domain
6. **Cost Optimization**: Consider using smaller embedding models

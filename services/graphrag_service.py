"""
GraphRAG Service - Integrates neo4j-graphrag with OpenAI embeddings and LLM.
Provides two retrieval methods: VectorRetriever and VectorCypherRetriever.
"""

import asyncio
from typing import Optional, List, Dict

# Neo4j GraphRAG imports
from neo4j_graphrag.llm.base import LLMInterface, LLMResponse
from neo4j_graphrag.embeddings.base import Embedder
from neo4j_graphrag.indexes import create_vector_index
from neo4j_graphrag.retrievers import VectorRetriever, VectorCypherRetriever
from neo4j_graphrag.generation import GraphRAG, RagTemplate
import neo4j

# OpenAI imports
from llm_client.openai_client import generate_text_response, generate_embedding
from configuration import (
    OPENAI_API_KEY,
    OPENAI_MODEL,
    OPENAI_EMBEDDING_MODEL,
    NEO4J_URI,
    NEO4J_USERNAME,
    NEO4J_PASSWORD,
    GRAPHRAG_VECTOR_INDEX_NAME,
    GRAPHRAG_EMBEDDING_DIMENSION,
    GRAPHRAG_RETRIEVER_TOP_K
)


# ─────────────────────────────────────────────────────────────────────────────
# 1. CUSTOM LLM WRAPPER (neo4j-graphrag LLMInterface → OpenAI)
# ─────────────────────────────────────────────────────────────────────────────

class OpenAILLMWrapper(LLMInterface):
    """
    Wraps OpenAI API as a neo4j-graphrag LLMInterface.
    Used for entity extraction and RAG answer generation.
    """

    def __init__(self, model_name: str = OPENAI_MODEL, model_params: dict = None):
        super().__init__(model_name=model_name, model_params=model_params or {})

    def invoke(
        self,
        input: str,
        message_history=None,
        system_instruction: str = None,
    ) -> LLMResponse:
        """
        Synchronously invoke the LLM with the given input.
        """
        temperature = self.model_params.get("temperature", 0.0)
        
        # Build the full prompt with system instruction if provided
        if system_instruction:
            full_prompt = f"{system_instruction}\n\n{input}"
        else:
            full_prompt = input

        # Call OpenAI API
        response_text = generate_text_response(full_prompt, temperature=temperature)
        
        return LLMResponse(content=response_text)

    async def ainvoke(
        self,
        input: str,
        message_history=None,
        system_instruction: str = None,
    ) -> LLMResponse:
        """
        Asynchronously invoke the LLM (run sync in executor).
        """
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(
            None, lambda: self.invoke(input, message_history, system_instruction)
        )


# ─────────────────────────────────────────────────────────────────────────────
# 2. CUSTOM EMBEDDER (neo4j-graphrag Embedder → OpenAI)
# ─────────────────────────────────────────────────────────────────────────────

class OpenAIEmbedderWrapper(Embedder):
    """
    Wraps OpenAI embedding API as a neo4j-graphrag Embedder.
    Used for generating text embeddings for vector search.
    """

    def __init__(self, model: str = OPENAI_EMBEDDING_MODEL):
        super().__init__()
        self.model = model

    def embed_query(self, text: str) -> list[float]:
        """
        Generate embedding for a query or text using OpenAI.
        """
        embedding = generate_embedding(text)
        print(f"    [EMBED] Generated embedding ({len(embedding)} dims)")
        return embedding


# ─────────────────────────────────────────────────────────────────────────────
# 3. GRAPHRAG SERVICE CLASS
# ─────────────────────────────────────────────────────────────────────────────

class GraphRAGService:
    """
    Manages GraphRAG setup, vector index creation, and both retrieval methods.
    """

    def __init__(self):
        """Initialize GraphRAG service with Neo4j driver and LLM/Embedder."""
        print("\n[GRAPHRAG] Initializing GraphRAG Service...")
        
        # Initialize Neo4j driver
        self.driver = neo4j.GraphDatabase.driver(
            NEO4J_URI,
            auth=(NEO4J_USERNAME, NEO4J_PASSWORD)
        )
        print(f"✓ Neo4j driver initialized: {NEO4J_URI}")

        # Initialize LLM and Embedder
        self.llm = OpenAILLMWrapper(
            model_name=OPENAI_MODEL,
            model_params={"temperature": 0.0}
        )
        print(f"✓ LLM initialized: {OPENAI_MODEL}")

        self.embedder = OpenAIEmbedderWrapper(model=OPENAI_EMBEDDING_MODEL)
        print(f"✓ Embedder initialized: {OPENAI_EMBEDDING_MODEL}")

        # Retrievers (will be initialized on first use)
        self.vector_retriever = None
        self.graph_retriever = None
        self.vector_rag = None
        self.graph_rag = None

        print("✓ GraphRAG Service initialized")

    def setup_vector_index(self):
        """
        Create vector index on Neo4j for text chunks.
        Should be called once after uploading documents.
        """
        print(f"\n[GRAPHRAG] Setting up vector index '{GRAPHRAG_VECTOR_INDEX_NAME}'...")
        
        try:
            create_vector_index(
                self.driver,
                name=GRAPHRAG_VECTOR_INDEX_NAME,
                label="Chunk",
                embedding_property="embedding",
                dimensions=GRAPHRAG_EMBEDDING_DIMENSION,
                similarity_fn="cosine",
            )
            print(f"✓ Vector index created/verified: {GRAPHRAG_VECTOR_INDEX_NAME}")
        except Exception as e:
            print(f"⚠ Vector index setup warning: {e}")

    def initialize_retrievers(self):
        """
        Initialize both VectorRetriever and VectorCypherRetriever.
        Should be called once after vector index is set up.
        """
        if self.vector_retriever is not None:
            print("[GRAPHRAG] Retrievers already initialized")
            return

        print(f"\n[GRAPHRAG] Initializing retrievers...")

        # VectorRetriever: Simple vector similarity search
        print("  - VectorRetriever (vector similarity search)...")
        self.vector_retriever = VectorRetriever(
            self.driver,
            index_name=GRAPHRAG_VECTOR_INDEX_NAME,
            embedder=self.embedder,
            return_properties=["text"],
        )
        print("  ✓ VectorRetriever ready")

        # VectorCypherRetriever: Graph-aware retrieval with entity relationships
        print("  - VectorCypherRetriever (graph-aware search)...")
        self.graph_retriever = VectorCypherRetriever(
            self.driver,
            index_name=GRAPHRAG_VECTOR_INDEX_NAME,
            embedder=self.embedder,
            retrieval_query="""
// 1) Find chunk with vector similarity
WITH node AS chunk

// 2) Traverse entity graph: find entities related to chunk and their relationships
MATCH (chunk)-[:FROM_CHUNK]->(entity)-[rel:!FROM_CHUNK]->(related_node)
WITH chunk, entity, rel, related_node

// 3) Collect entities and relationships for context
WITH collect(DISTINCT {
    name: entity.name,
    label: labels(entity)[0],
    property: properties(entity)
}) AS entities,
collect(DISTINCT {
    type: type(rel),
    source: entity.name,
    target: related_node.name,
    properties: properties(rel)
}) AS relationships,
chunk

// 4) Return chunk text + relationship context
RETURN chunk.text +
    '\n\n[Related Entities and Relationships:]\n' +
    apoc.text.join(
        [ent IN entities | ent.name + ' (' + ent.label + ')'],
        '\n'
    ) +
    '\n\n[Relationships:]\n' +
    apoc.text.join(
        [rel IN relationships | rel.source + ' -[' + rel.type + ']-> ' + rel.target],
        '\n'
    ) AS info
            """
        )
        print("  ✓ VectorCypherRetriever ready")

        # Initialize RAG pipelines
        print(f"\n[GRAPHRAG] Initializing RAG pipelines...")
        
        rag_template = RagTemplate(
            template="""Answer the Question using the following Context. Only respond with information mentioned in the Context. Do not inject any speculative information not mentioned.

# Question:
{query_text}

# Context:
{context}

# Answer:
""",
            expected_inputs=["query_text", "context"],
        )

        self.vector_rag = GraphRAG(
            llm=self.llm,
            retriever=self.vector_retriever,
            prompt_template=rag_template
        )
        print("  ✓ Vector RAG pipeline ready")

        self.graph_rag = GraphRAG(
            llm=self.llm,
            retriever=self.graph_retriever,
            prompt_template=rag_template
        )
        print("  ✓ Graph RAG pipeline ready")

        print("✓ All retrievers initialized")

    def answer_with_vector_retrieval(self, query: str, top_k: int = GRAPHRAG_RETRIEVER_TOP_K) -> Dict:
        """
        Answer query using VectorRetriever (vector similarity search).
        
        Args:
            query: The user question
            top_k: Number of top results to retrieve
            
        Returns:
            Dict with answer, context, and retrieval method
        """
        if self.vector_rag is None:
            return {"error": "GraphRAG not initialized. Call setup_vector_index() and initialize_retrievers() first."}

        print(f"\n[VECTOR RETRIEVAL] Processing query: {query}")
        try:
            result = self.vector_rag.search(
                query,
                retriever_config={"top_k": top_k}
            )
            return {
                "answer": result.answer,
                "retrieval_method": "VectorRetriever (Vector Similarity Search)",
                "top_k": top_k,
                "success": True
            }
        except Exception as e:
            print(f"✗ Vector retrieval error: {e}")
            return {
                "error": str(e),
                "retrieval_method": "VectorRetriever",
                "success": False
            }

    def answer_with_graph_retrieval(self, query: str, top_k: int = GRAPHRAG_RETRIEVER_TOP_K) -> Dict:
        """
        Answer query using VectorCypherRetriever (graph-aware search with relationships).
        
        Args:
            query: The user question
            top_k: Number of top results to retrieve
            
        Returns:
            Dict with answer, context, and retrieval method
        """
        if self.graph_rag is None:
            return {"error": "GraphRAG not initialized. Call setup_vector_index() and initialize_retrievers() first."}

        print(f"\n[GRAPH RETRIEVAL] Processing query: {query}")
        try:
            result = self.graph_rag.search(
                query,
                retriever_config={"top_k": top_k}
            )
            return {
                "answer": result.answer,
                "retrieval_method": "VectorCypherRetriever (Graph-Aware Search)",
                "top_k": top_k,
                "success": True
            }
        except Exception as e:
            print(f"✗ Graph retrieval error: {e}")
            return {
                "error": str(e),
                "retrieval_method": "VectorCypherRetriever",
                "success": False
            }

    def answer_with_both_methods(self, query: str, top_k: int = GRAPHRAG_RETRIEVER_TOP_K) -> Dict:
        """
        Answer query using both retrieval methods and combine results.
        
        Args:
            query: The user question
            top_k: Number of top results to retrieve
            
        Returns:
            Dict with answers from both methods
        """
        print(f"\n[DUAL RETRIEVAL] Processing query with both methods: {query}")
        
        vector_result = self.answer_with_vector_retrieval(query, top_k)
        graph_result = self.answer_with_graph_retrieval(query, top_k)
        
        return {
            "query": query,
            "vector_retrieval": vector_result,
            "graph_retrieval": graph_result,
            "retrieval_methods": "Both VectorRetriever and VectorCypherRetriever"
        }

    def close(self):
        """Close the Neo4j driver connection."""
        if self.driver:
            self.driver.close()
            print("[GRAPHRAG] Driver connection closed")


# ─────────────────────────────────────────────────────────────────────────────
# 4. SINGLETON INSTANCE
# ─────────────────────────────────────────────────────────────────────────────

# Global instance (lazy loaded)
_graphrag_service: Optional[GraphRAGService] = None


def get_graphrag_service() -> GraphRAGService:
    """
    Get or create the singleton GraphRAG service instance.
    """
    global _graphrag_service
    if _graphrag_service is None:
        _graphrag_service = GraphRAGService()
    return _graphrag_service


def initialize_graphrag(force_reinit: bool = False):
    """
    Initialize GraphRAG service with vector index and retrievers.
    
    Args:
        force_reinit: Force reinitialization even if already initialized
    """
    service = get_graphrag_service()
    if force_reinit or service.vector_retriever is None:
        service.setup_vector_index()
        service.initialize_retrievers()

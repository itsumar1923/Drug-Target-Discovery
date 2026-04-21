import asyncio
import json
from typing import Dict, List, Optional

from autogen_agentchat.agents import AssistantAgent
from autogen_ext.models.openai import OpenAIChatCompletionClient
from autogen_core.tools import FunctionTool

from services.chat_graph_service import (
    search_graph_entities,
    search_with_vector_retrieval,
    search_with_graph_retrieval,
    search_with_both_methods
)
from services.chat_llm_service import (
    answer_from_graph,
    answer_from_graphrag_vector,
    answer_from_graphrag_graph,
    compare_retrieval_methods
)
from services.query_rewrite_service import rewrite_question_with_context

from configuration import OPENAI_API_KEY, OPENAI_MODEL


# OpenAI Client

model_client = OpenAIChatCompletionClient(
    model=OPENAI_MODEL,
    api_key=OPENAI_API_KEY,
)


# -------------------------
# QA Pipelines
# -------------------------

def kg_qa_pipeline(
    question: str,
    chat_history: Optional[List[Dict]] = None,
    window_size: int = 4,
) -> str:
    """Original KG pipeline with entity search."""
    rewritten = rewrite_question_with_context(question, chat_history)
    print(f"Rewritten question: {rewritten}")

    try:
        graph_results = search_graph_entities(rewritten)
    except Exception:
        graph_results = []

    if graph_results:

        graph_context = "\n".join(graph_results)
        print(f"Graph context:\n{graph_context}")
        graph_context = f"Graph context:\n{graph_context}\n\n"

        return answer_from_graph(rewritten, graph_context)

    return "The information is not available in the knowledge graph."


def graphrag_vector_pipeline(
    question: str,
    chat_history: Optional[List[Dict]] = None,
    window_size: int = 4,
) -> str:
    """GraphRAG pipeline using VectorRetriever (vector similarity search)."""
    rewritten = rewrite_question_with_context(question, chat_history)
    print(f"\n[VECTOR] Rewritten question: {rewritten}")
    
    try:
        result = search_with_vector_retrieval(rewritten)
        if result.get("success"):
            return answer_from_graphrag_vector(rewritten, result)
        else:
            return f"Error: {result.get('error', 'Unknown error')}"
    except Exception as e:
        print(f"Vector pipeline error: {e}")
        return f"Error in vector retrieval pipeline: {str(e)}"


def graphrag_graph_pipeline(
    question: str,
    chat_history: Optional[List[Dict]] = None,
    window_size: int = 4,
) -> str:
    """GraphRAG pipeline using VectorCypherRetriever (graph-aware search)."""
    rewritten = rewrite_question_with_context(question, chat_history)
    print(f"\n[GRAPH] Rewritten question: {rewritten}")
    
    try:
        result = search_with_graph_retrieval(rewritten)
        if result.get("success"):
            return answer_from_graphrag_graph(rewritten, result)
        else:
            return f"Error: {result.get('error', 'Unknown error')}"
    except Exception as e:
        print(f"Graph pipeline error: {e}")
        return f"Error in graph retrieval pipeline: {str(e)}"


def graphrag_dual_pipeline(
    question: str,
    chat_history: Optional[List[Dict]] = None,
    window_size: int = 4,
) -> str:
    """GraphRAG pipeline using both retrieval methods combined."""
    rewritten = rewrite_question_with_context(question, chat_history)
    print(f"\n[DUAL] Rewritten question: {rewritten}")
    
    try:
        dual_result = search_with_both_methods(rewritten)
        vector_result = dual_result.get("vector_retrieval", {})
        graph_result = dual_result.get("graph_retrieval", {})
        
        if vector_result.get("success") and graph_result.get("success"):
            return compare_retrieval_methods(rewritten, vector_result, graph_result)
        elif vector_result.get("success"):
            return answer_from_graphrag_vector(rewritten, vector_result)
        elif graph_result.get("success"):
            return answer_from_graphrag_graph(rewritten, graph_result)
        else:
            return "Error: Both retrieval methods failed"
    except Exception as e:
        print(f"Dual pipeline error: {e}")
        return f"Error in dual retrieval pipeline: {str(e)}"


# -------------------------
# Tools
# -------------------------

qa_tool = FunctionTool(
    kg_qa_pipeline,
    name="kg_qa_pipeline",
    description="Answer biomedical questions using the Neo4j knowledge graph (original method)",
)

graphrag_vector_tool = FunctionTool(
    graphrag_vector_pipeline,
    name="graphrag_vector_pipeline",
    description="Answer biomedical questions using GraphRAG VectorRetriever (vector similarity search)",
)

graphrag_graph_tool = FunctionTool(
    graphrag_graph_pipeline,
    name="graphrag_graph_pipeline",
    description="Answer biomedical questions using GraphRAG VectorCypherRetriever (graph-aware retrieval)",
)

graphrag_dual_tool = FunctionTool(
    graphrag_dual_pipeline,
    name="graphrag_dual_pipeline",
    description="Answer biomedical questions using both GraphRAG retrieval methods combined",
)


# -------------------------
# Agents
# -------------------------

def create_qa_agent():
    """Original QA agent."""
    return AssistantAgent(
        name="BiomedicalChatbot",
        model_client=model_client,
        tools=[qa_tool],
        system_message=(
            "You are a biomedical chatbot. "
            "You MUST use the tool kg_qa_pipeline to answer questions. "
            "Return only the final answer."
        ),
    )


def create_graphrag_vector_agent():
    """GraphRAG VectorRetriever agent."""
    return AssistantAgent(
        name="GraphRAGVectorChatbot",
        model_client=model_client,
        tools=[graphrag_vector_tool],
        system_message=(
            "You are a biomedical chatbot powered by GraphRAG. "
            "You MUST use the tool graphrag_vector_pipeline to answer questions using vector similarity search. "
            "Return only the final answer."
        ),
    )


def create_graphrag_graph_agent():
    """GraphRAG VectorCypherRetriever agent."""
    return AssistantAgent(
        name="GraphRAGGraphChatbot",
        model_client=model_client,
        tools=[graphrag_graph_tool],
        system_message=(
            "You are a biomedical chatbot powered by GraphRAG. "
            "You MUST use the tool graphrag_graph_pipeline to answer questions using graph-aware retrieval. "
            "Return only the final answer."
        ),
    )


def create_graphrag_dual_agent():
    """GraphRAG dual retrieval agent."""
    return AssistantAgent(
        name="GraphRAGDualChatbot",
        model_client=model_client,
        tools=[graphrag_dual_tool],
        system_message=(
            "You are a biomedical chatbot powered by GraphRAG. "
            "You MUST use the tool graphrag_dual_pipeline to answer questions using both vector and graph-aware retrieval. "
            "Return only the final answer."
        ),
    )


# Create all agents
qa_agent = create_qa_agent()
graphrag_vector_agent = create_graphrag_vector_agent()
graphrag_graph_agent = create_graphrag_graph_agent()
graphrag_dual_agent = create_graphrag_dual_agent()


# -------------------------
# History Sanitization
# -------------------------

def sanitize_history(chat_history):

    safe = []

    for msg in chat_history or []:

        if isinstance(msg, dict):

            role = msg.get("role", "user")
            content = msg.get("content", "")

            safe.append({"role": role, "content": str(content)})

    return safe


# -------------------------
# Async Agent Runner
# -------------------------

async def _run_agent_turn(agent, question, chat_history, window_size):

    safe_history = sanitize_history(chat_history)

    task = (
        f"Question: {question}\n"
        f"Recent chat history: {json.dumps(safe_history)}\n"
        "Use your assigned tool to answer."
    )

    result = await agent.run(task=task)

    if not result.messages:
        return ""

    for msg in reversed(result.messages):

        content = msg.content

        if isinstance(content, str) and content.strip():
            return content

    return ""


# Sync Wrappers

def ask_agent(question, chat_history, window_size=4):
    """Use original KG pipeline."""
    try:
        response = asyncio.run(
            _run_agent_turn(qa_agent, question, chat_history, window_size)
        )
    except RuntimeError:
        loop = asyncio.new_event_loop()
        response = loop.run_until_complete(
            _run_agent_turn(qa_agent, question, chat_history, window_size)
        )
        loop.close()

    return response if response else "No information available."


def ask_graphrag_vector_agent(question, chat_history, window_size=4):
    """Use GraphRAG VectorRetriever pipeline."""
    try:
        response = asyncio.run(
            _run_agent_turn(graphrag_vector_agent, question, chat_history, window_size)
        )
    except RuntimeError:
        loop = asyncio.new_event_loop()
        response = loop.run_until_complete(
            _run_agent_turn(graphrag_vector_agent, question, chat_history, window_size)
        )

    return response


def ask_graphrag_graph_agent(question, chat_history, window_size=4):
    """Use GraphRAG VectorCypherRetriever pipeline."""
    try:
        response = asyncio.run(
            _run_agent_turn(graphrag_graph_agent, question, chat_history, window_size)
        )
    except RuntimeError:
        loop = asyncio.new_event_loop()
        response = loop.run_until_complete(
            _run_agent_turn(graphrag_graph_agent, question, chat_history, window_size)
        )

    return response


def ask_graphrag_dual_agent(question, chat_history, window_size=4):
    """Use GraphRAG dual retrieval pipeline."""
    try:
        response = asyncio.run(
            _run_agent_turn(graphrag_dual_agent, question, chat_history, window_size)
        )
    except RuntimeError:
        loop = asyncio.new_event_loop()
        response = loop.run_until_complete(
            _run_agent_turn(graphrag_dual_agent, question, chat_history, window_size)
        )

        loop.close()

    return response if response else "No information available."
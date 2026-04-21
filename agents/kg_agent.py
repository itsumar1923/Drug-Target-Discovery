import os
import asyncio
from typing import List
from autogen_agentchat.agents import AssistantAgent
from autogen_ext.models.openai import OpenAIChatCompletionClient
from autogen_core.tools import FunctionTool

from document_preprocessing.pdf_reader import read_pdf
from document_preprocessing.chunking import context_aware_chunk

from graph_builder.extract_entities import extract_entities_from_chunk
from graph_builder.merge_entities import merge_extractions
from graph_builder.insert_knowledge_with_relationship import insert_knowledge

from configuration import OPENAI_API_KEY, OPENAI_MODEL


model_client = OpenAIChatCompletionClient(
    model=OPENAI_MODEL,
    api_key=OPENAI_API_KEY,
)



def kg_build_pipeline(pdf_path: str) -> str:
    """
    Build Knowledge Graph from PDF
    """

    text = read_pdf(pdf_path)

    chunks = context_aware_chunk(text)

    chunk_results = []

    for chunk in chunks:

        extracted = extract_entities_from_chunk(chunk)

        chunk_results.append(extracted)

    merged = merge_extractions(chunk_results)

    insert_knowledge(merged)

    return f"Knowledge Graph built successfully from {pdf_path}"


# Tool


kg_tool = FunctionTool(
    kg_build_pipeline,
    name="kg_build_pipeline",
    description="Process a biomedical PDF and build knowledge graph.",
)


# Agent


def create_kg_agent():

    return AssistantAgent(
        name="KnowledgeGraphBuilder",
        model_client=model_client,
        tools=[kg_tool],
        system_message=(
            "You are a biomedical knowledge graph builder.\n "
            "YAlways use available tools> Never hallucinate. Return the final status message after building the knowledge graph from the PDF, "
            "teps you must follow: 1.Read PDF  2.Chunk text  3.Extract entities  4.Merge results  5.Insert into Neo4j. "
        ),
    )


kg_agent = create_kg_agent()


# Run Function


async def run_kg_builder(pdf_path: str):
    files: List[str] = [f for f in os.listdir(pdf_path) if f.lower().endswith(".pdf")]
    if not files:
        return "No PDF files found in the specified directory."
    
    for file in files:
        full_path = os.path.join(pdf_path, file)
        task = (
            f"call tool 'kg_build_pipeline' with argument '{full_path}' to build knowledge graph from this PDF."
            f" Return the final status message after building the knowledge graph from the PDF."
        )
        result = await kg_agent.run(task=task)

        status = result.messages[-1].content if result.messages else "No response from KG builder."
        print(status)
    return "Knowledge graph build finished for all PDFs."


# Synchronous wrapper for Streamlit
def build_kg(pdf_path: str):
    return asyncio.run(run_kg_builder(pdf_path))
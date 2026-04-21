from neo4j_client.neo4j_client import get_session
from llm_client.openai_client import generate_json_response
from services.graphrag_service import get_graphrag_service, initialize_graphrag
import json


def extract_entities_from_question(question):
    prompt = f"""
Extract multiple biomedical entities (drug, disease, gene, target, side-effect)
from user question.

Return JSON format:
{{
    "entities": ["entity1", "entity2", ...]
}}

Question:
{question}
"""

    response = generate_json_response(prompt, temperature=0)
    try:
        data = json.loads(response)
        return data.get("entities", [])
    except:
        return []


def search_graph_entities(question):
    entities = extract_entities_from_question(question)
    if not entities:
        return []

    results = []
    with get_session() as session:
        for entity in entities:
            query = """
            MATCH (n)
            WHERE toLower(n.name) = toLower($entity)
            MATCH (n)-[r]-(m)
            RETURN n.name AS source, type(r) AS rel, m.name AS target
            LIMIT 20
            """
            data = session.run(query, entity=entity)
            for record in data:
                results.append(
                    f"{record['source']} -[{record['rel']}]-> {record['target']}"
                )
    print("in chat_graph_service, search_graph_entities results:", results)
    return results


def search_with_vector_retrieval(question):
    """
    Search and answer using GraphRAG VectorRetriever (vector similarity).
    """
    try:
        initialize_graphrag()
        service = get_graphrag_service()
        result = service.answer_with_vector_retrieval(question)
        return result
    except Exception as e:
        print(f"Error in vector retrieval: {e}")
        return {"error": str(e), "success": False}


def search_with_graph_retrieval(question):
    """
    Search and answer using GraphRAG VectorCypherRetriever (graph-aware).
    """
    try:
        initialize_graphrag()
        service = get_graphrag_service()
        result = service.answer_with_graph_retrieval(question)
        return result
    except Exception as e:
        print(f"Error in graph retrieval: {e}")
        return {"error": str(e), "success": False}


def search_with_both_methods(question):
    """
    Search and answer using both GraphRAG retrieval methods.
    """
    try:
        initialize_graphrag()
        service = get_graphrag_service()
        result = service.answer_with_both_methods(question)
        return result
    except Exception as e:
        print(f"Error in dual retrieval: {e}")
        return {"error": str(e), "success": False}
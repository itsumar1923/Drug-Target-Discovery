from llm_client.openai_client import generate_text_response


def answer_from_graph(question, graph_context, chat_history=None):

    system_prompt = """
You are a biomedical AI assistant specialized in drug knowledge.
Use:
1. Knowledge graph context (primary source)
2. Previous conversation (for resolving previous references)

Answer clearly, accurately, and scientifically.
"""

    user_prompt = f"""
Previous Conversation:
{chat_history if chat_history else None}

Knowledge Graph Context:
{graph_context}

Current Question:
{question}

Answer:
"""

    # Combine prompts
    full_prompt = system_prompt + "\n\n" + user_prompt

    response = generate_text_response(full_prompt, temperature=0.2)

    return response.strip()


def summarize_text(text):
    prompt = f"""
Provide a detailed but concise summary of the following biomedical PDF content.

--- CONTENT START ---
{text}
--- CONTENT END ---

Write the summary clearly in paragraphs.
"""
    return generate_text_response(prompt, temperature=0.2)


def answer_from_graphrag_vector(question, answer_dict, chat_history=None):
    """
    Format and enhance GraphRAG VectorRetriever answer with context.
    """
    if not answer_dict.get("success"):
        return f"Unable to retrieve answer: {answer_dict.get('error', 'Unknown error')}"
    
    answer = answer_dict.get("answer", "")
    retrieval_method = answer_dict.get("retrieval_method", "")
    
    return f"""
{answer}

---
[Retrieved using: {retrieval_method}]
""".strip()


def answer_from_graphrag_graph(question, answer_dict, chat_history=None):
    """
    Format and enhance GraphRAG VectorCypherRetriever answer with context.
    """
    if not answer_dict.get("success"):
        return f"Unable to retrieve answer: {answer_dict.get('error', 'Unknown error')}"
    
    answer = answer_dict.get("answer", "")
    retrieval_method = answer_dict.get("retrieval_method", "")
    
    return f"""
{answer}

---
[Retrieved using: {retrieval_method}]
""".strip()


def compare_retrieval_methods(question, vector_result, graph_result):
    """
    Generate a comprehensive answer comparing both retrieval methods.
    """
    vector_answer = vector_result.get("answer", "No answer from vector retrieval")
    graph_answer = graph_result.get("answer", "No answer from graph retrieval")
    
    comparison_prompt = f"""
The user asked: "{question}"

Here are two different AI-generated answers from different retrieval methods:

METHOD 1 - Vector Similarity Retrieval:
{vector_answer}

METHOD 2 - Graph-Aware Retrieval:
{graph_answer}

Synthesize these two perspectives into one comprehensive, coherent answer.
Focus on accuracy and completeness. Prefer information that appears in both methods.
"""
    
    synthesized_answer = generate_text_response(comparison_prompt, temperature=0.1)
    
    return f"""
{synthesized_answer}

---
[Method 1 (Vector): {vector_result.get('retrieval_method', 'N/A')}]
[Method 2 (Graph): {graph_result.get('retrieval_method', 'N/A')}]
""".strip()
def answer_from_combined_methods(entity_result, rag_result, question):
    """
    Combine entity search and GraphRAG results for the best comprehensive answer.
    """
    synthesis_prompt = f"""
You are a biomedical AI assistant. Combine information from two retrieval methods to provide the most comprehensive and accurate answer.

METHOD 1 - Entity Search (Knowledge Graph):
{entity_result}

METHOD 2 - GraphRAG (Vector + Graph Retrieval):
{rag_result}

QUESTION: {question}

INSTRUCTIONS:
1. Combine the most relevant and accurate information from both methods
2. Prioritize information that appears in both methods for higher confidence
3. Use entity search for factual drug/disease information
4. Use GraphRAG for contextual relationships and detailed explanations
5. Resolve any conflicts by preferring the more detailed/comprehensive information
6. Provide a single, coherent answer without mentioning the methods

FINAL ANSWER:
"""
    
    combined_answer = generate_text_response(synthesis_prompt, temperature=0.1)
    
    return combined_answer.strip()

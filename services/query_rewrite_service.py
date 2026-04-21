from llm_client.openai_client import generate_text_response


def get_recent_messages(session_state, window_Size=4):
    if "messages" not in session_state:
        return ""

    messages = session_state.messages

    if not messages:
        return ""

    recent_messages = messages[-window_Size:]

    conversation = ""

    for msg in recent_messages:
        role = msg.get("role", "")
        content = msg.get("content", "")
        conversation += f"{role.capitalize()}: {content}\n"

    return conversation


def rewrite_question_with_context(question, chat_history):
    system_prompt = """
You are a biomedical query rewriter assistant.

Your task:
Rewrite the current question into a standalone question.

Rules:
1. Replace pronouns like 'it', 'they', 'that drug' ... with the correct entity from the conversation.
2. Keep meaning identical.
3. Do NOT answer the question.
4. Only return the rewritten question.
"""

    user_prompt = f"""
Conversation History:
{chat_history if chat_history else None}

Current Question:
{question}

Rewritten Standalone Question:
"""

    # Combine system + user prompt
    full_prompt = system_prompt + "\n\n" + user_prompt

    response = generate_text_response(full_prompt, temperature=0.0)

    return response.strip()
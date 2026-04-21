from openai import OpenAI
from configuration import OPENAI_API_KEY, OPENAI_MODEL, OPENAI_EMBEDDING_MODEL

client = OpenAI(api_key=OPENAI_API_KEY)


def generate_text_response(prompt, temperature=0.2):
    response = client.chat.completions.create(
        model=OPENAI_MODEL,
        messages=[
            {"role": "user", "content": prompt}
        ],
        temperature=temperature
    )

    return response.choices[0].message.content


def generate_json_response(prompt, temperature=0.0):
    response = client.chat.completions.create(
        model=OPENAI_MODEL,
        messages=[
            {"role": "user", "content": prompt}
        ],
        temperature=temperature,
        response_format={"type": "json_object"}
    )

    return response.choices[0].message.content


def generate_embedding(text: str) -> list[float]:
    """
    Generate embedding for text using OpenAI embedding model.
    
    Args:
        text: The text to embed
        
    Returns:
        List of floats representing the embedding vector
    """
    response = client.embeddings.create(
        model=OPENAI_EMBEDDING_MODEL,
        input=text
    )
    return response.data[0].embedding
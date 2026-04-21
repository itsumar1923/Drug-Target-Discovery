import json
import re
from llm_client.openai_client import generate_json_response


def extract_entities_from_chunk(chunk: str):
    prompt = f"""
You are a biomedical knowledge graph extractor.

Extract entities from this scientific section.

Return ONLY valid JSON.
Do NOT include explanations.
Do NOT include markdown.
Do NOT wrap in ```.

Format:
{{
    "drugs": [],
    "diseases": [],
    "molecules": [],
    "targets": [],
    "side_effects": [],
    "relationships": [
        {{
            "source": "...",
            "relationship": "...",
            "target": "..."
        }}
    ]
}}

Section:
{chunk}
"""

    # This already returns a STRING
    response_text = generate_json_response(prompt, temperature=0.0)

    print("\nRAW LLM RESPONSE:\n", response_text)

    # Extract JSON safely in case model wraps it
    match = re.search(r"\{.*\}", response_text, re.DOTALL)

    if match:
        try:
            parsed = json.loads(match.group())
            print("PARSED DATA:", parsed)
            return parsed
        except json.JSONDecodeError as e:
            print("JSON decode error:", e)

    print("⚠ Returning empty structure")

    return {
        "drugs": [],
        "diseases": [],
        "molecules": [],
        "targets": [],
        "side_effects": [],
        "relationships": []
    }
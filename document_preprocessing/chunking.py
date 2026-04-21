import re

def context_aware_chunk(text: str, max_chars: int = 4000):
    """
    Splits document based on scientific section headers,
    then enforces max character size.
    """

    section_pattern = r"(Introduction|Background|Methods|Materials and Methods|Results|Discussion)"
    parts = re.split(section_pattern, text)

    chunks = []
    current_chunk = ""

    for part in parts:
        if len(current_chunk) + len(part) <= max_chars:
            current_chunk += part + "\n"
        else:
            if current_chunk.strip():
                chunks.append(current_chunk.strip())
            current_chunk = part + "\n"

    if current_chunk.strip():
        chunks.append(current_chunk.strip())

    return chunks
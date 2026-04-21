from document_preprocessing.pdf_reader import read_pdf
from llm_client.openai_client import generate_text_response
from document_preprocessing.chunking import context_aware_chunk


def chunk_summarizer(chunk):
    prompt = f"""
You are a biomedical research assistant.
Summarize the following section of a scientific document.

Focus on:
- Important drugs
- Mechanism of action
- Adverse effects
- Key findings
- Clinical Implications

Section:
{chunk}
"""
    return generate_text_response(prompt,temperature=0.2)

def final_summarizer(chunk_summaries):
    combined_text = "\n\n".join(chunk_summaries)

    prompt = f"""
You are a biomedical expert.
generate a final structured summary.

Include:
1. Main Topic
2. Key Findings
3. Drugs Mentioned
4. Mechanism of Action
5. Clinical Implications

Partial Summaries:
{combined_text}
"""
    return generate_text_response(prompt, temperature=0.2)

def generate_summary_from_pdf(pdf_path: str):
    """
    Accepts a file path, reads the PDF, chunks the text,
    summarizes each chunk, and returns a structured summary.
    """

    # 1. Read PDF directly from its path
    text = read_pdf(pdf_path)

    if not text or text.strip() == "":
        return f"Unable to extract text from {pdf_path}"

    # 2. Chunking
    chunks = context_aware_chunk(text)
    if not chunks:
        return f"Chunking failed for {pdf_path}"

    # 3. Summaries for each chunk
    chunk_summaries = []
    for chunk in chunks:
        summary = chunk_summarizer(chunk)
        chunk_summaries.append(summary)

    # 4. Final structured summary
    final_summary = final_summarizer(chunk_summaries)
    return final_summary
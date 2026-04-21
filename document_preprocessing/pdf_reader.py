from pypdf import PdfReader
import os
# from graph_builder.build_knowledge_graph import extract_entity
from document_preprocessing.chunking import context_aware_chunk

def read_pdf(path):
    reader = PdfReader(path)
    text = ""
    for page in reader.pages:
        content = page.extract_text()
        if content:
            text += content
    return text
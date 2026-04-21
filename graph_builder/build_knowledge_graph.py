import os
from document_preprocessing.pdf_reader import read_pdf
from document_preprocessing.chunking import context_aware_chunk
from graph_builder.extract_entities import extract_entities_from_chunk
from graph_builder.merge_entities import merge_extractions
from graph_builder.insert_knowledge_with_relationship import insert_knowledge, insert_chunks_with_embeddings


def temp(chunks):

    results = []

    for i, chunk in enumerate(chunks):
        print(f" Extracting chunk {i+1}/{len(chunks)}")
        extracted = extract_entities_from_chunk(chunk)
        results.append(extracted)

    merged = merge_extractions(results)

    insert_knowledge(merged)
    insert_chunks_with_embeddings(chunks, results)

    print(" Inserted entities and chunks into Neo4j")


def process_pdf(path):

    print(f"\nProcessing: {path}")

    text = read_pdf(path)
    chunks = context_aware_chunk(text)
    temp(chunks)


def fnc(path):

    files = [f for f in os.listdir(path) if f.endswith(".pdf")]

    if not files:
        print("No PDFs found.")
        return

    for file in files:
        process_pdf(os.path.join(path, file))

    print("\nKnowledge Graph Building Complete.")
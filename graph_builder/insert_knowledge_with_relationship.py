import re
from neo4j_client.neo4j_client import get_session
from llm_client.openai_client import generate_embedding


def normalize_relationship(rel: str) -> str:
    rel = rel.upper()
    rel = re.sub(r"[^A-Z0-9_]", "_", rel)
    rel = re.sub(r"_+", "_", rel)
    rel = rel.strip("_")
    return rel


def insert_knowledge(data):

    with get_session() as session:

        for drug in data["drugs"]:
            # session.run("MERGE (d:Drug {name: $name})", name=drug)
            session.run("MERGE (d:Drug {name: $name})", name=drug)

        for disease in data["diseases"]:
            session.run("MERGE (d:Disease {name: $name})", name=disease)

        for molecule in data["molecules"]:
            session.run("MERGE (m:Molecule {name: $name})", name=molecule)

        for target in data["targets"]:
            session.run("MERGE (t:Target {name: $name})", name=target)

        for se in data["side_effects"]:
            session.run("MERGE (s:SideEffect {name: $name})", name=se)

        for rel in data.get("relationships", []):

            source = rel.get("source")
            target = rel.get("target")
            rel_name = rel.get("relationship")

            # Skip if missing any required field
            if not source or not target or not rel_name:
                print("⚠ Skipping invalid relationship:", rel)
                continue

            rel_type = normalize_relationship(rel_name)

            # Skip if normalization produces empty string
            if not rel_type:
                print("⚠ Skipping empty relationship after normalization:", rel)
                continue

            # Safe insertion
            session.run(f"""
                MERGE (a {{name: $source}})
                MERGE (b {{name: $target}})
                MERGE (a)-[:{rel_type}]->(b)
            """, source=source, target=target)


def insert_chunks_with_embeddings(chunks, entities_data):
    """
    Store text chunks in Neo4j with embeddings and link to entities.
    """
    with get_session() as session:
        for i, chunk_text in enumerate(chunks):
            print(f"  Storing chunk {i+1}/{len(chunks)} with embedding...")

            # Generate embedding for the chunk
            embedding = generate_embedding(chunk_text)

            # Create chunk node with text and embedding
            chunk_result = session.run("""
                CREATE (c:Chunk {
                    text: $text,
                    embedding: $embedding,
                    chunk_id: $chunk_id
                })
                RETURN id(c) as chunk_id
            """, text=chunk_text, embedding=embedding, chunk_id=i)

            chunk_node_id = chunk_result.single()["chunk_id"]

            # Link chunk to entities mentioned in this chunk
            # This is a simplified approach - in production you'd want more sophisticated entity linking
            chunk_entities = entities_data.get(i, {})

            # Link to drugs
            for drug in chunk_entities.get("drugs", []):
                session.run("""
                    MATCH (c:Chunk), (d:Drug)
                    WHERE id(c) = $chunk_id AND d.name = $drug_name
                    CREATE (c)-[:FROM_CHUNK]->(d)
                """, chunk_id=chunk_node_id, drug_name=drug)

            # Link to diseases
            for disease in chunk_entities.get("diseases", []):
                session.run("""
                    MATCH (c:Chunk), (d:Disease)
                    WHERE id(c) = $chunk_id AND d.name = $disease_name
                    CREATE (c)-[:FROM_CHUNK]->(d)
                """, chunk_id=chunk_node_id, disease_name=disease)

            # Link to other entity types as needed...

    print(f"✓ Stored {len(chunks)} chunks with embeddings and entity links")
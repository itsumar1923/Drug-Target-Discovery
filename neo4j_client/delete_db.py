from neo4j import GraphDatabase
from configuration import NEO4J_URI, NEO4J_USERNAME, NEO4J_PASSWORD


def wipe_neo4j_graph():
    """
    Deletes ALL nodes and relationships from a single Neo4j database.
    """

    driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USERNAME, NEO4J_PASSWORD))

    try:
        with driver.session() as session:
            session.run("MATCH (n) DETACH DELETE n")
    finally:
        driver.close()
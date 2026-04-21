from neo4j import GraphDatabase
from configuration import (
    NEO4J_URI,
    NEO4J_USERNAME,
    NEO4J_PASSWORD
)

driver = GraphDatabase.driver(
    NEO4J_URI,
    auth=(NEO4J_USERNAME, NEO4J_PASSWORD)
)


def get_session():
    return driver.session()
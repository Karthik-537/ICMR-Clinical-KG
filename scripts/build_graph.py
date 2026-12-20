"""Script to build the Neo4j knowledge graph from extracted data."""

import json
import logging
import os
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from dotenv import load_dotenv
from knowledge_graph.neo4j_client import Neo4jClient
from knowledge_graph.graph_builder import GraphBuilder
from knowledge_graph.graph_validator import GraphValidator
from knowledge_graph.graph_queries import GraphQueries

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)

logger = logging.getLogger(__name__)


def main():
    """Main execution function."""
    # Load environment variables
    load_dotenv()

    validated_graph_path = "data/processed/validated_graph.json"

    # Check if validated graph exists
    if not Path(validated_graph_path).exists():
        logger.error(f"Validated graph not found: {validated_graph_path}")
        logger.error("Please run scripts/extract_knowledge.py first")
        sys.exit(1)

    # Get Neo4j configuration
    neo4j_uri = os.getenv("NEO4J_URI", "bolt://localhost:7687")
    neo4j_user = os.getenv("NEO4J_USER", "neo4j")
    neo4j_password = os.getenv("NEO4J_PASSWORD", "")
    neo4j_database = os.getenv("NEO4J_DATABASE", "neo4j")

    if not neo4j_password:
        logger.error("NEO4J_PASSWORD not set in environment variables")
        logger.error("Please set it in .env file")
        sys.exit(1)

    # Load validated graph data
    logger.info(f"Loading validated graph from: {validated_graph_path}")
    with open(validated_graph_path, "r", encoding="utf-8") as f:
        graph_data = json.load(f)

    entities_data = graph_data.get("entities", [])
    relationships_data = graph_data.get("relationships", [])
    clinical_rules_data = graph_data.get("clinical_rules", [])

    logger.info(f"Loaded {len(entities_data)} entities")
    logger.info(f"Loaded {len(relationships_data)} relationships")
    logger.info(f"Loaded {len(clinical_rules_data)} clinical rules")

    # Convert to Pydantic models
    from extraction.ontology import Entity, Relationship, ClinicalRule

    entities = [Entity(**e) for e in entities_data]
    relationships = [Relationship(**r) for r in relationships_data]
    clinical_rules = [ClinicalRule(**cr) for cr in clinical_rules_data] if clinical_rules_data else []

    # Connect to Neo4j
    logger.info("=" * 60)
    logger.info("CONNECTING TO NEO4J")
    logger.info("=" * 60)

    client = Neo4jClient(neo4j_uri, neo4j_user, neo4j_password, neo4j_database)

    try:
        client.connect()

        # Create constraints and indexes
        logger.info("Creating constraints and indexes")
        client.create_constraints()
        client.create_indexes()

        # Build graph
        logger.info("=" * 60)
        logger.info("BUILDING KNOWLEDGE GRAPH")
        logger.info("=" * 60)

        builder = GraphBuilder(client)
        stats = builder.build_graph(entities, relationships, clinical_rules)

        logger.info("=" * 60)
        logger.info("INGESTION SUMMARY")
        logger.info("=" * 60)
        logger.info(f"Entities created: {stats['entities_created']}")
        logger.info(f"Relationships created: {stats['relationships_created']}")
        logger.info(f"Clinical rules created: {stats['clinical_rules_created']}")
        logger.info("=" * 60)

        # Validate graph
        logger.info("=" * 60)
        logger.info("VALIDATING GRAPH")
        logger.info("=" * 60)

        validator = GraphValidator(client)
        validation_results = validator.validate_graph()
        validator.print_validation_report(validation_results)

        # Run some sample queries
        logger.info("=" * 60)
        logger.info("SAMPLE QUERIES")
        logger.info("=" * 60)

        queries = GraphQueries(client)

        logger.info("AF Symptoms:")
        symptoms = queries.find_af_symptoms()
        for s in symptoms[:5]:  # Show first 5
            logger.info(f"  - {s['symptom']}")

        logger.info("AF Risk Factors:")
        risk_factors = queries.find_af_risk_factors()
        for rf in risk_factors[:5]:  # Show first 5
            logger.info(f"  - {rf['risk_factor']}")

        logger.info("AF Treatments:")
        treatments = queries.find_treatments()
        for t in treatments[:5]:  # Show first 5
            logger.info(f"  - {t['treatment']}")

        logger.info("=" * 60)
        logger.info("GRAPH BUILD COMPLETE")
        logger.info("=" * 60)

    finally:
        client.close()


if __name__ == "__main__":
    main()

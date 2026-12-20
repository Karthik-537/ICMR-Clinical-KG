"""Script to validate the Neo4j knowledge graph."""

import json
import logging
import os
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from dotenv import load_dotenv
from knowledge_graph.neo4j_client import Neo4jClient
from knowledge_graph.graph_validator import GraphValidator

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

    # Get Neo4j configuration
    neo4j_uri = os.getenv("NEO4J_URI", "bolt://localhost:7687")
    neo4j_user = os.getenv("NEO4J_USER", "neo4j")
    neo4j_password = os.getenv("NEO4J_PASSWORD", "")
    neo4j_database = os.getenv("NEO4J_DATABASE", "neo4j")

    if not neo4j_password:
        logger.error("NEO4J_PASSWORD not set in environment variables")
        logger.error("Please set it in .env file")
        sys.exit(1)

    # Connect to Neo4j
    logger.info("Connecting to Neo4j")
    client = Neo4jClient(neo4j_uri, neo4j_user, neo4j_password, neo4j_database)

    try:
        client.connect()

        # Validate graph
        logger.info("Validating graph")
        validator = GraphValidator(client)
        results = validator.validate_graph()
        validator.print_validation_report(results)

        # Save validation report
        output_path = "data/processed/graph_validation_report.json"
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(results, f, indent=2, ensure_ascii=False)

        logger.info(f"Validation report saved to: {output_path}")

    finally:
        client.close()


if __name__ == "__main__":
    main()

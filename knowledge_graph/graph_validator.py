"""Graph validation module for Neo4j knowledge graph."""

import logging
from typing import Any, Dict, List

from .neo4j_client import Neo4jClient

logger = logging.getLogger(__name__)


class GraphValidator:
    """Validates the Neo4j knowledge graph after ingestion."""

    def __init__(self, client: Neo4jClient):
        """Initialize graph validator.

        Args:
            client: Neo4j client instance.
        """
        self.client = client

    def validate_graph(self) -> Dict[str, Any]:
        """Run complete graph validation.

        Returns:
            Dictionary containing validation results.
        """
        logger.info("Starting graph validation")

        results = {
            "total_nodes": 0,
            "nodes_by_label": {},
            "total_relationships": 0,
            "relationships_by_type": {},
            "duplicate_entities": 0,
            "orphan_nodes": 0,
            "nodes_without_provenance": 0,
            "relationships_without_evidence": 0,
        }

        # Get total node count
        node_count = self.client.execute_query("MATCH (n) RETURN count(n) as count")
        results["total_nodes"] = node_count[0]["count"] if node_count else 0

        # Get nodes by label
        node_labels = self.client.execute_query("MATCH (n) RETURN labels(n) as labels, count(n) as count")
        for record in node_labels:
            label_str = str(record["labels"])
            results["nodes_by_label"][label_str] = record["count"]

        # Get total relationship count
        rel_count = self.client.execute_query("MATCH ()-[r]->() RETURN count(r) as count")
        results["total_relationships"] = rel_count[0]["count"] if rel_count else 0

        # Get relationships by type
        rel_types = self.client.execute_query("MATCH ()-[r]->() RETURN type(r) as type, count(r) as count")
        for record in rel_types:
            results["relationships_by_type"][record["type"]] = record["count"]

        # Check for duplicate entities (same canonical_name)
        duplicates = self.client.execute_query("""
            MATCH (n:Entity)
            WITH n.canonical_name as name, collect(n) as nodes
            WHERE size(nodes) > 1
            RETURN name, size(nodes) as count
        """)
        results["duplicate_entities"] = len(duplicates)

        # Check for orphan nodes (no relationships)
        orphans = self.client.execute_query("""
            MATCH (n:Entity)
            WHERE NOT (n)-[]-()
            RETURN count(n) as count
        """)
        results["orphan_nodes"] = orphans[0]["count"] if orphans else 0

        # Check for nodes without provenance
        no_provenance = self.client.execute_query("""
            MATCH (n:Entity)
            WHERE n.source_document IS NULL
            RETURN count(n) as count
        """)
        results["nodes_without_provenance"] = no_provenance[0]["count"] if no_provenance else 0

        # Check for relationships without supporting evidence
        no_evidence = self.client.execute_query("""
            MATCH ()-[r:RELATIONSHIP]->()
            WHERE r.supporting_text IS NULL
            RETURN count(r) as count
        """)
        results["relationships_without_evidence"] = no_evidence[0]["count"] if no_evidence else 0

        logger.info(f"Graph validation complete. Nodes: {results['total_nodes']}, Relationships: {results['total_relationships']}")
        return results

    def verify_idempotent_ingestion(self, expected_counts: Dict[str, int]) -> bool:
        """Verify that repeated ingestion does not create duplicates.

        Args:
            expected_counts: Expected counts after first ingestion.

        Returns:
            True if counts match, False otherwise.
        """
        logger.info("Verifying idempotent ingestion")

        current_stats = self.client.get_graph_statistics()

        is_idempotent = True
        if current_stats["total_nodes"] != expected_counts.get("total_nodes"):
            logger.error(f"Node count mismatch: expected {expected_counts.get('total_nodes')}, got {current_stats['total_nodes']}")
            is_idempotent = False

        if current_stats["total_relationships"] != expected_counts.get("total_relationships"):
            logger.error(f"Relationship count mismatch: expected {expected_counts.get('total_relationships')}, got {current_stats['total_relationships']}")
            is_idempotent = False

        if is_idempotent:
            logger.info("Idempotent ingestion verified")
        else:
            logger.warning("Idempotent ingestion check failed")

        return is_idempotent

    def print_validation_report(self, results: Dict[str, Any]) -> None:
        """Print a formatted validation report.

        Args:
            results: Validation results dictionary.
        """
        logger.info("=" * 60)
        logger.info("GRAPH VALIDATION REPORT")
        logger.info("=" * 60)
        logger.info(f"Total Nodes: {results['total_nodes']}")
        logger.info(f"Total Relationships: {results['total_relationships']}")
        logger.info("")
        logger.info("Nodes by Label:")
        for label, count in results["nodes_by_label"].items():
            logger.info(f"  {label}: {count}")
        logger.info("")
        logger.info("Relationships by Type:")
        for rel_type, count in results["relationships_by_type"].items():
            logger.info(f"  {rel_type}: {count}")
        logger.info("")
        logger.info("Validation Checks:")
        logger.info(f"  Duplicate Entities: {results['duplicate_entities']}")
        logger.info(f"  Orphan Nodes: {results['orphan_nodes']}")
        logger.info(f"  Nodes Without Provenance: {results['nodes_without_provenance']}")
        logger.info(f"  Relationships Without Evidence: {results['relationships_without_evidence']}")
        logger.info("=" * 60)

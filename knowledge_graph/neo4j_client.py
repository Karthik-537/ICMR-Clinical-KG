"""Neo4j client for database connection and operations."""

import logging
from typing import Any, Dict, List, Optional

from neo4j import GraphDatabase
from pydantic import ValidationError

logger = logging.getLogger(__name__)


class Neo4jClient:
    """Neo4j database client."""

    def __init__(self, uri: str, user: str, password: str, database: str = "neo4j"):
        """Initialize Neo4j client.

        Args:
            uri: Neo4j connection URI (e.g., bolt://localhost:7687).
            user: Database username.
            password: Database password.
            database: Database name (default: neo4j).
        """
        self.uri = uri
        self.user = user
        self.password = password
        self.database = database
        self.driver: Optional[GraphDatabase.bookmark_manager()] = None

    def connect(self) -> None:
        """Establish connection to Neo4j database."""
        try:
            self.driver = GraphDatabase.driver(
                self.uri,
                auth=(self.user, self.password),
            )
            # Verify connection
            self.driver.verify_connectivity()
            logger.info(f"Connected to Neo4j at {self.uri}")
        except Exception as e:
            logger.error(f"Failed to connect to Neo4j: {e}")
            raise

    def close(self) -> None:
        """Close the database connection."""
        if self.driver:
            self.driver.close()
            logger.info("Neo4j connection closed")

    def execute_query(
        self,
        query: str,
        parameters: Optional[Dict[str, Any]] = None,
        database: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """Execute a Cypher query.

        Args:
            query: Cypher query string.
            parameters: Query parameters.
            database: Target database (uses default if not specified).

        Returns:
            List of result records.
        """
        if not self.driver:
            raise RuntimeError("Not connected to Neo4j. Call connect() first.")

        db = database or self.database

        try:
            with self.driver.session(database=db) as session:
                result = session.run(query, parameters or {})
                records = [record.data() for record in result]
                logger.debug(f"Query executed successfully. Returned {len(records)} records")
                return records
        except Exception as e:
            logger.error(f"Query execution failed: {e}")
            raise

    def execute_write_query(
        self,
        query: str,
        parameters: Optional[Dict[str, Any]] = None,
        database: Optional[str] = None,
    ) -> Any:
        """Execute a write query (transactional).

        Args:
            query: Cypher query string.
            parameters: Query parameters.
            database: Target database (uses default if not specified).

        Returns:
            Query result summary.
        """
        if not self.driver:
            raise RuntimeError("Not connected to Neo4j. Call connect() first.")

        db = database or self.database

        try:
            with self.driver.session(database=db) as session:
                result = session.execute_write(lambda tx: tx.run(query, parameters or {}))
                summary = result.consume()
                logger.debug(f"Write query executed. Counters: {summary.counters}")
                return summary
        except Exception as e:
            logger.error(f"Write query execution failed: {e}")
            raise

    def create_constraints(self) -> None:
        """Create uniqueness constraints for entity IDs."""
        constraints = [
            "CREATE CONSTRAINT entity_id_unique IF NOT EXISTS FOR (e:Entity) REQUIRE e.entity_id IS UNIQUE",
            "CREATE CONSTRAINT relationship_id_unique IF NOT EXISTS FOR (r:Relationship) REQUIRE r.relationship_id IS UNIQUE",
        ]

        for constraint in constraints:
            try:
                self.execute_write_query(constraint)
                logger.info(f"Created constraint: {constraint}")
            except Exception as e:
                logger.warning(f"Failed to create constraint: {e}")

    def create_indexes(self) -> None:
        """Create indexes for common query patterns."""
        indexes = [
            "CREATE INDEX entity_name_index IF NOT EXISTS FOR (e:Entity) ON (e.canonical_name)",
            "CREATE INDEX entity_type_index IF NOT EXISTS FOR (e:Entity) ON (e.entity_type)",
            "CREATE INDEX relationship_type_index IF NOT EXISTS FOR (r:Relationship) ON (r.relationship_type)",
        ]

        for index in indexes:
            try:
                self.execute_write_query(index)
                logger.info(f"Created index: {index}")
            except Exception as e:
                logger.warning(f"Failed to create index: {e}")

    def get_graph_statistics(self) -> Dict[str, Any]:
        """Get statistics about the graph.

        Returns:
            Dictionary containing graph statistics.
        """
        stats = {}

        # Total node count
        node_count = self.execute_query("MATCH (n) RETURN count(n) as count")
        stats["total_nodes"] = node_count[0]["count"] if node_count else 0

        # Node count by label
        node_labels = self.execute_query("MATCH (n) RETURN labels(n) as labels, count(n) as count")
        stats["nodes_by_label"] = {
            str(record["labels"]): record["count"]
            for record in node_labels
        }

        # Total relationship count
        rel_count = self.execute_query("MATCH ()-[r]->() RETURN count(r) as count")
        stats["total_relationships"] = rel_count[0]["count"] if rel_count else 0

        # Relationship count by type
        rel_types = self.execute_query("MATCH ()-[r]->() RETURN type(r) as type, count(r) as count")
        stats["relationships_by_type"] = {
            record["type"]: record["count"]
            for record in rel_types
        }

        return stats

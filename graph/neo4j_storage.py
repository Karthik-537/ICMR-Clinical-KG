"""Neo4j storage for persisting knowledge graph documents."""

import logging
from typing import List, Optional, Dict, Any

from langchain_neo4j import Neo4jGraph

from config.settings import settings

# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


class Neo4jStorage:
    """Handle storage and retrieval of graph documents in Neo4j."""

    def __init__(
        self,
        uri: Optional[str] = None,
        username: Optional[str] = None,
        password: Optional[str] = None,
        database: Optional[str] = None
    ):
        """
        Initialize Neo4j storage.

        Args:
            uri: Neo4j connection URI. If None, uses settings.
            username: Neo4j username. If None, uses settings.
            password: Neo4j password. If None, uses settings.
            database: Neo4j database name. If None, uses settings.
        """
        self.uri = uri or settings.NEO4J_URI
        self.username = username or settings.NEO4J_USER
        self.password = password or settings.NEO4J_PASSWORD
        self.database = database or settings.NEO4J_DATABASE

        if not all([self.uri, self.username, self.password]):
            raise ValueError("Neo4j URI, username, and password are required")

        self.graph: Optional[Neo4jGraph] = None
        logger.info("Neo4jStorage initialized")

    def initialize_neo4j(self) -> Neo4jGraph:
        """
        Initialize Neo4j graph connection.

        Returns:
            Neo4jGraph instance

        Raises:
            Exception: If connection fails
        """
        try:
            logger.info(f"Connecting to Neo4j at {self.uri}")

            self.graph = Neo4jGraph(
                url=self.uri,
                username=self.username,
                password=self.password,
                database=self.database
            )

            # Test connection
            self.graph.query("RETURN 1 as test")
            logger.info("Successfully connected to Neo4j")

            return self.graph

        except Exception as e:
            logger.error(f"Failed to connect to Neo4j: {e}", exc_info=True)
            raise

    def store_graph_documents(
        self,
        graph_documents: List[Any],
        include_source: bool = True,
        base_entity_label: bool = True
    ) -> Dict[str, Any]:
        """
        Store graph documents in Neo4j.

        This method uses langchain_neo4j's add_graph_documents to persist
        nodes and relationships while preserving source document references.

        Args:
            graph_documents: List of GraphDocument objects
            include_source: Whether to include source document references
            base_entity_label: Whether to add base entity labels

        Returns:
            Dictionary with storage statistics
        """
        if not graph_documents:
            logger.warning("No graph documents to store")
            return {"stored": 0, "errors": []}

        if self.graph is None:
            self.initialize_neo4j()

        stats = {
            "stored": 0,
            "failed": 0,
            "errors": []
        }

        logger.info(f"Storing {len(graph_documents)} graph documents in Neo4j")

        try:
            self.graph.add_graph_documents(
                graph_documents,
                include_source=include_source,
                baseEntityLabel=base_entity_label
            )
            stats["stored"] = len(graph_documents)
            logger.info(f"Successfully stored {len(graph_documents)} graph documents")

        except Exception as e:
            stats["failed"] = len(graph_documents)
            stats["errors"].append(str(e))
            logger.error(f"Failed to store graph documents: {e}", exc_info=True)

        return stats

    def store_graph_documents_batched(
        self,
        graph_documents: List[Any],
        batch_size: Optional[int] = None,
        include_source: bool = True,
        base_entity_label: bool = True
    ) -> Dict[str, Any]:
        """
        Store graph documents in batches for better error handling.

        Args:
            graph_documents: List of GraphDocument objects
            batch_size: Number of documents per batch
            include_source: Whether to include source document references
            base_entity_label: Whether to add base entity labels

        Returns:
            Dictionary with aggregated storage statistics
        """
        if not graph_documents:
            logger.warning("No graph documents to store")
            return {"stored": 0, "failed": 0, "errors": []}

        if self.graph is None:
            self.initialize_neo4j()

        batch_size = batch_size or settings.BATCH_SIZE
        aggregated_stats = {
            "stored": 0,
            "failed": 0,
            "errors": []
        }

        logger.info(f"Storing {len(graph_documents)} graph documents in batches of {batch_size}")

        for i in range(0, len(graph_documents), batch_size):
            batch = graph_documents[i:i + batch_size]
            batch_num = i // batch_size + 1
            total_batches = (len(graph_documents) - 1) // batch_size + 1

            logger.info(f"Processing batch {batch_num}/{total_batches}")

            try:
                self.graph.add_graph_documents(
                    batch,
                    include_source=include_source,
                    baseEntityLabel=base_entity_label
                )
                aggregated_stats["stored"] += len(batch)
                logger.info(f"Batch {batch_num} stored successfully")

            except Exception as e:
                aggregated_stats["failed"] += len(batch)
                aggregated_stats["errors"].append(f"Batch {batch_num}: {str(e)}")
                logger.error(f"Failed to store batch {batch_num}: {e}")
                # Continue with next batch

        logger.info(
            f"Batched storage complete. "
            f"Stored: {aggregated_stats['stored']}, Failed: {aggregated_stats['failed']}"
        )

        self.graph.refresh_schema()
        from pathlib import Path
        schema_path = Path("neo4j_schema.txt")
        schema_path.parent.mkdir(parents=True, exist_ok=True)
        schema_path.write_text(
            self.graph.get_schema,
            encoding="utf-8"
        )

        return aggregated_stats

    def clear_graph(self) -> bool:
        """
        Clear all nodes and relationships from the graph.

        WARNING: This is a destructive operation.

        Returns:
            True if successful, False otherwise
        """
        if self.graph is None:
            self.initialize_neo4j()

        try:
            logger.warning("Clearing all nodes and relationships from graph")
            self.graph.query("MATCH (n) DETACH DELETE n")
            logger.info("Graph cleared successfully")
            return True

        except Exception as e:
            logger.error(f"Failed to clear graph: {e}", exc_info=True)
            return False

    def get_graph_stats(self) -> Dict[str, Any]:
        """
        Get statistics about the stored graph.

        Returns:
            Dictionary with graph statistics
        """
        if self.graph is None:
            self.initialize_neo4j()

        stats = {}

        try:
            # Count nodes
            node_count_result = self.graph.query("MATCH (n) RETURN count(n) as count")
            stats["node_count"] = node_count_result[0]["count"] if node_count_result else 0

            # Count relationships
            rel_count_result = self.graph.query("MATCH ()-[r]->() RETURN count(r) as count")
            stats["relationship_count"] = rel_count_result[0]["count"] if rel_count_result else 0

            # Count node labels
            label_result = self.graph.query("""
                MATCH (n)
                RETURN labels(n) as labels, count(n) as count
            """)
            stats["node_labels"] = [
                {"labels": row["labels"], "count": row["count"]}
                for row in label_result
            ]

            # Count relationship types
            rel_type_result = self.graph.query("""
                MATCH ()-[r]->()
                RETURN type(r) as type, count(r) as count
            """)
            stats["relationship_types"] = [
                {"type": row["type"], "count": row["count"]}
                for row in rel_type_result
            ]

            logger.info(f"Graph stats: {stats}")

        except Exception as e:
            logger.error(f"Failed to get graph stats: {e}", exc_info=True)
            stats["error"] = str(e)

        return stats

    def execute_cypher(self, query: str, params: Optional[Dict] = None) -> List[Dict]:
        """
        Execute a custom Cypher query.

        Args:
            query: Cypher query string
            params: Optional query parameters

        Returns:
            List of result dictionaries
        """
        if self.graph is None:
            self.initialize_neo4j()

        try:
            logger.debug(f"Executing Cypher query: {query[:100]}...")
            result = self.graph.query(query, params)
            logger.info(f"Query returned {len(result)} results")
            return result

        except Exception as e:
            logger.error(f"Failed to execute Cypher query: {e}", exc_info=True)
            raise

    def check_connection(self) -> bool:
        """
        Check if Neo4j connection is alive.

        Returns:
            True if connected, False otherwise
        """
        if self.graph is None:
            return False

        try:
            self.graph.query("RETURN 1 as test")
            return True
        except Exception as e:
            logger.error(f"Connection check failed: {e}")
            return False

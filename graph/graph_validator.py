"""Graph validator for basic validation of extracted graph documents."""

import logging
from typing import List, Dict, Any, Tuple

from config.settings import settings

# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


class GraphValidator:
    """Validate graph documents for basic data integrity."""

    def __init__(self):
        """Initialize graph validator."""
        logger.info("GraphValidator initialized")

    def validate_node(self, node: Any, source_info: Dict[str, Any]) -> Tuple[bool, List[str]]:
        """
        Validate a single node.

        Validation rules:
        - Node ID must not be empty
        - Node type must not be empty

        Args:
            node: Node object to validate
            source_info: Source document information

        Returns:
            Tuple of (is_valid, list_of_errors)
        """
        errors = []

        # Check node ID
        node_id = getattr(node, "id", None)
        if not node_id or (isinstance(node_id, str) and not node_id.strip()):
            errors.append("Node ID is empty or None")

        # Check node type
        node_type = getattr(node, "type", None)
        if not node_type or (isinstance(node_type, str) and not node_type.strip()):
            errors.append("Node type is empty or None")

        is_valid = len(errors) == 0

        if not is_valid:
            logger.warning(
                f"Invalid node detected. Source: {source_info}. Errors: {errors}"
            )

        return is_valid, errors

    def validate_relationship(
        self,
        relationship: Any,
        source_info: Dict[str, Any]
    ) -> Tuple[bool, List[str]]:
        """
        Validate a single relationship.

        Validation rules:
        - Relationship source must exist
        - Relationship target must exist
        - Relationship type must not be empty

        Args:
            relationship: Relationship object to validate
            source_info: Source document information

        Returns:
            Tuple of (is_valid, list_of_errors)
        """
        errors = []

        # Check source node
        source = getattr(relationship, "source", None)
        if source is None:
            errors.append("Relationship source is None")

        # Check target node
        target = getattr(relationship, "target", None)
        if target is None:
            errors.append("Relationship target is None")

        # Check relationship type
        rel_type = getattr(relationship, "type", None)
        if not rel_type or (isinstance(rel_type, str) and not rel_type.strip()):
            errors.append("Relationship type is empty or None")

        is_valid = len(errors) == 0

        if not is_valid:
            logger.warning(
                f"Invalid relationship detected. Source: {source_info}. Errors: {errors}"
            )

        return is_valid, errors

    def validate_graph_document(
        self,
        graph_document: Any,
        source_info: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Validate a single graph document.

        Args:
            graph_document: GraphDocument to validate
            source_info: Source document information

        Returns:
            Validation result dictionary with statistics
        """
        result = {
            "source": source_info,
            "total_nodes": 0,
            "valid_nodes": 0,
            "invalid_nodes": 0,
            "total_relationships": 0,
            "valid_relationships": 0,
            "invalid_relationships": 0,
            "node_errors": [],
            "relationship_errors": []
        }

        # Validate nodes
        if hasattr(graph_document, "nodes"):
            result["total_nodes"] = len(graph_document.nodes)
            for node in graph_document.nodes:
                is_valid, errors = self.validate_node(node, source_info)
                if is_valid:
                    result["valid_nodes"] += 1
                else:
                    result["invalid_nodes"] += 1
                    result["node_errors"].extend(errors)

        # Validate relationships
        if hasattr(graph_document, "relationships"):
            result["total_relationships"] = len(graph_document.relationships)
            for rel in graph_document.relationships:
                is_valid, errors = self.validate_relationship(rel, source_info)
                if is_valid:
                    result["valid_relationships"] += 1
                else:
                    result["invalid_relationships"] += 1
                    result["relationship_errors"].extend(errors)

        logger.info(
            f"Validation for {source_info}: "
            f"Nodes: {result['valid_nodes']}/{result['total_nodes']} valid, "
            f"Relationships: {result['valid_relationships']}/{result['total_relationships']} valid"
        )

        return result

    def validate_graph_documents(
        self,
        graph_documents: List[Any]
    ) -> Dict[str, Any]:
        """
        Validate multiple graph documents.

        Args:
            graph_documents: List of GraphDocument objects

        Returns:
            Aggregated validation results
        """
        aggregated_result = {
            "total_graph_documents": len(graph_documents),
            "total_nodes": 0,
            "valid_nodes": 0,
            "invalid_nodes": 0,
            "total_relationships": 0,
            "valid_relationships": 0,
            "invalid_relationships": 0,
            "document_results": []
        }

        for i, gd in enumerate(graph_documents):
            # Extract source info if available
            source_info = getattr(gd, "source", f"document_{i}")

            result = self.validate_graph_document(gd, source_info)
            aggregated_result["document_results"].append(result)

            # Aggregate counts
            aggregated_result["total_nodes"] += result["total_nodes"]
            aggregated_result["valid_nodes"] += result["valid_nodes"]
            aggregated_result["invalid_nodes"] += result["invalid_nodes"]
            aggregated_result["total_relationships"] += result["total_relationships"]
            aggregated_result["valid_relationships"] += result["valid_relationships"]
            aggregated_result["invalid_relationships"] += result["invalid_relationships"]

        logger.info(
            f"Overall validation: "
            f"Nodes: {aggregated_result['valid_nodes']}/{aggregated_result['total_nodes']} valid, "
            f"Relationships: {aggregated_result['valid_relationships']}/{aggregated_result['total_relationships']} valid"
        )

        return aggregated_result

    def filter_invalid_nodes(
        self,
        graph_document: Any,
        source_info: Dict[str, Any]
    ) -> Any:
        """
        Remove invalid nodes from a graph document.

        Args:
            graph_document: GraphDocument to filter
            source_info: Source document information

        Returns:
            GraphDocument with only valid nodes
        """
        if not hasattr(graph_document, "nodes"):
            return graph_document

        valid_nodes = []
        for node in graph_document.nodes:
            is_valid, _ = self.validate_node(node, source_info)
            if is_valid:
                valid_nodes.append(node)

        removed_count = len(graph_document.nodes) - len(valid_nodes)
        if removed_count > 0:
            logger.info(f"Removed {removed_count} invalid nodes from {source_info}")

        # Update nodes (in-place modification)
        graph_document.nodes = valid_nodes
        return graph_document

    def filter_invalid_relationships(
        self,
        graph_document: Any,
        source_info: Dict[str, Any]
    ) -> Any:
        """
        Remove invalid relationships from a graph document.

        Args:
            graph_document: GraphDocument to filter
            source_info: Source document information

        Returns:
            GraphDocument with only valid relationships
        """
        if not hasattr(graph_document, "relationships"):
            return graph_document

        valid_relationships = []
        for rel in graph_document.relationships:
            is_valid, _ = self.validate_relationship(rel, source_info)
            if is_valid:
                valid_relationships.append(rel)

        removed_count = len(graph_document.relationships) - len(valid_relationships)
        if removed_count > 0:
            logger.info(f"Removed {removed_count} invalid relationships from {source_info}")

        # Update relationships (in-place modification)
        graph_document.relationships = valid_relationships
        return graph_document

    def clean_graph_documents(
        self,
        graph_documents: List[Any]
    ) -> List[Any]:
        """
        Remove invalid nodes and relationships from all graph documents.

        Args:
            graph_documents: List of GraphDocument objects

        Returns:
            List of cleaned GraphDocument objects
        """
        cleaned_documents = []

        for i, gd in enumerate(graph_documents):
            source_info = getattr(gd, "source", f"document_{i}")

            # Filter invalid nodes
            gd = self.filter_invalid_nodes(gd, source_info)

            # Filter invalid relationships
            gd = self.filter_invalid_relationships(gd, source_info)

            cleaned_documents.append(gd)

        logger.info(f"Cleaned {len(graph_documents)} graph documents")
        return cleaned_documents

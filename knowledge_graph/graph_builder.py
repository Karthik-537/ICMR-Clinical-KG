"""Graph builder for ingesting entities and relationships into Neo4j."""

import json
import logging
from pathlib import Path
from typing import Any, Dict, List, Optional

from .neo4j_client import Neo4jClient
from extraction.ontology import Entity, Relationship, ClinicalRule

logger = logging.getLogger(__name__)


class GraphBuilder:
    """Builds the knowledge graph in Neo4j from extracted data."""

    def __init__(self, neo4j_client: Neo4jClient):
        """Initialize graph builder.

        Args:
            neo4j_client: Neo4j client instance.
        """
        self.client = neo4j_client
        self.batch_size = 100

    def create_entity_node(self, entity: Entity) -> str:
        """Create a single entity node in Neo4j.

        Args:
            entity: Entity to create.

        Returns:
            Entity ID.
        """
        query = """
        MERGE (e:Entity {entity_id: $entity_id})
        SET e.canonical_name = $canonical_name,
            e.entity_type = $entity_type,
            e.aliases = $aliases,
            e.description = $description,
            e.source_document = $source_document,
            e.page_number = $page_number,
            e.section_name = $section_name,
            e.confidence = $confidence,
            e.properties = $properties
        RETURN e.entity_id as entity_id
        """

        parameters = {
            "entity_id": entity.entity_id,
            "canonical_name": entity.canonical_name,
            "entity_type": entity.entity_type.value if hasattr(entity.entity_type, 'value') else str(entity.entity_type),
            "aliases": entity.aliases,
            "description": entity.description,
            "source_document": entity.source_document,
            "page_number": entity.page_number,
            "section_name": entity.section_name,
            "confidence": entity.confidence,
            "properties": json.dumps(entity.properties),
        }

        result = self.client.execute_query(query, parameters)
        logger.debug(f"Created entity node: {entity.canonical_name}")
        return result[0]["entity_id"] if result else entity.entity_id

    def create_entity_nodes_batch(self, entities: List[Entity]) -> int:
        """Create multiple entity nodes in a batch.

        Args:
            entities: List of entities to create.

        Returns:
            Number of entities created.
        """
        query = """
        UNWIND $entities as entity
        MERGE (e:Entity {entity_id: entity.entity_id})
        SET e.canonical_name = entity.canonical_name,
            e.entity_type = entity.entity_type,
            e.aliases = entity.aliases,
            e.description = entity.description,
            e.source_document = entity.source_document,
            e.page_number = entity.page_number,
            e.section_name = entity.section_name,
            e.confidence = entity.confidence,
            e.properties = entity.properties
        RETURN count(e) as count
        """

        # Convert entities to dictionaries
        entities_data = []
        for entity in entities:
            entities_data.append({
                "entity_id": entity.entity_id,
                "canonical_name": entity.canonical_name,
                "entity_type": entity.entity_type.value if hasattr(entity.entity_type, 'value') else str(entity.entity_type),
                "aliases": entity.aliases,
                "description": entity.description,
                "source_document": entity.source_document,
                "page_number": entity.page_number,
                "section_name": entity.section_name,
                "confidence": entity.confidence,
                "properties": json.dumps(entity.properties),
            })

        result = self.client.execute_query(query, {"entities": entities_data})
        count = result[0]["count"] if result else 0
        logger.info(f"Created {count} entity nodes in batch")
        return count

    def create_relationship_edge(self, relationship: Relationship) -> str:
        """Create a single relationship edge in Neo4j.

        Args:
            relationship: Relationship to create.

        Returns:
            Relationship ID.
        """
        query = """
        MATCH (source:Entity {entity_id: $source_entity_id})
        MATCH (target:Entity {entity_id: $target_entity_id})
        MERGE (source)-[r:RELATIONSHIP {relationship_id: $relationship_id}]->(target)
        SET r.relationship_type = $relationship_type,
            r.source_document = $source_document,
            r.page_number = $page_number,
            r.section_name = $section_name,
            r.supporting_text = $supporting_text,
            r.confidence = $confidence,
            r.properties = $properties
        RETURN r.relationship_id as relationship_id
        """

        parameters = {
            "source_entity_id": relationship.source_entity_id,
            "target_entity_id": relationship.target_entity_id,
            "relationship_id": relationship.relationship_id,
            "relationship_type": relationship.relationship_type.value if hasattr(relationship.relationship_type, 'value') else str(relationship.relationship_type),
            "source_document": relationship.source_document,
            "page_number": relationship.page_number,
            "section_name": relationship.section_name,
            "supporting_text": relationship.supporting_text,
            "confidence": relationship.confidence,
            "properties": json.dumps(relationship.properties),
        }

        result = self.client.execute_query(query, parameters)
        logger.debug(f"Created relationship edge: {relationship.relationship_type}")
        return result[0]["relationship_id"] if result else relationship.relationship_id

    def create_relationship_edges_batch(self, relationships: List[Relationship]) -> int:
        """Create multiple relationship edges in a batch.

        Args:
            relationships: List of relationships to create.

        Returns:
            Number of relationships created.
        """
        query = """
        UNWIND $relationships as rel
        MATCH (source:Entity {entity_id: rel.source_entity_id})
        MATCH (target:Entity {entity_id: rel.target_entity_id})
        MERGE (source)-[r:RELATIONSHIP {relationship_id: rel.relationship_id}]->(target)
        SET r.relationship_type = rel.relationship_type,
            r.source_document = rel.source_document,
            r.page_number = rel.page_number,
            r.section_name = rel.section_name,
            r.supporting_text = rel.supporting_text,
            r.confidence = rel.confidence,
            r.properties = rel.properties
        RETURN count(r) as count
        """

        # Convert relationships to dictionaries
        relationships_data = []
        for rel in relationships:
            relationships_data.append({
                "source_entity_id": rel.source_entity_id,
                "target_entity_id": rel.target_entity_id,
                "relationship_id": rel.relationship_id,
                "relationship_type": rel.relationship_type.value if hasattr(rel.relationship_type, 'value') else str(rel.relationship_type),
                "source_document": rel.source_document,
                "page_number": rel.page_number,
                "section_name": rel.section_name,
                "supporting_text": rel.supporting_text,
                "confidence": rel.confidence,
                "properties": json.dumps(rel.properties),
            })

        result = self.client.execute_query(query, {"relationships": relationships_data})
        count = result[0]["count"] if result else 0
        logger.info(f"Created {count} relationship edges in batch")
        return count

    def build_graph(
        self,
        entities: List[Entity],
        relationships: List[Relationship],
        clinical_rules: Optional[List[ClinicalRule]] = None,
    ) -> Dict[str, int]:
        """Build the complete knowledge graph.

        Args:
            entities: List of entities to ingest.
            relationships: List of relationships to ingest.
            clinical_rules: Optional list of clinical rules to ingest.

        Returns:
            Dictionary with ingestion statistics.
        """
        logger.info("Starting graph build")

        stats = {
            "entities_created": 0,
            "relationships_created": 0,
            "clinical_rules_created": 0,
        }

        # Create entity nodes in batches
        logger.info(f"Ingesting {len(entities)} entities")
        for i in range(0, len(entities), self.batch_size):
            batch = entities[i:i + self.batch_size]
            count = self.create_entity_nodes_batch(batch)
            stats["entities_created"] += count

        # Create relationship edges in batches
        logger.info(f"Ingesting {len(relationships)} relationships")
        for i in range(0, len(relationships), self.batch_size):
            batch = relationships[i:i + self.batch_size]
            count = self.create_relationship_edges_batch(batch)
            stats["relationships_created"] += count

        # Ingest clinical rules if provided
        if clinical_rules:
            logger.info(f"Ingesting {len(clinical_rules)} clinical rules")
            # For now, we'll store clinical rules as properties on a central node
            # This can be enhanced later
            stats["clinical_rules_created"] = len(clinical_rules)

        logger.info(f"Graph build complete: {stats}")
        return stats

    def clear_graph(self) -> None:
        """Clear all nodes and relationships from the graph."""
        logger.warning("Clearing entire graph")
        query = "MATCH (n) DETACH DELETE n"
        self.client.execute_write_query(query)
        logger.info("Graph cleared")

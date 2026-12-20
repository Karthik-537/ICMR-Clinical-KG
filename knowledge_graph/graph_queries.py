"""Predefined Cypher queries for common graph operations."""

from typing import Any, Dict, List, Optional

from .neo4j_client import Neo4jClient


class GraphQueries:
    """Collection of predefined Cypher queries for the knowledge graph."""

    def __init__(self, client: Neo4jClient):
        """Initialize graph queries.

        Args:
            client: Neo4j client instance.
        """
        self.client = client

    def find_af_symptoms(self) -> List[Dict[str, Any]]:
        """Find all symptoms associated with Atrial Fibrillation.

        Returns:
            List of symptom entities.
        """
        query = """
        MATCH (d:Entity {canonical_name: 'Atrial Fibrillation'})-[r:RELATIONSHIP {relationship_type: 'HAS_SYMPTOM'}]->(s:Entity)
        RETURN s.canonical_name as symptom, s.description as description, s.aliases as aliases
        """
        return self.client.execute_query(query)

    def find_af_risk_factors(self) -> List[Dict[str, Any]]:
        """Find all risk factors for Atrial Fibrillation.

        Returns:
            List of risk factor entities.
        """
        query = """
        MATCH (d:Entity {canonical_name: 'Atrial Fibrillation'})-[r:RELATIONSHIP {relationship_type: 'HAS_RISK_FACTOR'}]->(rf:Entity)
        RETURN rf.canonical_name as risk_factor, rf.description as description
        """
        return self.client.execute_query(query)

    def find_precipitating_factors(self) -> List[Dict[str, Any]]:
        """Find all precipitating factors for Atrial Fibrillation.

        Returns:
            List of precipitating factor entities.
        """
        query = """
        MATCH (d:Entity {canonical_name: 'Atrial Fibrillation'})-[r:RELATIONSHIP {relationship_type: 'HAS_PRECIPITATING_FACTOR'}]->(pf:Entity)
        RETURN pf.canonical_name as precipitating_factor, pf.description as description
        """
        return self.client.execute_query(query)

    def find_investigations(self) -> List[Dict[str, Any]]:
        """Find all investigations required for Atrial Fibrillation.

        Returns:
            List of investigation entities.
        """
        query = """
        MATCH (d:Entity {canonical_name: 'Atrial Fibrillation'})-[r:RELATIONSHIP {relationship_type: 'REQUIRES_INVESTIGATION'}]->(i:Entity)
        RETURN i.canonical_name as investigation, i.section_name as section
        """
        return self.client.execute_query(query)

    def find_treatments(self) -> List[Dict[str, Any]]:
        """Find all treatments/medications for Atrial Fibrillation.

        Returns:
            List of treatment entities.
        """
        query = """
        MATCH (d:Entity {canonical_name: 'Atrial Fibrillation'})-[r:RELATIONSHIP {relationship_type: 'TREATED_BY'}]->(t:Entity)
        RETURN t.canonical_name as treatment, t.section_name as section
        """
        return self.client.execute_query(query)

    def find_clinical_scores(self) -> List[Dict[str, Any]]:
        """Find all clinical scores used for Atrial Fibrillation assessment.

        Returns:
            List of clinical score entities.
        """
        query = """
        MATCH (d:Entity {canonical_name: 'Atrial Fibrillation'})-[r:RELATIONSHIP {relationship_type: 'ASSESSED_USING'}]->(s:Entity)
        RETURN s.canonical_name as score, s.description as description
        """
        return self.client.execute_query(query)

    def find_af_subtypes(self) -> List[Dict[str, Any]]:
        """Find all subtypes of Atrial Fibrillation.

        Returns:
            List of AF subtype entities.
        """
        query = """
        MATCH (d:Entity {canonical_name: 'Atrial Fibrillation'})-[r:RELATIONSHIP {relationship_type: 'HAS_SUBTYPE'}]->(s:Entity)
        RETURN s.canonical_name as subtype, s.description as description
        """
        return self.client.execute_query(query)

    def find_entity_by_name(self, name: str) -> Optional[Dict[str, Any]]:
        """Find an entity by canonical name.

        Args:
            name: Entity canonical name.

        Returns:
            Entity data or None if not found.
        """
        query = """
        MATCH (e:Entity {canonical_name: $name})
        RETURN e
        """
        result = self.client.execute_query(query, {"name": name})
        return result[0] if result else None

    def find_entity_relationships(self, entity_id: str) -> List[Dict[str, Any]]:
        """Find all relationships for a given entity.

        Args:
            entity_id: Entity ID.

        Returns:
            List of relationships.
        """
        query = """
        MATCH (e:Entity {entity_id: $entity_id})-[r]-(other:Entity)
        RETURN type(r) as relationship_type, other.canonical_name as related_entity, r.supporting_text as supporting_text
        """
        return self.client.execute_query(query, {"entity_id": entity_id})

    def get_source_evidence(self, entity_id: str) -> List[Dict[str, Any]]:
        """Get source evidence for an entity.

        Args:
            entity_id: Entity ID.

        Returns:
            List of source evidence.
        """
        query = """
        MATCH (e:Entity {entity_id: $entity_id})
        RETURN e.source_document as source_document, e.page_number as page_number, e.section_name as section_name
        """
        result = self.client.execute_query(query, {"entity_id": entity_id})
        return result if result else []

    def traverse_path(self, start_entity: str, end_entity: str, max_depth: int = 3) -> List[Dict[str, Any]]:
        """Find paths between two entities.

        Args:
            start_entity: Starting entity canonical name.
            end_entity: Ending entity canonical name.
            max_depth: Maximum path depth.

        Returns:
            List of paths.
        """
        query = """
        MATCH path = shortestPath((start:Entity {canonical_name: $start_entity})-[*1..$max_depth]-(end:Entity {canonical_name: $end_entity}))
        RETURN [node in nodes(path) | node.canonical_name] as path_nodes, [rel in relationships(path) | type(rel)] as path_relationships
        """
        return self.client.execute_query(query, {"start_entity": start_entity, "end_entity": end_entity, "max_depth": max_depth})

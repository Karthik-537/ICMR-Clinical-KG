"""Relationship extraction module for clinical information."""

import json
import logging
from pathlib import Path
from typing import Any, Dict, List, Optional
from uuid import uuid4

from .entity_extractor import EntityExtractor
from .ontology import (
    Entity,
    EntityType,
    Relationship,
    RelationshipType,
)

logger = logging.getLogger(__name__)


class RelationshipExtractor:
    """Extracts relationships between medical entities."""

    def __init__(self, extracted_data_path: str, entities: List[Entity]):
        """Initialize relationship extractor.

        Args:
            extracted_data_path: Path to the extracted document JSON.
            entities: List of extracted entities.
        """
        self.extracted_data_path = Path(extracted_data_path)
        if not self.extracted_data_path.exists():
            raise FileNotFoundError(f"Extracted data not found: {extracted_data_path}")

        self.entities = entities
        self.entity_map = {e.canonical_name: e for e in entities}
        self.relationships: List[Relationship] = []
        self.extracted_content: Optional[Dict[str, Any]] = None

    def load_extracted_data(self) -> Dict[str, Any]:
        """Load the extracted document data.

        Returns:
            Dictionary containing extracted content.
        """
        with open(self.extracted_data_path, "r", encoding="utf-8") as f:
            self.extracted_content = json.load(f)

        logger.info(f"Loaded extracted data from: {self.extracted_data_path}")
        return self.extracted_content

    def find_entity_id(self, name: str) -> Optional[str]:
        """Find entity ID by canonical name or alias.

        Args:
            name: Name to search for.

        Returns:
            Entity ID if found, None otherwise.
        """
        # Direct match
        if name in self.entity_map:
            return self.entity_map[name].entity_id

        # Check aliases
        for entity in self.entities:
            if name.lower() in [a.lower() for a in entity.aliases]:
                return entity.entity_id

        # Partial match
        for entity in self.entities:
            if name.lower() in entity.canonical_name.lower():
                return entity.entity_id

        return None

    def extract_symptom_relationships(self) -> List[Relationship]:
        """Extract HAS_SYMPTOM relationships for Atrial Fibrillation.

        Returns:
            List of symptom relationships.
        """
        if not self.extracted_content:
            self.load_extracted_data()

        relationships = []
        af_entity_id = self.find_entity_id("Atrial Fibrillation")

        if not af_entity_id:
            logger.warning("Atrial Fibrillation entity not found")
            return relationships

        # Find all symptom entities
        for entity in self.entities:
            if entity.entity_type == EntityType.SYMPTOM:
                relationship = Relationship(
                    source_entity_id=af_entity_id,
                    target_entity_id=entity.entity_id,
                    relationship_type=RelationshipType.HAS_SYMPTOM,
                    source_document=self.extracted_content.get("document_name", ""),
                    page_number=entity.page_number,
                    section_name=entity.section_name,
                    supporting_text=f"Atrial Fibrillation presents with {entity.canonical_name}",
                )
                relationships.append(relationship)

        logger.info(f"Extracted {len(relationships)} symptom relationships")
        return relationships

    def extract_sign_relationships(self) -> List[Relationship]:
        """Extract HAS_SIGN relationships for Atrial Fibrillation.

        Returns:
            List of sign relationships.
        """
        if not self.extracted_content:
            self.load_extracted_data()

        relationships = []
        af_entity_id = self.find_entity_id("Atrial Fibrillation")

        if not af_entity_id:
            logger.warning("Atrial Fibrillation entity not found")
            return relationships

        for entity in self.entities:
            if entity.entity_type == EntityType.SIGN:
                relationship = Relationship(
                    source_entity_id=af_entity_id,
                    target_entity_id=entity.entity_id,
                    relationship_type=RelationshipType.HAS_SIGN,
                    source_document=self.extracted_content.get("document_name", ""),
                    page_number=entity.page_number,
                    section_name=entity.section_name,
                    supporting_text=f"Atrial Fibrillation may show {entity.canonical_name}",
                )
                relationships.append(relationship)

        logger.info(f"Extracted {len(relationships)} sign relationships")
        return relationships

    def extract_risk_factor_relationships(self) -> List[Relationship]:
        """Extract HAS_RISK_FACTOR relationships for Atrial Fibrillation.

        Returns:
            List of risk factor relationships.
        """
        if not self.extracted_content:
            self.load_extracted_data()

        relationships = []
        af_entity_id = self.find_entity_id("Atrial Fibrillation")

        if not af_entity_id:
            logger.warning("Atrial Fibrillation entity not found")
            return relationships

        for entity in self.entities:
            if entity.entity_type == EntityType.RISK_FACTOR:
                relationship = Relationship(
                    source_entity_id=af_entity_id,
                    target_entity_id=entity.entity_id,
                    relationship_type=RelationshipType.HAS_RISK_FACTOR,
                    source_document=self.extracted_content.get("document_name", ""),
                    page_number=entity.page_number,
                    section_name=entity.section_name,
                    supporting_text=f"{entity.canonical_name} is a risk factor for Atrial Fibrillation",
                )
                relationships.append(relationship)

        logger.info(f"Extracted {len(relationships)} risk factor relationships")
        return relationships

    def extract_precipitating_factor_relationships(self) -> List[Relationship]:
        """Extract HAS_PRECIPITATING_FACTOR relationships for Atrial Fibrillation.

        Returns:
            List of precipitating factor relationships.
        """
        if not self.extracted_content:
            self.load_extracted_data()

        relationships = []
        af_entity_id = self.find_entity_id("Atrial Fibrillation")

        if not af_entity_id:
            logger.warning("Atrial Fibrillation entity not found")
            return relationships

        for entity in self.entities:
            if entity.entity_type == EntityType.PRECIPITATING_FACTOR:
                relationship = Relationship(
                    source_entity_id=af_entity_id,
                    target_entity_id=entity.entity_id,
                    relationship_type=RelationshipType.HAS_PRECIPITATING_FACTOR,
                    source_document=self.extracted_content.get("document_name", ""),
                    page_number=entity.page_number,
                    section_name=entity.section_name,
                    supporting_text=f"{entity.canonical_name} can precipitate Atrial Fibrillation",
                )
                relationships.append(relationship)

        logger.info(f"Extracted {len(relationships)} precipitating factor relationships")
        return relationships

    def extract_subtype_relationships(self) -> List[Relationship]:
        """Extract HAS_SUBTYPE relationships for AF categories.

        Returns:
            List of subtype relationships.
        """
        if not self.extracted_content:
            self.load_extracted_data()

        relationships = []
        af_entity_id = self.find_entity_id("Atrial Fibrillation")

        if not af_entity_id:
            logger.warning("Atrial Fibrillation entity not found")
            return relationships

        for entity in self.entities:
            if entity.entity_type == EntityType.DISEASE and entity.properties.get("subtype_of") == "Atrial Fibrillation":
                relationship = Relationship(
                    source_entity_id=af_entity_id,
                    target_entity_id=entity.entity_id,
                    relationship_type=RelationshipType.HAS_SUBTYPE,
                    source_document=self.extracted_content.get("document_name", ""),
                    page_number=entity.page_number,
                    section_name=entity.section_name,
                    supporting_text=f"{entity.canonical_name} is a subtype of Atrial Fibrillation",
                )
                relationships.append(relationship)

        logger.info(f"Extracted {len(relationships)} subtype relationships")
        return relationships

    def extract_investigation_relationships(self) -> List[Relationship]:
        """Extract REQUIRES_INVESTIGATION relationships for Atrial Fibrillation.

        Returns:
            List of investigation relationships.
        """
        if not self.extracted_content:
            self.load_extracted_data()

        relationships = []
        af_entity_id = self.find_entity_id("Atrial Fibrillation")

        if not af_entity_id:
            logger.warning("Atrial Fibrillation entity not found")
            return relationships

        for entity in self.entities:
            if entity.entity_type == EntityType.INVESTIGATION:
                relationship = Relationship(
                    source_entity_id=af_entity_id,
                    target_entity_id=entity.entity_id,
                    relationship_type=RelationshipType.REQUIRES_INVESTIGATION,
                    source_document=self.extracted_content.get("document_name", ""),
                    page_number=entity.page_number,
                    section_name=entity.section_name,
                    supporting_text=f"Atrial Fibrillation evaluation requires {entity.canonical_name}",
                )
                relationships.append(relationship)

        logger.info(f"Extracted {len(relationships)} investigation relationships")
        return relationships

    def extract_clinical_score_relationships(self) -> List[Relationship]:
        """Extract ASSESSED_USING relationships for clinical scores.

        Returns:
            List of clinical score relationships.
        """
        if not self.extracted_content:
            self.load_extracted_data()

        relationships = []
        af_entity_id = self.find_entity_id("Atrial Fibrillation")

        if not af_entity_id:
            logger.warning("Atrial Fibrillation entity not found")
            return relationships

        for entity in self.entities:
            if entity.entity_type == EntityType.CLINICAL_SCORE:
                relationship = Relationship(
                    source_entity_id=af_entity_id,
                    target_entity_id=entity.entity_id,
                    relationship_type=RelationshipType.ASSESSED_USING,
                    source_document=self.extracted_content.get("document_name", ""),
                    page_number=entity.page_number,
                    section_name=entity.section_name,
                    supporting_text=f"Atrial Fibrillation risk assessment uses {entity.canonical_name}",
                )
                relationships.append(relationship)

        logger.info(f"Extracted {len(relationships)} clinical score relationships")
        return relationships

    def extract_medication_relationships(self) -> List[Relationship]:
        """Extract TREATED_BY relationships for medications.

        Returns:
            List of medication relationships.
        """
        if not self.extracted_content:
            self.load_extracted_data()

        relationships = []
        af_entity_id = self.find_entity_id("Atrial Fibrillation")

        if not af_entity_id:
            logger.warning("Atrial Fibrillation entity not found")
            return relationships

        for entity in self.entities:
            if entity.entity_type == EntityType.MEDICATION:
                relationship = Relationship(
                    source_entity_id=af_entity_id,
                    target_entity_id=entity.entity_id,
                    relationship_type=RelationshipType.TREATED_BY,
                    source_document=self.extracted_content.get("document_name", ""),
                    page_number=entity.page_number,
                    section_name=entity.section_name,
                    supporting_text=f"Atrial Fibrillation may be treated with {entity.canonical_name}",
                )
                relationships.append(relationship)

        logger.info(f"Extracted {len(relationships)} medication relationships")
        return relationships

    def extract_all_relationships(self) -> List[Relationship]:
        """Extract all relationships between entities.

        Returns:
            List of all extracted relationships.
        """
        self.load_extracted_data()

        all_relationships = []

        # Extract symptom relationships
        all_relationships.extend(self.extract_symptom_relationships())

        # Extract sign relationships
        all_relationships.extend(self.extract_sign_relationships())

        # Extract risk factor relationships
        all_relationships.extend(self.extract_risk_factor_relationships())

        # Extract precipitating factor relationships
        all_relationships.extend(self.extract_precipitating_factor_relationships())

        # Extract subtype relationships
        all_relationships.extend(self.extract_subtype_relationships())

        # Extract investigation relationships
        all_relationships.extend(self.extract_investigation_relationships())

        # Extract clinical score relationships
        all_relationships.extend(self.extract_clinical_score_relationships())

        # Extract medication relationships
        all_relationships.extend(self.extract_medication_relationships())

        self.relationships = all_relationships
        logger.info(f"Total relationships extracted: {len(all_relationships)}")
        return all_relationships

    def save_relationships(self, output_path: str) -> None:
        """Save extracted relationships to JSON file.

        Args:
            output_path: Path to save the relationships JSON.
        """
        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)

        relationships_data = [rel.model_dump(mode="json") for rel in self.relationships]

        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(relationships_data, f, indent=2, ensure_ascii=False)

        logger.info(f"Relationships saved to: {output_path}")

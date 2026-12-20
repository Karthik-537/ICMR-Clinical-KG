"""Extraction validation module for entities and relationships."""

import json
import logging
from pathlib import Path
from typing import Any, Dict, List, Optional, Set

from .entity_normalizer import EntityNormalizer
from .ontology import Entity, EntityType, Relationship, RelationshipType

logger = logging.getLogger(__name__)


class ExtractionValidator:
    """Validates extracted entities and relationships."""

    def __init__(
        self,
        entities: List[Entity],
        relationships: List[Relationship],
    ):
        """Initialize extraction validator.

        Args:
            entities: List of entities to validate.
            relationships: List of relationships to validate.
        """
        self.entities = entities
        self.relationships = relationships
        self.entity_map = {e.entity_id: e for e in entities}
        self.validation_errors: List[str] = []
        self.validation_warnings: List[str] = []

    def validate_entity_ids(self) -> bool:
        """Validate that all entity IDs are unique.

        Returns:
            True if valid, False otherwise.
        """
        entity_ids = [e.entity_id for e in self.entities]
        if len(entity_ids) != len(set(entity_ids)):
            duplicates = [id for id in entity_ids if entity_ids.count(id) > 1]
            self.validation_errors.append(f"Duplicate entity IDs found: {set(duplicates)}")
            return False
        return True

    def validate_relationship_endpoints(self) -> bool:
        """Validate that all relationship endpoints reference existing entities.

        Returns:
            True if valid, False otherwise.
        """
        entity_ids = set(self.entity_map.keys())
        invalid_relationships = []

        for rel in self.relationships:
            if rel.source_entity_id not in entity_ids:
                invalid_relationships.append(f"Relationship {rel.relationship_id}: source entity {rel.source_entity_id} not found")
            if rel.target_entity_id not in entity_ids:
                invalid_relationships.append(f"Relationship {rel.relationship_id}: target entity {rel.target_entity_id} not found")

        if invalid_relationships:
            self.validation_errors.extend(invalid_relationships)
            return False
        return True

    def validate_provenance(self) -> bool:
        """Validate that all entities and relationships have provenance information.

        Returns:
            True if valid, False otherwise.
        """
        missing_provenance = []

        for entity in self.entities:
            if not entity.source_document:
                missing_provenance.append(f"Entity {entity.entity_id}: missing source_document")

        for rel in self.relationships:
            if not rel.source_document:
                missing_provenance.append(f"Relationship {rel.relationship_id}: missing source_document")

        if missing_provenance:
            self.validation_warnings.extend(missing_provenance)
            return False
        return True

    def validate_confidence_scores(self) -> bool:
        """Validate that confidence scores are within valid range.

        Returns:
            True if valid, False otherwise.
        """
        invalid_confidence = []

        for entity in self.entities:
            if not (0.0 <= entity.confidence <= 1.0):
                invalid_confidence.append(f"Entity {entity.entity_id}: invalid confidence {entity.confidence}")

        for rel in self.relationships:
            if not (0.0 <= rel.confidence <= 1.0):
                invalid_confidence.append(f"Relationship {rel.relationship_id}: invalid confidence {rel.confidence}")

        if invalid_confidence:
            self.validation_errors.extend(invalid_confidence)
            return False
        return True

    def validate_entity_types(self) -> bool:
        """Validate that all entity types are valid.

        Returns:
            True if valid, False otherwise.
        """
        valid_types = {e.value for e in EntityType}
        invalid_types = []

        for entity in self.entities:
            # Handle both enum and string types
            if hasattr(entity.entity_type, 'value'):
                type_name = entity.entity_type.value
            else:
                type_name = str(entity.entity_type)

            if type_name not in valid_types:
                invalid_types.append(f"Entity {entity.entity_id}: invalid type {type_name}")

        if invalid_types:
            self.validation_errors.extend(invalid_types)
            return False
        return True

    def validate_relationship_types(self) -> bool:
        """Validate that all relationship types are valid.

        Returns:
            True if valid, False otherwise.
        """
        valid_types = {r.value for r in RelationshipType}
        invalid_types = []

        for rel in self.relationships:
            # Handle both enum and string types
            if hasattr(rel.relationship_type, 'value'):
                type_name = rel.relationship_type.value
            else:
                type_name = str(rel.relationship_type)

            if type_name not in valid_types:
                invalid_types.append(f"Relationship {rel.relationship_id}: invalid type {type_name}")

        if invalid_types:
            self.validation_errors.extend(invalid_types)
            return False
        return True

    def validate_supporting_text(self) -> bool:
        """Validate that relationships have supporting text where available.

        Returns:
            True if valid, False otherwise.
        """
        missing_support = []

        for rel in self.relationships:
            if not rel.supporting_text:
                missing_support.append(f"Relationship {rel.relationship_id}: missing supporting_text")

        if missing_support:
            self.validation_warnings.extend(missing_support)
            return False
        return True

    def validate(self) -> Dict[str, Any]:
        """Run all validation checks.

        Returns:
            Dictionary containing validation results.
        """
        logger.info("Starting validation")

        self.validation_errors = []
        self.validation_warnings = []

        # Run all validations
        self.validate_entity_ids()
        self.validate_relationship_endpoints()
        self.validate_provenance()
        self.validate_confidence_scores()
        self.validate_entity_types()
        self.validate_relationship_types()
        self.validate_supporting_text()

        # Prepare results
        results = {
            "is_valid": len(self.validation_errors) == 0,
            "error_count": len(self.validation_errors),
            "warning_count": len(self.validation_warnings),
            "errors": self.validation_errors,
            "warnings": self.validation_warnings,
            "entity_count": len(self.entities),
            "relationship_count": len(self.relationships),
            "entity_types": self._count_entity_types(),
            "relationship_types": self._count_relationship_types(),
        }

        logger.info(f"Validation complete. Errors: {results['error_count']}, Warnings: {results['warning_count']}")
        return results

    def _count_entity_types(self) -> Dict[str, int]:
        """Count entities by type.

        Returns:
            Dictionary mapping entity types to counts.
        """
        counts = {}
        for entity in self.entities:
            # Handle both enum and string types
            if hasattr(entity.entity_type, 'value'):
                type_name = entity.entity_type.value
            else:
                type_name = str(entity.entity_type)
            counts[type_name] = counts.get(type_name, 0) + 1
        return counts

    def _count_relationship_types(self) -> Dict[str, int]:
        """Count relationships by type.

        Returns:
            Dictionary mapping relationship types to counts.
        """
        counts = {}
        for rel in self.relationships:
            # Handle both enum and string types
            if hasattr(rel.relationship_type, 'value'):
                type_name = rel.relationship_type.value
            else:
                type_name = str(rel.relationship_type)
            counts[type_name] = counts.get(type_name, 0) + 1
        return counts

    def save_validation_report(self, output_path: str) -> None:
        """Save validation report to JSON file.

        Args:
            output_path: Path to save the validation report.
        """
        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)

        results = self.validate()

        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(results, f, indent=2, ensure_ascii=False)

        logger.info(f"Validation report saved to: {output_path}")

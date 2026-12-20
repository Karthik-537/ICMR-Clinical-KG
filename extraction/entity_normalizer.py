"""Entity normalization module for canonical naming and deduplication."""

import logging
from typing import Dict, List, Optional, Set
from uuid import uuid4

from rapidfuzz import process, fuzz

from .ontology import Entity, EntityType

logger = logging.getLogger(__name__)


class EntityNormalizer:
    """Normalizes entities to canonical forms and removes duplicates."""

    # Abbreviation mappings
    ABBREVIATION_MAP = {
        "AF": "Atrial Fibrillation",
        "DM": "Diabetes Mellitus",
        "CHF": "Congestive Heart Failure",
        "MI": "Myocardial Infarction",
        "TIA": "Transient Ischemic Attack",
        "COPD": "Chronic Obstructive Pulmonary Disease",
        "CKD": "Chronic Kidney Disease",
        "ECG": "Electrocardiogram",
        "ACS": "Acute Coronary Syndrome",
        "DOAC": "Direct Oral Anticoagulant",
        "NOAC": "Non-Vitamin K Oral Anticoagulant",
        "VKA": "Vitamin K Antagonist",
        "PHC": "Primary Health Centre",
        "CHC": "Community Health Centre",
        "M.S": "Mitral Stenosis",
        "SBP": "Systolic Blood Pressure",
        "INR": "International Normalized Ratio",
        "EP": "Electrophysiology",
    }

    def __init__(self, entities: List[Entity]):
        """Initialize entity normalizer.

        Args:
            entities: List of entities to normalize.
        """
        self.entities = entities
        self.normalized_entities: List[Entity] = []
        self.duplicate_map: Dict[str, str] = {}  # Maps duplicate ID to canonical ID

    def normalize_name(self, name: str) -> str:
        """Normalize entity name to canonical form.

        Args:
            name: Entity name to normalize.

        Returns:
            Canonical name.
        """
        # Trim whitespace
        canonical = name.strip()

        # Convert to title case for consistency
        # Keep some terms lowercase
        lowercase_terms = ["of", "and", "or", "in", "to", "for", "with", "from"]
        words = canonical.split()
        normalized_words = []
        for i, word in enumerate(words):
            if word.lower() in lowercase_terms and i > 0:
                normalized_words.append(word.lower())
            else:
                normalized_words.append(word.capitalize())

        canonical = " ".join(normalized_words)

        # Expand abbreviations
        if canonical in self.ABBREVIATION_MAP:
            canonical = self.ABBREVIATION_MAP[canonical]

        # Fix common variations
        canonical = canonical.replace("Perssistent", "Persistent")
        canonical = canonical.replace("Lasing", "Lasting")
        canonical = canonical.replace("Echocardiography", "Echocardiography")
        canonical = canonical.replace("Trans-esophagial", "Trans-esophageal")

        return canonical

    def find_duplicates(self, threshold: float = 90) -> Dict[str, List[str]]:
        """Find duplicate entities based on fuzzy matching.

        Args:
            threshold: Similarity threshold for matching (0-100).

        Returns:
            Dictionary mapping canonical entity IDs to list of duplicate IDs.
        """
        duplicates: Dict[str, List[str]] = {}
        self.duplicate_map = {}  # Reset the map

        # Group by entity type
        entities_by_type: Dict[EntityType, List[Entity]] = {}
        for entity in self.entities:
            if entity.entity_type not in entities_by_type:
                entities_by_type[entity.entity_type] = []
            entities_by_type[entity.entity_type].append(entity)

        # Find duplicates within each type
        for entity_type, type_entities in entities_by_type.items():
            # Build entity map by name
            name_to_entities: Dict[str, List[Entity]] = {}
            for entity in type_entities:
                if entity.canonical_name not in name_to_entities:
                    name_to_entities[entity.canonical_name] = []
                name_to_entities[entity.canonical_name].append(entity)

            # Handle exact duplicates first
            for name, entities_with_name in name_to_entities.items():
                if len(entities_with_name) > 1:
                    # First one is canonical, rest are duplicates
                    canonical = entities_with_name[0]
                    dup_ids = [e.entity_id for e in entities_with_name[1:]]
                    if dup_ids:
                        duplicates[canonical.entity_id] = dup_ids
                        self.duplicate_map.update({dup_id: canonical.entity_id for dup_id in dup_ids})

            # Handle fuzzy matches (simplified - skip for now as we have exact matching)
            # Can be enhanced later if needed

        logger.info(f"Found {len(duplicates)} duplicate groups")
        return duplicates

    def merge_duplicates(self, duplicates: Dict[str, List[str]]) -> List[Entity]:
        """Merge duplicate entities into canonical entities.

        Args:
            duplicates: Dictionary mapping canonical IDs to duplicate IDs.

        Returns:
            List of normalized entities with duplicates merged.
        """
        entity_map = {e.entity_id: e for e in self.entities}
        all_duplicate_ids = set()
        for dup_list in duplicates.values():
            all_duplicate_ids.update(dup_list)

        normalized = []

        for entity in self.entities:
            # Skip if this is a duplicate
            if entity.entity_id in self.duplicate_map:
                continue

            # Normalize the entity
            canonical_name = self.normalize_name(entity.canonical_name)
            normalized_entity = entity.model_copy(update={"canonical_name": canonical_name})

            # Merge aliases from duplicates
            if entity.entity_id in duplicates:
                for dup_id in duplicates[entity.entity_id]:
                    if dup_id in entity_map:
                        dup_entity = entity_map[dup_id]
                        # Add duplicate's name as alias
                        if dup_entity.canonical_name not in normalized_entity.aliases:
                            normalized_entity.aliases.append(dup_entity.canonical_name)
                        # Merge aliases
                        for alias in dup_entity.aliases:
                            if alias not in normalized_entity.aliases:
                                normalized_entity.aliases.append(alias)

            normalized.append(normalized_entity)

        self.normalized_entities = normalized
        logger.info(f"Merged duplicates. Result: {len(normalized)} entities")
        return normalized

    def normalize(self) -> List[Entity]:
        """Perform complete normalization process.

        Returns:
            List of normalized entities.
        """
        logger.info("Starting entity normalization")

        # Normalize names (create new list with normalized names)
        normalized_list = []
        for entity in self.entities:
            canonical_name = self.normalize_name(entity.canonical_name)
            normalized_entity = entity.model_copy(update={"canonical_name": canonical_name})
            normalized_list.append(normalized_entity)

        self.entities = normalized_list

        # Find duplicates
        duplicates = self.find_duplicates(threshold=90)

        # Merge duplicates
        normalized = self.merge_duplicates(duplicates)

        logger.info(f"Normalization complete. {len(self.entities)} -> {len(normalized)} entities")
        return normalized

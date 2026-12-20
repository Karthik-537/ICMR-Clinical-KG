"""Tests for relationship extraction module."""

import json
import pytest
from pathlib import Path
from unittest.mock import Mock

from extraction.relationship_extractor import RelationshipExtractor
from extraction.entity_extractor import EntityExtractor
from extraction.ontology import Entity, EntityType, Relationship, RelationshipType


@pytest.fixture
def mock_extracted_data(tmp_path):
    """Create mock extracted document data."""
    data = {
        "document_id": "test",
        "document_name": "test.pdf",
        "total_pages": 1,
        "sections": {},
    }

    extracted_file = tmp_path / "extracted_document.json"
    with open(extracted_file, "w", encoding="utf-8") as f:
        json.dump(data, f)

    return str(extracted_file)


@pytest.fixture
def mock_entities():
    """Create mock entities."""
    return [
        Entity(
            canonical_name="Atrial Fibrillation",
            entity_type=EntityType.DISEASE,
            source_document="test.pdf",
        ),
        Entity(
            canonical_name="Palpitations",
            entity_type=EntityType.SYMPTOM,
            source_document="test.pdf",
        ),
        Entity(
            canonical_name="Hypertension",
            entity_type=EntityType.RISK_FACTOR,
            source_document="test.pdf",
        ),
    ]


class TestRelationshipExtractor:
    """Test cases for RelationshipExtractor."""

    def test_init(self, mock_extracted_data, mock_entities):
        """Test RelationshipExtractor initialization."""
        extractor = RelationshipExtractor(mock_extracted_data, mock_entities)
        assert extractor.extracted_data_path == Path(mock_extracted_data)
        assert len(extractor.entities) == len(mock_entities)

    def test_init_file_not_found(self, mock_entities):
        """Test RelationshipExtractor with non-existent file."""
        with pytest.raises(FileNotFoundError):
            RelationshipExtractor("nonexistent.json", mock_entities)

    def test_load_extracted_data(self, mock_extracted_data, mock_entities):
        """Test loading extracted data."""
        extractor = RelationshipExtractor(mock_extracted_data, mock_entities)
        data = extractor.load_extracted_data()

        assert data is not None
        assert data["document_id"] == "test"

    def test_find_entity_id(self, mock_extracted_data, mock_entities):
        """Test finding entity ID by name."""
        extractor = RelationshipExtractor(mock_extracted_data, mock_entities)

        entity_id = extractor.find_entity_id("Atrial Fibrillation")
        assert entity_id is not None

        entity_id = extractor.find_entity_id("Nonexistent")
        assert entity_id is None

    def test_extract_symptom_relationships(self, mock_extracted_data, mock_entities):
        """Test symptom relationship extraction."""
        extractor = RelationshipExtractor(mock_extracted_data, mock_entities)
        extractor.load_extracted_data()

        relationships = extractor.extract_symptom_relationships()

        assert len(relationships) > 0
        assert all(r.relationship_type == RelationshipType.HAS_SYMPTOM for r in relationships)

    def test_extract_risk_factor_relationships(self, mock_extracted_data, mock_entities):
        """Test risk factor relationship extraction."""
        extractor = RelationshipExtractor(mock_extracted_data, mock_entities)
        extractor.load_extracted_data()

        relationships = extractor.extract_risk_factor_relationships()

        assert len(relationships) > 0
        assert all(r.relationship_type == RelationshipType.HAS_RISK_FACTOR for r in relationships)

    def test_extract_all_relationships(self, mock_extracted_data, mock_entities):
        """Test complete relationship extraction."""
        extractor = RelationshipExtractor(mock_extracted_data, mock_entities)
        relationships = extractor.extract_all_relationships()

        assert len(relationships) > 0


class TestRelationship:
    """Test cases for Relationship Pydantic model."""

    def test_relationship_creation(self):
        """Test creating a Relationship."""
        relationship = Relationship(
            source_entity_id="source_1",
            target_entity_id="target_1",
            relationship_type=RelationshipType.HAS_SYMPTOM,
            source_document="test.pdf",
        )

        assert relationship.source_entity_id == "source_1"
        assert relationship.target_entity_id == "target_1"
        assert relationship.relationship_type == RelationshipType.HAS_SYMPTOM
        assert relationship.confidence == 1.0
        assert relationship.relationship_id is not None

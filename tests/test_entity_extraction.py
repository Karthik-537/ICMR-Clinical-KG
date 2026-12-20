"""Tests for entity extraction module."""

import json
import pytest
from pathlib import Path
from unittest.mock import Mock, patch

from extraction.entity_extractor import EntityExtractor
from extraction.ontology import Entity, EntityType


@pytest.fixture
def mock_extracted_data(tmp_path):
    """Create mock extracted document data."""
    data = {
        "document_id": "test",
        "document_name": "test.pdf",
        "total_pages": 1,
        "sections": {
            "Symptoms": [
                {"page_number": 1, "text": "Palpitations"},
                {"page_number": 1, "text": "Fatigue"},
            ],
            "Signs": [
                {"page_number": 1, "text": "Irregular pulse"},
            ],
            "Risk factors": [
                {"page_number": 1, "text": "Hypertension"},
            ],
        },
    }

    extracted_file = tmp_path / "extracted_document.json"
    with open(extracted_file, "w", encoding="utf-8") as f:
        json.dump(data, f)

    return str(extracted_file)


class TestEntityExtractor:
    """Test cases for EntityExtractor."""

    def test_init(self, mock_extracted_data):
        """Test EntityExtractor initialization."""
        extractor = EntityExtractor(mock_extracted_data)
        assert extractor.extracted_data_path == Path(mock_extracted_data)
        assert extractor.entities == []

    def test_init_file_not_found(self):
        """Test EntityExtractor with non-existent file."""
        with pytest.raises(FileNotFoundError):
            EntityExtractor("nonexistent.json")

    def test_load_extracted_data(self, mock_extracted_data):
        """Test loading extracted data."""
        extractor = EntityExtractor(mock_extracted_data)
        data = extractor.load_extracted_data()

        assert data is not None
        assert data["document_id"] == "test"

    def test_extract_disease_entity(self, mock_extracted_data):
        """Test disease entity extraction."""
        extractor = EntityExtractor(mock_extracted_data)
        extractor.load_extracted_data()

        entity = extractor.extract_disease_entity()

        assert entity.canonical_name == "Atrial Fibrillation"
        assert entity.entity_type == EntityType.DISEASE

    def test_extract_symptoms(self, mock_extracted_data):
        """Test symptom extraction."""
        extractor = EntityExtractor(mock_extracted_data)
        extractor.load_extracted_data()

        symptoms = extractor.extract_symptoms()

        assert len(symptoms) > 0
        assert all(s.entity_type == EntityType.SYMPTOM for s in symptoms)

    def test_extract_signs(self, mock_extracted_data):
        """Test sign extraction."""
        extractor = EntityExtractor(mock_extracted_data)
        extractor.load_extracted_data()

        signs = extractor.extract_signs()

        assert len(signs) > 0
        assert all(s.entity_type == EntityType.SIGN for s in signs)

    def test_extract_risk_factors(self, mock_extracted_data):
        """Test risk factor extraction."""
        extractor = EntityExtractor(mock_extracted_data)
        extractor.load_extracted_data()

        risk_factors = extractor.extract_risk_factors()

        assert len(risk_factors) > 0
        assert all(rf.entity_type == EntityType.RISK_FACTOR for rf in risk_factors)

    def test_extract_all_entities(self, mock_extracted_data):
        """Test complete entity extraction."""
        extractor = EntityExtractor(mock_extracted_data)
        entities = extractor.extract_all_entities()

        assert len(entities) > 0
        assert any(e.entity_type == EntityType.DISEASE for e in entities)
        assert any(e.entity_type == EntityType.SYMPTOM for e in entities)


class TestEntity:
    """Test cases for Entity Pydantic model."""

    def test_entity_creation(self):
        """Test creating an Entity."""
        entity = Entity(
            canonical_name="Test Entity",
            entity_type=EntityType.SYMPTOM,
            source_document="test.pdf",
        )

        assert entity.canonical_name == "Test Entity"
        assert entity.entity_type == EntityType.SYMPTOM
        assert entity.confidence == 1.0
        assert entity.entity_id is not None

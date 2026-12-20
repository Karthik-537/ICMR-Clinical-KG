"""Tests for graph module."""

import pytest
from unittest.mock import Mock, patch, MagicMock

from knowledge_graph.neo4j_client import Neo4jClient
from knowledge_graph.graph_builder import GraphBuilder
from knowledge_graph.graph_validator import GraphValidator
from knowledge_graph.graph_queries import GraphQueries
from extraction.ontology import Entity, EntityType, Relationship, RelationshipType


@pytest.fixture
def mock_driver():
    """Create a mock Neo4j driver."""
    driver = Mock()
    driver.verify_connectivity = Mock()
    return driver


@pytest.fixture
def mock_client(mock_driver):
    """Create a mock Neo4j client."""
    client = Neo4jClient("bolt://localhost:7687", "neo4j", "password")
    client.driver = mock_driver
    return client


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
    ]


@pytest.fixture
def mock_relationships():
    """Create mock relationships."""
    return [
        Relationship(
            source_entity_id="entity_1",
            target_entity_id="entity_2",
            relationship_type=RelationshipType.HAS_SYMPTOM,
            source_document="test.pdf",
        )
    ]


class TestNeo4jClient:
    """Test cases for Neo4jClient."""

    @patch('knowledge_graph.neo4j_client.GraphDatabase')
    def test_connect(self, mock_graphdb, mock_driver):
        """Test connecting to Neo4j."""
        mock_graphdb.driver = Mock(return_value=mock_driver)

        client = Neo4jClient("bolt://localhost:7687", "neo4j", "password")
        client.connect()

        assert client.driver is not None

    def test_close(self, mock_client):
        """Test closing connection."""
        mock_client.close()
        assert True  # If no exception, test passes

    def test_execute_query(self, mock_client):
        """Test executing a query."""
        mock_record = Mock()
        mock_record.data = Mock(return_value={"count": 1})

        mock_result = Mock()
        mock_result.__iter__ = Mock(return_value=iter([mock_record]))

        mock_session = Mock()
        mock_session.run = Mock(return_value=mock_result)
        mock_session.__enter__ = Mock(return_value=mock_session)
        mock_session.__exit__ = Mock(return_value=False)

        mock_client.driver.session = Mock(return_value=mock_session)

        result = mock_client.execute_query("MATCH (n) RETURN count(n)")

        assert len(result) == 1

    def test_create_constraints(self, mock_client):
        """Test creating constraints."""
        mock_client.execute_write_query = Mock()

        mock_client.create_constraints()

        assert mock_client.execute_write_query.called

    def test_create_indexes(self, mock_client):
        """Test creating indexes."""
        mock_client.execute_write_query = Mock()

        mock_client.create_indexes()

        assert mock_client.execute_write_query.called


class TestGraphBuilder:
    """Test cases for GraphBuilder."""

    def test_init(self, mock_client):
        """Test GraphBuilder initialization."""
        builder = GraphBuilder(mock_client)
        assert builder.client == mock_client

    def test_create_entity_node(self, mock_client, mock_entities):
        """Test creating a single entity node."""
        mock_client.execute_query = Mock(return_value=[{"entity_id": "test_id"}])

        builder = GraphBuilder(mock_client)
        entity_id = builder.create_entity_node(mock_entities[0])

        assert entity_id == "test_id"

    def test_create_entity_nodes_batch(self, mock_client, mock_entities):
        """Test creating entity nodes in batch."""
        mock_client.execute_query = Mock(return_value=[{"count": 2}])

        builder = GraphBuilder(mock_client)
        count = builder.create_entity_nodes_batch(mock_entities)

        assert count == 2

    def test_create_relationship_edge(self, mock_client, mock_relationships):
        """Test creating a single relationship edge."""
        mock_client.execute_query = Mock(return_value=[{"relationship_id": "test_id"}])

        builder = GraphBuilder(mock_client)
        rel_id = builder.create_relationship_edge(mock_relationships[0])

        assert rel_id == "test_id"

    def test_create_relationship_edges_batch(self, mock_client, mock_relationships):
        """Test creating relationship edges in batch."""
        mock_client.execute_query = Mock(return_value=[{"count": 1}])

        builder = GraphBuilder(mock_client)
        count = builder.create_relationship_edges_batch(mock_relationships)

        assert count == 1

    def test_build_graph(self, mock_client, mock_entities, mock_relationships):
        """Test building the complete graph."""
        mock_client.execute_query = Mock(return_value=[{"count": 2}])

        builder = GraphBuilder(mock_client)
        stats = builder.build_graph(mock_entities, mock_relationships)

        assert stats["entities_created"] > 0
        assert stats["relationships_created"] > 0


class TestGraphValidator:
    """Test cases for GraphValidator."""

    def test_init(self, mock_client):
        """Test GraphValidator initialization."""
        validator = GraphValidator(mock_client)
        assert validator.client == mock_client

    def test_validate_graph(self, mock_client):
        """Test graph validation."""
        mock_client.execute_query = Mock(side_effect=[
            [{"count": 10}],  # total nodes
            [{"labels": ["Entity"], "count": 10}],  # nodes by label
            [{"count": 5}],  # total relationships
            [{"type": "HAS_SYMPTOM", "count": 5}],  # relationships by type
            [],  # duplicates
            [{"count": 0}],  # orphans
            [{"count": 0}],  # no provenance
            [{"count": 0}],  # no evidence
        ])

        validator = GraphValidator(mock_client)
        results = validator.validate_graph()

        assert results["total_nodes"] == 10
        assert results["total_relationships"] == 5


class TestGraphQueries:
    """Test cases for GraphQueries."""

    def test_init(self, mock_client):
        """Test GraphQueries initialization."""
        queries = GraphQueries(mock_client)
        assert queries.client == mock_client

    def test_find_af_symptoms(self, mock_client):
        """Test finding AF symptoms."""
        mock_client.execute_query = Mock(return_value=[
            {"symptom": "Palpitations", "description": "test"},
        ])

        queries = GraphQueries(mock_client)
        symptoms = queries.find_af_symptoms()

        assert len(symptoms) > 0

    def test_find_entity_by_name(self, mock_client):
        """Test finding entity by name."""
        mock_client.execute_query = Mock(return_value=[
            {"canonical_name": "Atrial Fibrillation"},
        ])

        queries = GraphQueries(mock_client)
        entity = queries.find_entity_by_name("Atrial Fibrillation")

        assert entity is not None

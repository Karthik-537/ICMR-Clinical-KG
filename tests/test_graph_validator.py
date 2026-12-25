"""Tests for graph validator."""

import pytest
from graph.graph_validator import GraphValidator


class TestGraphValidator:
    """Test GraphValidator class."""

    def test_initialization(self):
        """Test that validator initializes correctly."""
        validator = GraphValidator()
        assert validator is not None

    def test_validate_node_with_valid_node(self):
        """Test validating a valid node."""
        validator = GraphValidator()

        class MockNode:
            def __init__(self):
                self.id = "test_id"
                self.type = "Disease"

        node = MockNode()
        source_info = {"source": "test_document"}

        is_valid, errors = validator.validate_node(node, source_info)
        assert is_valid is True
        assert len(errors) == 0

    def test_validate_node_with_empty_id(self):
        """Test validating a node with empty ID."""
        validator = GraphValidator()

        class MockNode:
            def __init__(self):
                self.id = ""
                self.type = "Disease"

        node = MockNode()
        source_info = {"source": "test_document"}

        is_valid, errors = validator.validate_node(node, source_info)
        assert is_valid is False
        assert len(errors) > 0
        assert "Node ID is empty" in errors[0]

    def test_validate_node_with_empty_type(self):
        """Test validating a node with empty type."""
        validator = GraphValidator()

        class MockNode:
            def __init__(self):
                self.id = "test_id"
                self.type = ""

        node = MockNode()
        source_info = {"source": "test_document"}

        is_valid, errors = validator.validate_node(node, source_info)
        assert is_valid is False
        assert len(errors) > 0
        assert "Node type is empty" in errors[0]

    def test_validate_relationship_with_valid_relationship(self):
        """Test validating a valid relationship."""
        validator = GraphValidator()

        class MockNode:
            def __init__(self):
                self.id = "test_id"

        class MockRelationship:
            def __init__(self):
                self.source = MockNode()
                self.target = MockNode()
                self.type = "TREATS"

        rel = MockRelationship()
        source_info = {"source": "test_document"}

        is_valid, errors = validator.validate_relationship(rel, source_info)
        assert is_valid is True
        assert len(errors) == 0

    def test_validate_relationship_with_none_source(self):
        """Test validating a relationship with None source."""
        validator = GraphValidator()

        class MockRelationship:
            def __init__(self):
                self.source = None
                self.target = "target"
                self.type = "TREATS"

        rel = MockRelationship()
        source_info = {"source": "test_document"}

        is_valid, errors = validator.validate_relationship(rel, source_info)
        assert is_valid is False
        assert len(errors) > 0
        assert "source is None" in errors[0]

    def test_validate_relationship_with_none_target(self):
        """Test validating a relationship with None target."""
        validator = GraphValidator()

        class MockNode:
            def __init__(self):
                self.id = "test_id"

        class MockRelationship:
            def __init__(self):
                self.source = MockNode()
                self.target = None
                self.type = "TREATS"

        rel = MockRelationship()
        source_info = {"source": "test_document"}

        is_valid, errors = validator.validate_relationship(rel, source_info)
        assert is_valid is False
        assert len(errors) > 0
        assert "target is None" in errors[0]

    def test_validate_relationship_with_empty_type(self):
        """Test validating a relationship with empty type."""
        validator = GraphValidator()

        class MockNode:
            def __init__(self):
                self.id = "test_id"

        class MockRelationship:
            def __init__(self):
                self.source = MockNode()
                self.target = MockNode()
                self.type = ""

        rel = MockRelationship()
        source_info = {"source": "test_document"}

        is_valid, errors = validator.validate_relationship(rel, source_info)
        assert is_valid is False
        assert len(errors) > 0
        assert "type is empty" in errors[0]

    def test_validate_graph_document(self):
        """Test validating a graph document."""
        validator = GraphValidator()

        class MockNode:
            def __init__(self):
                self.id = "test_id"
                self.type = "Disease"

        class MockRelationship:
            def __init__(self):
                self.source = MockNode()
                self.target = MockNode()
                self.type = "TREATS"

        class MockGraphDocument:
            def __init__(self):
                self.nodes = [MockNode()]
                self.relationships = [MockRelationship()]

        gd = MockGraphDocument()
        source_info = {"source": "test_document"}

        result = validator.validate_graph_document(gd, source_info)
        assert result["total_nodes"] == 1
        assert result["valid_nodes"] == 1
        assert result["invalid_nodes"] == 0
        assert result["total_relationships"] == 1
        assert result["valid_relationships"] == 1
        assert result["invalid_relationships"] == 0

    def test_validate_graph_documents_empty(self):
        """Test validating empty list of graph documents."""
        validator = GraphValidator()
        result = validator.validate_graph_documents([])
        assert result["total_graph_documents"] == 0
        assert result["total_nodes"] == 0
        assert result["total_relationships"] == 0

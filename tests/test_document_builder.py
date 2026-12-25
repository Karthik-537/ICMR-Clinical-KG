"""Tests for document builder."""

import pytest
from pathlib import Path
from langchain_core.documents import Document
from extraction.document_builder import DocumentBuilder


class TestDocumentBuilder:
    """Test DocumentBuilder class."""

    def test_initialization(self):
        """Test that document builder initializes correctly."""
        builder = DocumentBuilder()
        assert builder is not None

    def test_build_documents_from_empty_parse_result(self):
        """Test building documents from empty parse result."""
        builder = DocumentBuilder()

        # Create a mock parse result with no pages
        class MockResult:
            class MockMarkdown:
                pages = []

            markdown = MockMarkdown()

        result = MockResult()
        pdf_path = Path("test.pdf")

        documents = builder.build_documents_from_parse_result(result, pdf_path)
        assert documents == []

    def test_build_documents_creates_correct_metadata(self):
        """Test that documents have correct metadata."""
        builder = DocumentBuilder()

        # Create a mock parse result with one page
        class MockPage:
            def __init__(self):
                self.page_number = 1
                self.success = True
                self.markdown = "Test content"

        class MockMarkdown:
            pages = [MockPage()]

        class MockResult:
            markdown = MockMarkdown()

        result = MockResult()
        pdf_path = Path("test.pdf")

        documents = builder.build_documents_from_parse_result(result, pdf_path)
        assert len(documents) == 1
        assert documents[0].metadata["source"] == "test.pdf"
        assert documents[0].metadata["page_number"] == 1
        assert documents[0].page_content == "Test content"

    def test_build_documents_skips_unsuccessful_pages(self):
        """Test that unsuccessful pages are skipped."""
        builder = DocumentBuilder()

        class MockPageSuccess:
            def __init__(self):
                self.page_number = 1
                self.success = True
                self.markdown = "Success content"

        class MockPageFail:
            def __init__(self):
                self.page_number = 2
                self.success = False
                self.markdown = "Fail content"

        class MockMarkdown:
            pages = [MockPageSuccess(), MockPageFail()]

        class MockResult:
            markdown = MockMarkdown()

        result = MockResult()
        pdf_path = Path("test.pdf")

        documents = builder.build_documents_from_parse_result(result, pdf_path)
        assert len(documents) == 1
        assert documents[0].metadata["page_number"] == 1

    def test_split_document_by_page_markers(self):
        """Test splitting document by page markers."""
        builder = DocumentBuilder()

        content = "Page 1 content\n--- Page\nPage 2 content\n--- Page\nPage 3 content"
        document = Document(page_content=content, metadata={"source": "test.pdf"})

        split_docs = builder.split_document_by_page_markers(document, "--- Page")
        assert len(split_docs) == 3
        assert split_docs[0].metadata["page_number"] == 1
        assert split_docs[1].metadata["page_number"] == 2
        assert split_docs[2].metadata["page_number"] == 3

    def test_split_document_no_markers(self):
        """Test that document without markers is returned as-is."""
        builder = DocumentBuilder()

        content = "Content without markers"
        document = Document(page_content=content, metadata={"source": "test.pdf"})

        split_docs = builder.split_document_by_page_markers(document, "--- Page")
        assert len(split_docs) == 1
        assert split_docs[0] == document

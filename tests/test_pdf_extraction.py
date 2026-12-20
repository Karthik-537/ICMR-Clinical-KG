"""Tests for PDF extraction module."""

import json
import pytest
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock

import pdfplumber
from ingestion.pdf_extractor import PDFExtractor, ExtractedContent


@pytest.fixture
def mock_pdf_path(tmp_path):
    """Create a mock PDF file path."""
    pdf_file = tmp_path / "test.pdf"
    pdf_file.write_bytes(b"mock pdf content")
    return str(pdf_file)


@pytest.fixture
def mock_document():
    """Create a mock PyMuPDF document."""
    doc = Mock()
    doc.metadata = {
        "title": "Test Document",
        "author": "Test Author",
    }
    doc.is_encrypted = False
    doc.__len__ = Mock(return_value=1)

    # Mock page
    page = Mock()
    page.get_text = Mock(return_value="Test page content")
    doc.__getitem__ = Mock(return_value=page)

    # Mock images
    doc.get_images = Mock(return_value=[])

    return doc


class TestPDFExtractor:
    """Test cases for PDFExtractor."""

    def test_init(self, mock_pdf_path):
        """Test PDFExtractor initialization."""
        extractor = PDFExtractor(mock_pdf_path)
        assert extractor.pdf_path == Path(mock_pdf_path)
        assert extractor.document is None

    def test_init_file_not_found(self):
        """Test PDFExtractor with non-existent file."""
        with pytest.raises(FileNotFoundError):
            PDFExtractor("nonexistent.pdf")

    @patch('ingestion.pdf_extractor.fitz')
    @patch('ingestion.pdf_extractor.pdfplumber.open')
    def test_load(self, mock_plumber_open, mock_fitz, mock_pdf_path, mock_document):
        """Test loading a PDF document."""
        mock_fitz.open = Mock(return_value=mock_document)
        mock_fitz.Document = Mock(return_value=mock_document)
        mock_plumber_open.return_value = Mock()

        extractor = PDFExtractor(mock_pdf_path)
        extractor.load()

        assert extractor.document is not None

    def test_extract_metadata(self, mock_pdf_path, mock_document):
        """Test metadata extraction."""
        extractor = PDFExtractor(mock_pdf_path)
        extractor.document = mock_document

        metadata = extractor.extract_metadata()

        assert "page_count" in metadata
        assert "metadata" in metadata
        assert metadata["is_encrypted"] is False

    def test_extract_page_text(self, mock_pdf_path, mock_document):
        """Test page text extraction."""
        extractor = PDFExtractor(mock_pdf_path)
        extractor.document = mock_document

        page_data = extractor.extract_page_text(0)

        assert "page_number" in page_data
        assert "text" in page_data
        assert page_data["text"] == "Test page content"

    def test_identify_sections(self, mock_pdf_path):
        """Test section identification."""
        extractor = PDFExtractor(mock_pdf_path)

        pages = [
            {
                "page_number": 1,
                "text": "Symptoms\nPalpitations\nFatigue\nSigns\nIrregular pulse",
            }
        ]

        sections = extractor.identify_sections(pages)

        assert "Symptoms" in sections
        assert "Signs" in sections


class TestExtractedContent:
    """Test cases for ExtractedContent Pydantic model."""

    def test_extracted_content_creation(self):
        """Test creating ExtractedContent."""
        content = ExtractedContent(
            document_id="test",
            document_name="test.pdf",
            total_pages=1,
        )

        assert content.document_id == "test"
        assert content.document_name == "test.pdf"
        assert content.total_pages == 1

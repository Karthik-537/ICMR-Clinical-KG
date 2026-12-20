"""PDF extraction module using PyMuPDF and pdfplumber."""

import json
import logging
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

import pymupdf  # PyMuPDF
fitz = pymupdf  # Alias for compatibility
import pdfplumber
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


@dataclass
class Section:
    """Represents a document section."""

    name: str
    start_page: int
    end_page: Optional[int] = None
    content: List[str] = field(default_factory=list)


@dataclass
class ExtractedImage:
    """Represents an extracted image from PDF."""

    page_number: int
    image_index: int
    bbox: tuple
    width: int
    height: int
    requires_ocr: bool = False


class ExtractedContent(BaseModel):
    """Pydantic model for extracted document content."""

    document_id: str
    document_name: str
    document_date: Optional[str] = None
    condition: Optional[str] = None
    icd_code: Optional[str] = None
    total_pages: int = 0
    pages: List[Dict[str, Any]] = Field(default_factory=list)
    sections: Dict[str, List[Dict[str, Any]]] = Field(default_factory=dict)
    tables: List[Dict[str, Any]] = Field(default_factory=list)
    images: List[Dict[str, Any]] = Field(default_factory=list)
    extraction_metadata: Dict[str, Any] = Field(default_factory=dict)


class PDFExtractor:
    """Extracts text, tables, and images from PDF documents."""

    # Known sections for Atrial Fibrillation document
    KNOWN_SECTIONS = [
        "Symptoms",
        "Signs",
        "Risk factors",
        "Precipitating factors",
        "Categorization of AF",
        "Management principles",
        "Immediate intervention indicators",
        "CHA2DS2-VASc stroke-risk score",
        "HAS-BLED bleeding-risk score",
        "Choice of anticoagulation",
        "Heart-rate control",
        "Conversion to normal sinus rhythm",
        "Investigations",
        "Rhythm control",
        "PHC/CHC management",
        "District hospital management",
        "Tertiary centre management",
        "Management algorithm",
    ]

    def __init__(self, pdf_path: str):
        """Initialize PDF extractor.

        Args:
            pdf_path: Path to the PDF file.
        """
        self.pdf_path = Path(pdf_path)
        if not self.pdf_path.exists():
            raise FileNotFoundError(f"PDF not found: {pdf_path}")

        self.document: Optional[fitz.Document] = None
        self.plumber_pdf: Optional[pdfplumber.PDF] = None

    def load(self) -> None:
        """Load the PDF document."""
        logger.info(f"Loading PDF: {self.pdf_path}")
        self.document = fitz.open(str(self.pdf_path))
        self.plumber_pdf = pdfplumber.open(str(self.pdf_path))
        logger.info(f"PDF loaded successfully. Total pages: {len(self.document)}")

    def close(self) -> None:
        """Close the PDF document."""
        if self.document:
            self.document.close()
        if self.plumber_pdf:
            self.plumber_pdf.close()
        logger.info("PDF closed")

    def extract_metadata(self) -> Dict[str, Any]:
        """Extract document metadata.

        Returns:
            Dictionary containing document metadata.
        """
        if not self.document:
            raise RuntimeError("PDF not loaded. Call load() first.")

        metadata = {
            "page_count": len(self.document),
            "metadata": self.document.metadata,
            "is_encrypted": self.document.is_encrypted,
            "pdf_path": str(self.pdf_path),
            "file_size": self.pdf_path.stat().st_size,
        }

        logger.info(f"Metadata extracted: {metadata}")
        return metadata

    def extract_page_text(self, page_num: int) -> Dict[str, Any]:
        """Extract text from a specific page.

        Args:
            page_num: Page number (0-indexed).

        Returns:
            Dictionary containing page text and metadata.
        """
        if not self.document:
            raise RuntimeError("PDF not loaded. Call load() first.")

        page = self.document[page_num]
        text = page.get_text()

        return {
            "page_number": page_num + 1,  # 1-indexed for output
            "text": text,
            "char_count": len(text),
            "word_count": len(text.split()),
        }

    def extract_all_text(self) -> List[Dict[str, Any]]:
        """Extract text from all pages.

        Returns:
            List of dictionaries containing page text.
        """
        if not self.document:
            raise RuntimeError("PDF not loaded. Call load() first.")

        pages = []
        for page_num in range(len(self.document)):
            page_data = self.extract_page_text(page_num)
            pages.append(page_data)
            logger.debug(f"Extracted page {page_num + 1}: {page_data['word_count']} words")

        logger.info(f"Extracted text from {len(pages)} pages")
        return pages

    def extract_tables(self) -> List[Dict[str, Any]]:
        """Extract tables from the PDF.

        Returns:
            List of dictionaries containing table data.
        """
        if not self.plumber_pdf:
            raise RuntimeError("PDF not loaded. Call load() first.")

        tables = []
        for page_num, page in enumerate(self.plumber_pdf.pages):
            page_tables = page.extract_tables()
            for table_idx, table in enumerate(page_tables):
                if table:
                    tables.append({
                        "page_number": page_num + 1,
                        "table_index": table_idx,
                        "rows": len(table),
                        "cols": len(table[0]) if table else 0,
                        "data": table,
                    })
                    logger.debug(f"Extracted table {table_idx + 1} from page {page_num + 1}")

        logger.info(f"Extracted {len(tables)} tables")
        return tables

    def extract_images(self) -> List[Dict[str, Any]]:
        """Extract image information from the PDF.

        Returns:
            List of dictionaries containing image metadata.
        """
        if not self.document:
            raise RuntimeError("PDF not loaded. Call load() first.")

        images = []
        for page_num in range(len(self.document)):
            page = self.document[page_num]
            image_list = page.get_images()

            for img_idx, img in enumerate(image_list):
                xref = img[0]
                base_image = self.document.extract_image(xref)
                image_data = {
                    "page_number": page_num + 1,
                    "image_index": img_idx,
                    "xref": xref,
                    "width": base_image.get("width", 0),
                    "height": base_image.get("height", 0),
                    "format": base_image.get("ext", ""),
                    "requires_ocr": True,  # Assume images may need OCR
                }
                images.append(image_data)
                logger.debug(f"Found image {img_idx + 1} on page {page_num + 1}")

        logger.info(f"Found {len(images)} images")
        return images

    def identify_sections(self, pages: List[Dict[str, Any]]) -> Dict[str, List[Dict[str, Any]]]:
        """Identify document sections based on known section headers.

        Args:
            pages: List of page dictionaries.

        Returns:
            Dictionary mapping section names to their content.
        """
        sections: Dict[str, List[Dict[str, Any]]] = {}

        current_section = "General"
        sections[current_section] = []

        for page in pages:
            page_num = page["page_number"]
            text = page["text"]
            lines = text.split("\n")

            for line in lines:
                line_stripped = line.strip()
                if not line_stripped:
                    continue

                # Check if this line matches a known section header
                matched_section = None
                for known_section in self.KNOWN_SECTIONS:
                    if known_section.lower() in line_stripped.lower():
                        matched_section = known_section
                        break

                if matched_section:
                    current_section = matched_section
                    if current_section not in sections:
                        sections[current_section] = []
                    logger.debug(f"Found section: {current_section} on page {page_num}")
                else:
                    sections[current_section].append({
                        "page_number": page_num,
                        "text": line_stripped,
                    })

        # Remove empty sections
        sections = {k: v for k, v in sections.items() if v}

        logger.info(f"Identified {len(sections)} sections")
        return sections

    def extract_all(self) -> ExtractedContent:
        """Extract all content from the PDF.

        Returns:
            ExtractedContent object containing all extracted data.
        """
        self.load()

        try:
            # Extract metadata
            metadata = self.extract_metadata()

            # Extract text
            pages = self.extract_all_text()

            # Extract tables
            tables = self.extract_tables()

            # Extract images
            images = self.extract_images()

            # Identify sections
            sections = self.identify_sections(pages)

            # Create extracted content
            content = ExtractedContent(
                document_id=self.pdf_path.stem,
                document_name=self.pdf_path.name,
                total_pages=metadata["page_count"],
                pages=pages,
                sections=sections,
                tables=tables,
                images=images,
                extraction_metadata={
                    "extraction_date": datetime.now().isoformat(),
                    "pdf_metadata": metadata["metadata"],
                    "file_size": metadata["file_size"],
                },
            )

            logger.info("Complete extraction finished")
            return content

        finally:
            self.close()

    def save_to_json(self, output_path: str) -> None:
        """Extract and save content to JSON file.

        Args:
            output_path: Path to save the JSON file.
        """
        content = self.extract_all()

        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)

        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(content.model_dump(mode="json"), f, indent=2, ensure_ascii=False)

        logger.info(f"Extracted content saved to: {output_path}")

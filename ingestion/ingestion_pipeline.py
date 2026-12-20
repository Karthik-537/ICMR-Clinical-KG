"""Ingestion pipeline that coordinates PDF and OCR extraction."""

import json
import logging
from pathlib import Path
from typing import Dict, Any, Optional

from .pdf_extractor import PDFExtractor, ExtractedContent
from .ocr_extractor import OCRExtractor

logger = logging.getLogger(__name__)


class IngestionPipeline:
    """Pipeline for ingesting PDF documents with OCR fallback."""

    def __init__(self, pdf_path: str, output_dir: str = "data/extracted"):
        """Initialize ingestion pipeline.

        Args:
            pdf_path: Path to the PDF file.
            output_dir: Directory to save extracted content.
        """
        self.pdf_path = pdf_path
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

        self.pdf_extractor = PDFExtractor(pdf_path)
        self.ocr_extractor = OCRExtractor()

    def run(self, enable_ocr: bool = True) -> ExtractedContent:
        """Run the complete ingestion pipeline.

        Args:
            enable_ocr: Whether to use OCR for images.

        Returns:
            ExtractedContent object.
        """
        logger.info(f"Starting ingestion pipeline for: {self.pdf_path}")

        # Extract PDF content
        content = self.pdf_extractor.extract_all()

        # Process images with OCR if enabled
        if enable_ocr and content.images:
            logger.info(f"Processing {len(content.images)} images with OCR")
            for img in content.images:
                # Note: This would require extracting the actual image bytes
                # For now, we mark them as requiring manual review
                img["ocr_status"] = "requires_manual_review"
                img["extracted_text"] = None

        # Save to JSON
        output_path = self.output_dir / "extracted_document.json"
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(content.model_dump(mode="json"), f, indent=2, ensure_ascii=False)

        logger.info(f"Ingestion pipeline completed. Output saved to: {output_path}")
        return content

    def load_extracted(self) -> Optional[Dict[str, Any]]:
        """Load previously extracted content.

        Returns:
            Dictionary containing extracted content or None.
        """
        output_path = self.output_dir / "extracted_document.json"
        if not output_path.exists():
            logger.warning(f"No extracted content found at: {output_path}")
            return None

        with open(output_path, "r", encoding="utf-8") as f:
            content = json.load(f)

        logger.info(f"Loaded extracted content from: {output_path}")
        return content

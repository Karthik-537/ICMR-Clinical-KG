"""OCR extraction module using RapidOCR."""

import logging
from pathlib import Path
from typing import Optional

from rapidocr_onnxruntime import RapidOCR

logger = logging.getLogger(__name__)


class OCRExtractor:
    """Extracts text from images using OCR."""

    def __init__(self, use_gpu: bool = False):
        """Initialize OCR extractor.

        Args:
            use_gpu: Whether to use GPU acceleration.
        """
        self.ocr_engine = RapidOCR(use_gpu=use_gpu)
        logger.info("OCR engine initialized")

    def extract_from_image_file(self, image_path: str) -> Optional[str]:
        """Extract text from an image file.

        Args:
            image_path: Path to the image file.

        Returns:
            Extracted text or None if extraction fails.
        """
        if not Path(image_path).exists():
            logger.error(f"Image file not found: {image_path}")
            return None

        try:
            result, _ = self.ocr_engine(image_path)
            if result:
                # Join all detected text
                text = "\n".join([line[1] for line in result])
                logger.info(f"OCR extracted {len(text)} characters from {image_path}")
                return text
            else:
                logger.warning(f"No text detected in image: {image_path}")
                return None
        except Exception as e:
            logger.error(f"OCR extraction failed for {image_path}: {e}")
            return None

    def extract_from_image_bytes(self, image_bytes: bytes) -> Optional[str]:
        """Extract text from image bytes.

        Args:
            image_bytes: Raw image bytes.

        Returns:
            Extracted text or None if extraction fails.
        """
        try:
            result, _ = self.ocr_engine(image_bytes)
            if result:
                text = "\n".join([line[1] for line in result])
                logger.info(f"OCR extracted {len(text)} characters from image bytes")
                return text
            else:
                logger.warning("No text detected in image bytes")
                return None
        except Exception as e:
            logger.error(f"OCR extraction failed from bytes: {e}")
            return None

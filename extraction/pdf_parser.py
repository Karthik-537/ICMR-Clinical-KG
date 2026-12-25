"""PDF parser using LlamaCloud for document extraction."""

import json
import logging
from pathlib import Path
from typing import Dict, List, Optional, Any
from llama_cloud import LlamaCloud
from tenacity import retry, stop_after_attempt, wait_exponential

from config.settings import settings

# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


class PDFParser:
    """Parse PDF documents using LlamaCloud API."""

    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize PDF parser.

        Args:
            api_key: LlamaCloud API key. If None, uses settings.
        """
        self.api_key = api_key or settings.LLAMA_CLOUD_API_KEY
        if not self.api_key:
            raise ValueError("LlamaCloud API key is required")

        self.client = LlamaCloud(api_key=self.api_key)
        logger.info("PDFParser initialized")

    @retry(
        stop=stop_after_attempt(settings.MAX_RETRIES),
        wait=wait_exponential(multiplier=1, min=2, max=10)
    )
    def upload_pdf(self, pdf_path: Path) -> Any:
        """
        Upload PDF to LlamaCloud.

        Args:
            pdf_path: Path to PDF file

        Returns:
            Uploaded file object
        """
        if not pdf_path.exists():
            raise FileNotFoundError(f"PDF file not found: {pdf_path}")

        logger.info(f"Uploading PDF: {pdf_path}")
        file = self.client.files.create(
            file=str(pdf_path),
            purpose="parse"
        )
        logger.info(f"PDF uploaded successfully. File ID: {file.id}")
        return file

    @retry(
        stop=stop_after_attempt(settings.MAX_RETRIES),
        wait=wait_exponential(multiplier=1, min=2, max=10)
    )
    def parse_pdf(self, file_id: str) -> Any:
        """
        Parse uploaded PDF using LlamaCloud.

        Args:
            file_id: LlamaCloud file ID

        Returns:
            Parse result object
        """
        logger.info(f"Parsing PDF with file_id: {file_id}")
        result = self.client.parsing.parse(
            file_id=file_id,
            tier="agentic",
            version="latest",
            expand=["text", "markdown", "items"]
        )
        logger.info("PDF parsed successfully")
        return result

    def extract_structured_items(self, result: Any) -> List[Dict[str, Any]]:
        """
        Extract structured items from parse result.

        Args:
            result: LlamaCloud parse result

        Returns:
            List of structured items with metadata
        """
        extracted_items = []

        if not hasattr(result, "items") or not hasattr(result.items, "pages"):
            logger.warning("No items found in parse result")
            return extracted_items

        for page in result.items.pages:
            if not hasattr(page, "items"):
                continue

            for item in page.items:
                item_data = {
                    "page_number": page.page_number,
                    "type": getattr(item, "type", None),
                    "value": getattr(item, "value", None),
                    "markdown": getattr(item, "md", None),
                    "rows": getattr(item, "rows", None),
                    "csv": getattr(item, "csv", None),
                    "caption": getattr(item, "caption", None),
                    "url": getattr(item, "url", None)
                }
                extracted_items.append(item_data)

        logger.info(f"Extracted {len(extracted_items)} structured items")
        return extracted_items

    def extract_text_content(self, result: Any) -> str:
        """
        Extract plain text from parse result.

        Args:
            result: LlamaCloud parse result

        Returns:
            Combined text content from all pages
        """
        if not hasattr(result, "text") or not hasattr(result.text, "pages"):
            logger.warning("No text found in parse result")
            return ""

        text_content = "\n\n".join(
            page.text for page in result.text.pages
        )
        logger.info(f"Extracted {len(text_content)} characters of text")
        return text_content

    def extract_markdown_content(self, result: Any) -> str:
        """
        Extract markdown content from parse result.

        Args:
            result: LlamaCloud parse result

        Returns:
            Combined markdown content from successful pages
        """
        if not hasattr(result, "markdown") or not hasattr(result.markdown, "pages"):
            logger.warning("No markdown found in parse result")
            return ""

        markdown_content = "\n\n".join(
            page.markdown
            for page in result.markdown.pages
            if hasattr(page, "success") and page.success
        )
        logger.info(f"Extracted {len(markdown_content)} characters of markdown")
        return markdown_content

    def parse_and_export(
        self,
        pdf_path: Path,
        output_dir: Optional[Path] = None
    ) -> Dict[str, Path]:
        """
        Complete workflow: upload, parse, and export PDF content.

        Args:
            pdf_path: Path to PDF file
            output_dir: Directory for exported files. If None, uses settings.EXTRACTED_DIR

        Returns:
            Dictionary mapping export type to file path
        """
        if output_dir is None:
            output_dir = settings.EXTRACTED_DIR

        output_dir.mkdir(parents=True, exist_ok=True)
        pdf_name = pdf_path.stem

        # Upload and parse
        file = self.upload_pdf(pdf_path)
        result = self.parse_pdf(file.id)

        # Extract content
        text_content = self.extract_text_content(result)
        markdown_content = self.extract_markdown_content(result)
        structured_items = self.extract_structured_items(result)

        # Export files
        exported_files = {}

        # Export text
        text_path = output_dir / f"{pdf_name}.txt"
        text_path.write_text(text_content, encoding="utf-8")
        exported_files["text"] = text_path
        logger.info(f"Exported text to: {text_path}")

        # Export markdown
        markdown_path = output_dir / f"{pdf_name}.md"
        markdown_path.write_text(markdown_content, encoding="utf-8")
        exported_files["markdown"] = markdown_path
        logger.info(f"Exported markdown to: {markdown_path}")

        # Export structured items
        items_path = output_dir / f"{pdf_name}_items.json"
        with open(items_path, "w", encoding="utf-8") as f:
            json.dump(structured_items, f, indent=4, ensure_ascii=False)
        exported_files["items"] = items_path
        logger.info(f"Exported items to: {items_path}")

        return exported_files

    def get_page_markdown(self, result: Any, page_number: int) -> Optional[str]:
        """
        Get markdown content for a specific page.

        Args:
            result: LlamaCloud parse result
            page_number: Page number (1-indexed)

        Returns:
            Markdown content for the page, or None if not found
        """
        if not hasattr(result, "markdown") or not hasattr(result.markdown, "pages"):
            return None

        for page in result.markdown.pages:
            if hasattr(page, "page_number") and page.page_number == page_number:
                if hasattr(page, "success") and page.success:
                    return page.markdown
        return None

    def get_page_text(self, result: Any, page_number: int) -> Optional[str]:
        """
        Get text content for a specific page.

        Args:
            result: LlamaCloud parse result
            page_number: Page number (1-indexed)

        Returns:
            Text content for the page, or None if not found
        """
        if not hasattr(result, "text") or not hasattr(result.text, "pages"):
            return None

        for page in result.text.pages:
            if hasattr(page, "page_number") and page.page_number == page_number:
                return page.text
        return None

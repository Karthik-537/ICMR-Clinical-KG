"""Document builder for creating LangChain Documents from parsed PDF content."""

import logging, os
from pathlib import Path
from typing import List, Optional, Any

from langchain_core.documents import Document

from config.settings import settings
from dotenv import load_dotenv

load_dotenv()

# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


class DocumentBuilder:
    """Build LangChain Documents from parsed PDF content."""

    def __init__(self):
        """Initialize document builder."""
        logger.info("DocumentBuilder initialized")

    def build_documents_from_parse_result(
        self,
        parse_result: Any,
        source_pdf: Path
    ) -> List[Document]:
        """
        Create one LangChain Document per successfully extracted page.

        Args:
            parse_result: LlamaCloud parse result
            source_pdf: Path to source PDF file

        Returns:
            List of LangChain Documents, one per page
        """
        documents = []

        if not hasattr(parse_result, "markdown") or not hasattr(parse_result.markdown, "pages"):
            logger.warning("No markdown pages found in parse result")
            return documents

        pdf_name = source_pdf.name

        for page in parse_result.markdown.pages:
            if not hasattr(page, "success") or not page.success:
                logger.debug(f"Skipping unsuccessful page: {page.page_number}")
                continue

            if not hasattr(page, "page_number"):
                logger.warning("Page missing page_number attribute, skipping")
                continue

            if not hasattr(page, "markdown"):
                logger.warning(f"Page {page.page_number} missing markdown content, skipping")
                continue

            # Create Document with page-level content
            document = Document(
                page_content=page.markdown,
                metadata={
                    "source": pdf_name,
                    "page_number": page.page_number,
                    "source_path": os.getenv("ICMR_STW_SOURCE_URL", ""),
                }
            )
            documents.append(document)
            logger.debug(f"Created document for page {page.page_number}")

        logger.info(f"Built {len(documents)} documents from {pdf_name}")
        return documents

    def build_documents_from_text_pages(
        self,
        parse_result: Any,
        source_pdf: Path
    ) -> List[Document]:
        """
        Create Documents from text content as fallback.

        Args:
            parse_result: LlamaCloud parse result
            source_pdf: Path to source PDF file

        Returns:
            List of LangChain Documents
        """
        documents = []

        if not hasattr(parse_result, "text") or not hasattr(parse_result.text, "pages"):
            logger.warning("No text pages found in parse result")
            return documents

        pdf_name = source_pdf.name

        for page in parse_result.text.pages:
            if not hasattr(page, "page_number"):
                logger.warning("Page missing page_number attribute, skipping")
                continue

            if not hasattr(page, "text"):
                logger.warning(f"Page {page.page_number} missing text content, skipping")
                continue

            document = Document(
                page_content=page.text,
                metadata={
                    "source": pdf_name,
                    "page_number": page.page_number,
                    "source_path": str(source_pdf)
                }
            )
            documents.append(document)

        logger.info(f"Built {len(documents)} text documents from {pdf_name}")
        return documents

    def build_documents_from_markdown_file(
        self,
        markdown_path: Path,
        source_pdf: Path
    ) -> List[Document]:
        """
        Create Documents from an exported markdown file.

        This is a fallback method when the parse result is not available
        but a markdown export exists.

        Args:
            markdown_path: Path to markdown file
            source_pdf: Path to source PDF file

        Returns:
            List of Documents (single document with all content)
        """
        if not markdown_path.exists():
            raise FileNotFoundError(f"Markdown file not found: {markdown_path}")

        content = markdown_path.read_text(encoding="utf-8")

        # Since we don't have page boundaries from a single markdown file,
        # create one document with all content
        document = Document(
            page_content=content,
            metadata={
                "source": source_pdf.name,
                "source_path": str(source_pdf),
                "markdown_path": str(markdown_path)
            }
        )

        logger.info(f"Built document from markdown file: {markdown_path}")
        return [document]

    def build_documents(
        self,
        parse_result: Optional[Any] = None,
        source_pdf: Optional[Path] = None,
        markdown_path: Optional[Path] = None
    ) -> List[Document]:
        """
        Build Documents with multiple fallback strategies.

        Priority:
        1. From parse result markdown pages (preferred)
        2. From parse result text pages (fallback)
        3. From markdown file (last resort)

        Args:
            parse_result: LlamaCloud parse result
            source_pdf: Path to source PDF file
            markdown_path: Path to exported markdown file

        Returns:
            List of LangChain Documents
        """
        if parse_result is not None and source_pdf is not None:
            # Try markdown pages first
            documents = self.build_documents_from_parse_result(parse_result, source_pdf)
            if documents:
                return documents

            # Fallback to text pages
            documents = self.build_documents_from_text_pages(parse_result, source_pdf)
            if documents:
                return documents

        if markdown_path is not None and source_pdf is not None:
            # Last resort: use markdown file
            return self.build_documents_from_markdown_file(markdown_path, source_pdf)

        logger.error("No valid inputs provided to build documents")
        return []

    def split_document_by_page_markers(
        self,
        document: Document,
        page_marker: str = "--- Page"
    ) -> List[Document]:
        """
        Split a single document by page markers if present.

        This is useful when markdown export contains page separators.

        Args:
            document: Document to split
            page_marker: String that marks page boundaries

        Returns:
            List of Documents split by pages
        """
        content = document.page_content
        if page_marker not in content:
            logger.debug("No page markers found, returning original document")
            return [document]

        pages = content.split(page_marker)
        documents = []

        for i, page_content in enumerate(pages, start=1):
            if not page_content.strip():
                continue

            new_metadata = document.metadata.copy()
            new_metadata["page_number"] = i
            new_metadata["split_from"] = document.metadata.get("source", "unknown")

            doc = Document(
                page_content=page_content.strip(),
                metadata=new_metadata
            )
            documents.append(doc)

        logger.info(f"Split document into {len(documents)} pages")
        return documents

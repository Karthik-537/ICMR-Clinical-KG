"""Script to extract document content from PDF."""

import logging
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from ingestion.ingestion_pipeline import IngestionPipeline

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)

logger = logging.getLogger(__name__)


def main():
    """Main execution function."""
    pdf_path = "data/source/atrial_fibrillation.pdf"
    output_dir = "data/extracted"

    # Check if PDF exists
    if not Path(pdf_path).exists():
        logger.error(f"PDF not found: {pdf_path}")
        sys.exit(1)

    # Run ingestion pipeline
    pipeline = IngestionPipeline(pdf_path, output_dir)
    content = pipeline.run(enable_ocr=True)

    # Print summary
    logger.info("=" * 60)
    logger.info("EXTRACTION SUMMARY")
    logger.info("=" * 60)
    logger.info(f"Document: {content.document_name}")
    logger.info(f"Total pages: {content.total_pages}")
    logger.info(f"Sections identified: {len(content.sections)}")
    logger.info(f"Tables extracted: {len(content.tables)}")
    logger.info(f"Images found: {len(content.images)}")
    logger.info("=" * 60)

    # Print sections
    logger.info("Sections found:")
    for section_name, section_content in content.sections.items():
        logger.info(f"  - {section_name}: {len(section_content)} lines")


if __name__ == "__main__":
    main()

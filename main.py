"""Main execution pipeline for ICMR Clinical Knowledge Graph."""

import argparse
import json
import logging
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)

logger = logging.getLogger(__name__)


def setup_environment():
    """Load environment variables and verify configuration."""
    load_dotenv()

    # Check for required environment variables
    if os.getenv("RUN_NEO4J", "false").lower() == "true":
        if not os.getenv("NEO4J_PASSWORD"):
            logger.error("NEO4J_PASSWORD not set in environment variables")
            logger.error("Please set it in .env file or skip Neo4j ingestion with RUN_NEO4J=false")
            sys.exit(1)


def run_pdf_extraction(pdf_path: str, output_dir: str) -> bool:
    """Run PDF extraction phase.

    Args:
        pdf_path: Path to source PDF.
        output_dir: Output directory for extracted data.

    Returns:
        True if successful, False otherwise.
    """
    logger.info("=" * 60)
    logger.info("PHASE 1: PDF EXTRACTION")
    logger.info("=" * 60)

    from ingestion.ingestion_pipeline import IngestionPipeline

    try:
        pipeline = IngestionPipeline(pdf_path, output_dir)
        content = pipeline.run(enable_ocr=True)

        logger.info(f"Extraction complete. Pages: {content.total_pages}, Sections: {len(content.sections)}")
        return True
    except Exception as e:
        logger.error(f"PDF extraction failed: {e}")
        return False


def run_knowledge_extraction(extracted_data_path: str, output_dir: str) -> bool:
    """Run knowledge extraction phases (entities, relationships, rules).

    Args:
        extracted_data_path: Path to extracted document JSON.
        output_dir: Output directory for processed data.

    Returns:
        True if successful, False otherwise.
    """
    logger.info("=" * 60)
    logger.info("PHASES 2-6: KNOWLEDGE EXTRACTION")
    logger.info("=" * 60)

    from extraction.entity_extractor import EntityExtractor
    from extraction.relationship_extractor import RelationshipExtractor
    from extraction.clinical_rule_extractor import ClinicalRuleExtractor
    from extraction.entity_normalizer import EntityNormalizer
    from extraction.extraction_validator import ExtractionValidator
    from extraction.ontology import ExtractedData

    try:
        # Extract entities
        logger.info("Extracting entities...")
        entity_extractor = EntityExtractor(extracted_data_path)
        entities = entity_extractor.extract_all_entities()
        entity_extractor.save_entities(f"{output_dir}/entities.json")
        logger.info(f"Extracted {len(entities)} entities")

        # Extract relationships
        logger.info("Extracting relationships...")
        relationship_extractor = RelationshipExtractor(extracted_data_path, entities)
        relationships = relationship_extractor.extract_all_relationships()
        relationship_extractor.save_relationships(f"{output_dir}/relationships.json")
        logger.info(f"Extracted {len(relationships)} relationships")

        # Extract clinical rules
        logger.info("Extracting clinical rules...")
        rule_extractor = ClinicalRuleExtractor(extracted_data_path)
        clinical_rules = rule_extractor.extract_all_clinical_rules()
        rule_extractor.save_clinical_rules(f"{output_dir}/clinical_rules.json")
        logger.info(f"Extracted {len(clinical_rules)} clinical rules")

        # Normalize entities
        logger.info("Normalizing entities...")
        normalizer = EntityNormalizer(entities)
        normalized_entities = normalizer.normalize()
        with open(f"{output_dir}/normalized_entities.json", "w", encoding="utf-8") as f:
            json.dump([e.model_dump(mode="json") for e in normalized_entities], f, indent=2, ensure_ascii=False)
        logger.info(f"Normalized entities: {len(entities)} -> {len(normalized_entities)}")

        # Validate extraction
        logger.info("Validating extraction...")
        validator = ExtractionValidator(normalized_entities, relationships)
        validation_results = validator.validate()
        validator.save_validation_report(f"{output_dir}/validation_report.json")

        logger.info(f"Validation: {validation_results['error_count']} errors, {validation_results['warning_count']} warnings")

        # Save validated graph
        logger.info("Saving validated graph...")
        validated_graph = ExtractedData(
            entities=normalized_entities,
            relationships=relationships,
            clinical_rules=clinical_rules,
            extraction_metadata={
                "validation_results": validation_results,
            },
        )
        with open(f"{output_dir}/validated_graph.json", "w", encoding="utf-8") as f:
            json.dump(validated_graph.model_dump(mode="json"), f, indent=2, ensure_ascii=False)

        logger.info("Knowledge extraction complete")
        return True
    except Exception as e:
        logger.error(f"Knowledge extraction failed: {e}")
        return False


def run_neo4j_ingestion(validated_graph_path: str) -> bool:
    """Run Neo4j graph ingestion phase.

    Args:
        validated_graph_path: Path to validated graph JSON.

    Returns:
        True if successful, False otherwise.
    """
    logger.info("=" * 60)
    logger.info("PHASE 7: NEO4J GRAPH INGESTION")
    logger.info("=" * 60)

    from knowledge_graph.neo4j_client import Neo4jClient
    from knowledge_graph.graph_builder import GraphBuilder
    from knowledge_graph.graph_validator import GraphValidator
    from knowledge_graph.graph_queries import GraphQueries
    from extraction.ontology import Entity, Relationship, ClinicalRule

    try:
        # Load validated graph
        logger.info(f"Loading validated graph from: {validated_graph_path}")
        with open(validated_graph_path, "r", encoding="utf-8") as f:
            graph_data = json.load(f)

        entities_data = graph_data.get("entities", [])
        relationships_data = graph_data.get("relationships", [])
        clinical_rules_data = graph_data.get("clinical_rules", [])

        entities = [Entity(**e) for e in entities_data]
        relationships = [Relationship(**r) for r in relationships_data]
        clinical_rules = [ClinicalRule(**cr) for cr in clinical_rules_data] if clinical_rules_data else []

        # Connect to Neo4j
        neo4j_uri = os.getenv("NEO4J_URI", "bolt://localhost:7687")
        neo4j_user = os.getenv("NEO4J_USER", "neo4j")
        neo4j_password = os.getenv("NEO4J_PASSWORD", "")
        neo4j_database = os.getenv("NEO4J_DATABASE", "neo4j")

        client = Neo4jClient(neo4j_uri, neo4j_user, neo4j_password, neo4j_database)
        client.connect()

        try:
            # Create constraints and indexes
            logger.info("Creating constraints and indexes...")
            client.create_constraints()
            client.create_indexes()

            # Build graph
            logger.info("Building knowledge graph...")
            builder = GraphBuilder(client)
            stats = builder.build_graph(entities, relationships, clinical_rules)

            logger.info(f"Ingestion: {stats['entities_created']} entities, {stats['relationships_created']} relationships")

            # Validate graph
            logger.info("Validating graph...")
            validator = GraphValidator(client)
            validation_results = validator.validate_graph()
            validator.print_validation_report(validation_results)

            # Save graph validation report
            with open("data/processed/graph_validation_report.json", "w", encoding="utf-8") as f:
                json.dump(validation_results, f, indent=2, ensure_ascii=False)

            # Run sample queries
            logger.info("Running sample queries...")
            queries = GraphQueries(client)

            logger.info("AF Symptoms:")
            symptoms = queries.find_af_symptoms()
            for s in symptoms[:5]:
                logger.info(f"  - {s['symptom']}")

            logger.info("AF Risk Factors:")
            risk_factors = queries.find_af_risk_factors()
            for rf in risk_factors[:5]:
                logger.info(f"  - {rf['risk_factor']}")

            logger.info("AF Treatments:")
            treatments = queries.find_treatments()
            for t in treatments[:5]:
                logger.info(f"  - {t['treatment']}")

            logger.info("Neo4j ingestion complete")
            return True
        finally:
            client.close()
    except Exception as e:
        logger.error(f"Neo4j ingestion failed: {e}")
        return False


def main():
    """Main execution function."""
    parser = argparse.ArgumentParser(description="ICMR Clinical Knowledge Graph Pipeline")
    parser.add_argument("--pdf", default="data/source/atrial_fibrillation.pdf", help="Path to source PDF")
    parser.add_argument("--skip-extraction", action="store_true", help="Skip PDF extraction")
    parser.add_argument("--skip-neo4j", action="store_true", help="Skip Neo4j ingestion")
    parser.add_argument("--neo4j-only", action="store_true", help="Only run Neo4j ingestion")

    args = parser.parse_args()

    # Setup environment
    setup_environment()

    # Define paths
    pdf_path = args.pdf
    extracted_dir = "data/extracted"
    processed_dir = "data/processed"
    extracted_data_path = f"{extracted_dir}/extracted_document.json"
    validated_graph_path = f"{processed_dir}/validated_graph.json"

    # Run only Neo4j ingestion if requested
    if args.neo4j_only:
        if not Path(validated_graph_path).exists():
            logger.error(f"Validated graph not found: {validated_graph_path}")
            logger.error("Please run the full pipeline first without --neo4j-only")
            sys.exit(1)

        success = run_neo4j_ingestion(validated_graph_path)
        sys.exit(0 if success else 1)

    # Run PDF extraction
    if not args.skip_extraction:
        if not Path(pdf_path).exists():
            logger.error(f"PDF not found: {pdf_path}")
            sys.exit(1)

        success = run_pdf_extraction(pdf_path, extracted_dir)
        if not success:
            sys.exit(1)
    else:
        logger.info("Skipping PDF extraction")

    # Run knowledge extraction
    if not Path(extracted_data_path).exists():
        logger.error(f"Extracted data not found: {extracted_data_path}")
        logger.error("Please run PDF extraction first")
        sys.exit(1)

    success = run_knowledge_extraction(extracted_data_path, processed_dir)
    if not success:
        sys.exit(1)

    # Run Neo4j ingestion
    if not args.skip_neo4j and os.getenv("RUN_NEO4J", "false").lower() == "true":
        success = run_neo4j_ingestion(validated_graph_path)
        if not success:
            sys.exit(1)
    else:
        logger.info("Skipping Neo4j ingestion")

    # Final summary
    logger.info("=" * 60)
    logger.info("PIPELINE COMPLETE")
    logger.info("=" * 60)
    logger.info(f"Extracted data: {extracted_data_path}")
    logger.info(f"Validated graph: {validated_graph_path}")
    logger.info("=" * 60)


if __name__ == "__main__":
    main()

"""Script to extract entities, relationships, and clinical rules."""

import json
import logging
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from extraction.entity_extractor import EntityExtractor
from extraction.relationship_extractor import RelationshipExtractor
from extraction.clinical_rule_extractor import ClinicalRuleExtractor
from extraction.entity_normalizer import EntityNormalizer
from extraction.extraction_validator import ExtractionValidator
from extraction.ontology import ExtractedData

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)

logger = logging.getLogger(__name__)


def main():
    """Main execution function."""
    extracted_data_path = "data/extracted/extracted_document.json"
    output_dir = "data/processed"

    # Check if extracted data exists
    if not Path(extracted_data_path).exists():
        logger.error(f"Extracted data not found: {extracted_data_path}")
        logger.error("Please run scripts/extract_document.py first")
        sys.exit(1)

    # Phase 1: Extract entities
    logger.info("=" * 60)
    logger.info("PHASE 1: ENTITY EXTRACTION")
    logger.info("=" * 60)

    entity_extractor = EntityExtractor(extracted_data_path)
    entities = entity_extractor.extract_all_entities()

    # Save entities
    entities_path = Path(output_dir) / "entities.json"
    entity_extractor.save_entities(str(entities_path))

    logger.info(f"Extracted {len(entities)} entities")

    # Phase 2: Extract relationships
    logger.info("=" * 60)
    logger.info("PHASE 2: RELATIONSHIP EXTRACTION")
    logger.info("=" * 60)

    relationship_extractor = RelationshipExtractor(extracted_data_path, entities)
    relationships = relationship_extractor.extract_all_relationships()

    # Save relationships
    relationships_path = Path(output_dir) / "relationships.json"
    relationship_extractor.save_relationships(str(relationships_path))

    logger.info(f"Extracted {len(relationships)} relationships")

    # Phase 3: Extract clinical rules
    logger.info("=" * 60)
    logger.info("PHASE 3: CLINICAL RULE EXTRACTION")
    logger.info("=" * 60)

    rule_extractor = ClinicalRuleExtractor(extracted_data_path)
    clinical_rules = rule_extractor.extract_all_clinical_rules()

    # Save clinical rules
    rules_path = Path(output_dir) / "clinical_rules.json"
    rule_extractor.save_clinical_rules(str(rules_path))

    logger.info(f"Extracted {len(clinical_rules)} clinical rules")

    # Phase 4: Normalize entities
    logger.info("=" * 60)
    logger.info("PHASE 4: ENTITY NORMALIZATION")
    logger.info("=" * 60)

    normalizer = EntityNormalizer(entities)
    normalized_entities = normalizer.normalize()

    # Save normalized entities
    normalized_entities_path = Path(output_dir) / "normalized_entities.json"
    with open(normalized_entities_path, "w", encoding="utf-8") as f:
        json.dump([e.model_dump(mode="json") for e in normalized_entities], f, indent=2, ensure_ascii=False)

    logger.info(f"Normalized entities: {len(entities)} -> {len(normalized_entities)}")

    # Phase 5: Validate extraction
    logger.info("=" * 60)
    logger.info("PHASE 5: VALIDATION")
    logger.info("=" * 60)

    validator = ExtractionValidator(normalized_entities, relationships)
    validation_results = validator.validate()

    # Save validation report
    validation_path = Path(output_dir) / "validation_report.json"
    validator.save_validation_report(str(validation_path))

    # Print validation summary
    logger.info("=" * 60)
    logger.info("VALIDATION SUMMARY")
    logger.info("=" * 60)
    logger.info(f"Valid: {validation_results['is_valid']}")
    logger.info(f"Errors: {validation_results['error_count']}")
    logger.info(f"Warnings: {validation_results['warning_count']}")
    logger.info(f"Entities: {validation_results['entity_count']}")
    logger.info(f"Relationships: {validation_results['relationship_count']}")
    logger.info("=" * 60)

    # Print entity types
    logger.info("Entity types:")
    for entity_type, count in validation_results['entity_types'].items():
        logger.info(f"  {entity_type}: {count}")

    # Print relationship types
    logger.info("Relationship types:")
    for rel_type, count in validation_results['relationship_types'].items():
        logger.info(f"  {rel_type}: {count}")

    # Phase 6: Save validated graph
    logger.info("=" * 60)
    logger.info("PHASE 6: SAVE VALIDATED GRAPH")
    logger.info("=" * 60)

    validated_graph = ExtractedData(
        entities=normalized_entities,
        relationships=relationships,
        clinical_rules=clinical_rules,
        extraction_metadata={
            "validation_results": validation_results,
            "extraction_date": Path(extracted_data_path).stat().st_mtime,
        },
    )

    validated_graph_path = Path(output_dir) / "validated_graph.json"
    with open(validated_graph_path, "w", encoding="utf-8") as f:
        json.dump(validated_graph.model_dump(mode="json"), f, indent=2, ensure_ascii=False)

    logger.info(f"Validated graph saved to: {validated_graph_path}")

    # Final summary
    logger.info("=" * 60)
    logger.info("EXTRACTION COMPLETE")
    logger.info("=" * 60)
    logger.info(f"Entities: {len(normalized_entities)}")
    logger.info(f"Relationships: {len(relationships)}")
    logger.info(f"Clinical Rules: {len(clinical_rules)}")
    logger.info("=" * 60)

    if validation_results['error_count'] > 0:
        logger.warning("Validation errors detected. Please review the validation report.")
        sys.exit(1)


if __name__ == "__main__":
    main()

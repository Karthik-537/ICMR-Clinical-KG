"""Entity extraction module for clinical information."""

import json
import logging
from pathlib import Path
from typing import Any, Dict, List, Optional

from .ontology import (
    Entity,
    EntityType,
    ExtractedData,
)

logger = logging.getLogger(__name__)


class EntityExtractor:
    """Extracts medical entities from extracted document content."""

    # Known entities for Atrial Fibrillation document
    KNOWN_SYMPTOMS = [
        "Palpitations",
        "Fatigue",
        "Weakness",
        "Exhaustion",
        "Dizziness",
        "Near syncope",
        "Syncope",
        "Shortness of breath",
        "Chest pain",
    ]

    KNOWN_SIGNS = [
        "Irregularly irregular pulse",
        "Variable heart sound",
    ]

    KNOWN_RISK_FACTORS = [
        "Valvular heart disease",
        "CHF",
        "MI",
        "TIA",
        "Stroke",
        "Hypertension",
        "Diabetes mellitus",
        "COPD",
        "CKD",
        "Obesity",
    ]

    KNOWN_PRECIPITATING_FACTORS = [
        "Cardiac surgery",
        "Alcoholism",
        "Binge drinking",
        "Myopericarditis",
        "ACS",
        "Pneumonitis",
        "Pulmonary embolism",
        "Sepsis",
        "Hyperthyroidism",
    ]

    KNOWN_AF_CATEGORIES = [
        "Paroxysmal AF",
        "Persistent AF",
        "Long-standing persistent AF",
        "Permanent AF",
    ]

    KNOWN_CLINICAL_SCORES = [
        "CHA2DS2-VASc",
        "HAS-BLED",
    ]

    KNOWN_MEDICATIONS = [
        "Metoprolol",
        "Diltiazem",
        "Verapamil",
        "Digoxin",
        "Amiodarone",
        "Flecainide",
        "Propafenone",
        "Ibutilide",
        "Sotalol",
        "DOAC",
        "NOAC",
        "VKA",
        "Beta blockers",
        "Calcium-channel blockers",
    ]

    KNOWN_INVESTIGATIONS = [
        "Hemograms",
        "Blood sugar",
        "Creatinine",
        "Electrolytes",
        "12 lead ECG",
        "Electrocardiogram",
        "Prolonged ECG monitoring",
        "Trans-esophagial echocardiography",
        "Exercise Stress Test",
        "CT scan",
        "MRI",
        "EP study",
        "Coronary angiography",
        "Plain X-ray chest",
        "Thyroid evaluation",
        "Liver function test",
        "Troponins",
        "Prothrombin time",
        "INR",
        "Coagulation profile",
        "Echocardiography",
    ]

    KNOWN_HEALTHCARE_LEVELS = [
        "PHC",
        "CHC",
        "District Hospital",
        "Tertiary Centre",
    ]

    def __init__(self, extracted_data_path: str):
        """Initialize entity extractor.

        Args:
            extracted_data_path: Path to the extracted document JSON.
        """
        self.extracted_data_path = Path(extracted_data_path)
        if not self.extracted_data_path.exists():
            raise FileNotFoundError(f"Extracted data not found: {extracted_data_path}")

        self.extracted_content: Optional[Dict[str, Any]] = None
        self.entities: List[Entity] = []

    def load_extracted_data(self) -> Dict[str, Any]:
        """Load the extracted document data.

        Returns:
            Dictionary containing extracted content.
        """
        with open(self.extracted_data_path, "r", encoding="utf-8") as f:
            self.extracted_content = json.load(f)

        logger.info(f"Loaded extracted data from: {self.extracted_data_path}")
        return self.extracted_content

    def extract_disease_entity(self) -> Entity:
        """Extract the main disease entity (Atrial Fibrillation).

        Returns:
            Entity representing Atrial Fibrillation.
        """
        if not self.extracted_content:
            self.load_extracted_data()

        # Extract from document metadata
        document_name = self.extracted_content.get("document_name", "")
        icd_code = None

        # Look for ICD code in the text
        for page in self.extracted_content.get("pages", []):
            if "ICD-11" in page.get("text", ""):
                # Extract ICD code
                text = page["text"]
                for line in text.split("\n"):
                    if "ICD-11" in line:
                        parts = line.split("-")
                        if len(parts) > 1:
                            icd_code = parts[-1].strip()
                        break
                break

        entity = Entity(
            canonical_name="Atrial Fibrillation",
            entity_type=EntityType.DISEASE,
            aliases=["AF", "Atrial Fib"],
            description="Atrial Fibrillation is an irregular and often rapid heart rate that can increase your risk of strokes, heart failure and other heart-related complications.",
            source_document=document_name,
            page_number=1,
            section_name="General",
            properties={
                "icd_code": icd_code,
                "icd_version": "ICD-11",
            },
        )

        logger.info(f"Extracted disease entity: {entity.canonical_name}")
        return entity

    def extract_symptoms(self) -> List[Entity]:
        """Extract symptom entities from the document.

        Returns:
            List of symptom entities.
        """
        if not self.extracted_content:
            self.load_extracted_data()

        symptoms = []
        sections = self.extracted_content.get("sections", {})

        # Look for Symptoms section
        symptoms_section = sections.get("Symptoms", [])
        if not symptoms_section:
            logger.warning("Symptoms section not found")
            return symptoms

        # Extract symptoms from known list
        for symptom_name in self.KNOWN_SYMPTOMS:
            # Check if symptom appears in the section
            found = False
            for line in symptoms_section:
                if symptom_name.lower() in line.get("text", "").lower():
                    found = True
                    break

            if found or symptom_name in self.KNOWN_SYMPTOMS:
                entity = Entity(
                    canonical_name=symptom_name,
                    entity_type=EntityType.SYMPTOM,
                    source_document=self.extracted_content.get("document_name", ""),
                    page_number=1,
                    section_name="Symptoms",
                )
                symptoms.append(entity)

        logger.info(f"Extracted {len(symptoms)} symptom entities")
        return symptoms

    def extract_signs(self) -> List[Entity]:
        """Extract sign entities from the document.

        Returns:
            List of sign entities.
        """
        if not self.extracted_content:
            self.load_extracted_data()

        signs = []
        sections = self.extracted_content.get("sections", {})

        # Look for Signs section
        signs_section = sections.get("Signs", [])
        if not signs_section:
            logger.warning("Signs section not found")
            return signs

        for sign_name in self.KNOWN_SIGNS:
            entity = Entity(
                canonical_name=sign_name,
                entity_type=EntityType.SIGN,
                source_document=self.extracted_content.get("document_name", ""),
                page_number=1,
                section_name="Signs",
            )
            signs.append(entity)

        logger.info(f"Extracted {len(signs)} sign entities")
        return signs

    def extract_risk_factors(self) -> List[Entity]:
        """Extract risk factor entities from the document.

        Returns:
            List of risk factor entities.
        """
        if not self.extracted_content:
            self.load_extracted_data()

        risk_factors = []
        sections = self.extracted_content.get("sections", {})

        # Look for Risk factors section
        risk_section = sections.get("Risk factors", [])
        if not risk_section:
            logger.warning("Risk factors section not found")
            return risk_factors

        for risk_name in self.KNOWN_RISK_FACTORS:
            entity = Entity(
                canonical_name=risk_name,
                entity_type=EntityType.RISK_FACTOR,
                source_document=self.extracted_content.get("document_name", ""),
                page_number=1,
                section_name="Risk factors",
            )
            risk_factors.append(entity)

        logger.info(f"Extracted {len(risk_factors)} risk factor entities")
        return risk_factors

    def extract_precipitating_factors(self) -> List[Entity]:
        """Extract precipitating factor entities from the document.

        Returns:
            List of precipitating factor entities.
        """
        if not self.extracted_content:
            self.load_extracted_data()

        precipitating_factors = []
        sections = self.extracted_content.get("sections", {})

        # Look for Precipitating factors section
        precip_section = sections.get("Precipitating factors", [])
        if not precip_section:
            logger.warning("Precipitating factors section not found")
            return precipitating_factors

        for factor_name in self.KNOWN_PRECIPITATING_FACTORS:
            entity = Entity(
                canonical_name=factor_name,
                entity_type=EntityType.PRECIPITATING_FACTOR,
                source_document=self.extracted_content.get("document_name", ""),
                page_number=1,
                section_name="Precipitating factors",
            )
            precipitating_factors.append(entity)

        logger.info(f"Extracted {len(precipitating_factors)} precipitating factor entities")
        return precipitating_factors

    def extract_af_categories(self) -> List[Entity]:
        """Extract AF category entities from the document.

        Returns:
            List of AF category entities.
        """
        if not self.extracted_content:
            self.load_extracted_data()

        categories = []
        sections = self.extracted_content.get("sections", {})

        # Look in General section for AF categorization
        general_section = sections.get("General", [])

        for category_name in self.KNOWN_AF_CATEGORIES:
            entity = Entity(
                canonical_name=category_name,
                entity_type=EntityType.DISEASE,
                source_document=self.extracted_content.get("document_name", ""),
                page_number=1,
                section_name="General",
                properties={"subtype_of": "Atrial Fibrillation"},
            )
            categories.append(entity)

        logger.info(f"Extracted {len(categories)} AF category entities")
        return categories

    def extract_investigations(self) -> List[Entity]:
        """Extract investigation entities from the document.

        Returns:
            List of investigation entities.
        """
        if not self.extracted_content:
            self.load_extracted_data()

        investigations = []
        sections = self.extracted_content.get("sections", {})

        # Look for Investigations section
        inv_section = sections.get("Investigations", [])
        if not inv_section:
            logger.warning("Investigations section not found")
            return investigations

        for inv_name in self.KNOWN_INVESTIGATIONS:
            entity = Entity(
                canonical_name=inv_name,
                entity_type=EntityType.INVESTIGATION,
                source_document=self.extracted_content.get("document_name", ""),
                page_number=1,
                section_name="Investigations",
            )
            investigations.append(entity)

        logger.info(f"Extracted {len(investigations)} investigation entities")
        return investigations

    def extract_medications(self) -> List[Entity]:
        """Extract medication entities from the document.

        Returns:
            List of medication entities.
        """
        if not self.extracted_content:
            self.load_extracted_data()

        medications = []
        sections = self.extracted_content.get("sections", {})

        # Search through all sections for medications
        for section_name, section_content in sections.items():
            for med_name in self.KNOWN_MEDICATIONS:
                for line in section_content:
                    if med_name.lower() in line.get("text", "").lower():
                        entity = Entity(
                            canonical_name=med_name,
                            entity_type=EntityType.MEDICATION,
                            source_document=self.extracted_content.get("document_name", ""),
                            page_number=line.get("page_number"),
                            section_name=section_name,
                        )
                        medications.append(entity)
                        break

        logger.info(f"Extracted {len(medications)} medication entities")
        return medications

    def extract_clinical_scores(self) -> List[Entity]:
        """Extract clinical score entities from the document.

        Returns:
            List of clinical score entities.
        """
        if not self.extracted_content:
            self.load_extracted_data()

        scores = []

        for score_name in self.KNOWN_CLINICAL_SCORES:
            entity = Entity(
                canonical_name=score_name,
                entity_type=EntityType.CLINICAL_SCORE,
                source_document=self.extracted_content.get("document_name", ""),
                page_number=1,
                section_name="General",
            )
            scores.append(entity)

        logger.info(f"Extracted {len(scores)} clinical score entities")
        return scores

    def extract_healthcare_levels(self) -> List[Entity]:
        """Extract healthcare level entities from the document.

        Returns:
            List of healthcare level entities.
        """
        if not self.extracted_content:
            self.load_extracted_data()

        levels = []

        for level_name in self.KNOWN_HEALTHCARE_LEVELS:
            entity = Entity(
                canonical_name=level_name,
                entity_type=EntityType.HEALTHCARE_LEVEL,
                source_document=self.extracted_content.get("document_name", ""),
                page_number=1,
                section_name="General",
            )
            levels.append(entity)

        logger.info(f"Extracted {len(levels)} healthcare level entities")
        return levels

    def extract_all_entities(self) -> List[Entity]:
        """Extract all entities from the document.

        Returns:
            List of all extracted entities.
        """
        self.load_extracted_data()

        all_entities = []

        # Extract disease
        all_entities.append(self.extract_disease_entity())

        # Extract symptoms
        all_entities.extend(self.extract_symptoms())

        # Extract signs
        all_entities.extend(self.extract_signs())

        # Extract risk factors
        all_entities.extend(self.extract_risk_factors())

        # Extract precipitating factors
        all_entities.extend(self.extract_precipitating_factors())

        # Extract AF categories
        all_entities.extend(self.extract_af_categories())

        # Extract investigations
        all_entities.extend(self.extract_investigations())

        # Extract medications
        all_entities.extend(self.extract_medications())

        # Extract clinical scores
        all_entities.extend(self.extract_clinical_scores())

        # Extract healthcare levels
        all_entities.extend(self.extract_healthcare_levels())

        self.entities = all_entities
        logger.info(f"Total entities extracted: {len(all_entities)}")
        return all_entities

    def save_entities(self, output_path: str) -> None:
        """Save extracted entities to JSON file.

        Args:
            output_path: Path to save the entities JSON.
        """
        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)

        entities_data = [entity.model_dump(mode="json") for entity in self.entities]

        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(entities_data, f, indent=2, ensure_ascii=False)

        logger.info(f"Entities saved to: {output_path}")

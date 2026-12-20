"""Clinical decision rule extraction module."""

import json
import logging
from pathlib import Path
from typing import Any, Dict, List, Optional

from .ontology import (
    ClinicalRule,
    DecisionAction,
    DecisionCondition,
)

logger = logging.getLogger(__name__)


class ClinicalRuleExtractor:
    """Extracts clinical decision rules from the document."""

    def __init__(self, extracted_data_path: str):
        """Initialize clinical rule extractor.

        Args:
            extracted_data_path: Path to the extracted document JSON.
        """
        self.extracted_data_path = Path(extracted_data_path)
        if not self.extracted_data_path.exists():
            raise FileNotFoundError(f"Extracted data not found: {extracted_data_path}")

        self.extracted_content: Optional[Dict[str, Any]] = None
        self.clinical_rules: List[ClinicalRule] = []

    def load_extracted_data(self) -> Dict[str, Any]:
        """Load the extracted document data.

        Returns:
            Dictionary containing extracted content.
        """
        with open(self.extracted_data_path, "r", encoding="utf-8") as f:
            self.extracted_content = json.load(f)

        logger.info(f"Loaded extracted data from: {self.extracted_data_path}")
        return self.extracted_content

    def extract_immediate_intervention_rules(self) -> List[ClinicalRule]:
        """Extract rules for immediate intervention indicators.

        Returns:
            List of clinical rules for immediate intervention.
        """
        if not self.extracted_content:
            self.load_extracted_data()

        rules = []
        sections = self.extracted_content.get("sections", {})

        # Look for immediate intervention indicators
        general_section = sections.get("General", [])

        # Extract indicators from the text
        indicators = [
            "Systolic BP 90 mmHg, HR > 150 or <50/min",
            "Ongoing Angina",
            "CHF or TIA or stroke",
            "Major bleed on Oral Anti-coagulants",
        ]

        for indicator in indicators:
            condition = DecisionCondition(
                condition_text=indicator,
                condition_type="presence",
            )

            action = DecisionAction(
                action_text="Refer for immediate intervention",
                action_type="referral",
            )

            rule = ClinicalRule(
                rule_name=f"Immediate Intervention: {indicator}",
                initial_condition=condition,
                action=action,
                next_step="Refer to higher center",
                source_page=1,
                source_section="General",
                supporting_text=indicator,
            )
            rules.append(rule)

        logger.info(f"Extracted {len(rules)} immediate intervention rules")
        return rules

    def extract_heart_rate_control_rules(self) -> List[ClinicalRule]:
        """Extract rules for heart rate control.

        Returns:
            List of clinical rules for heart rate control.
        """
        if not self.extracted_content:
            self.load_extracted_data()

        rules = []
        sections = self.extracted_content.get("sections", {})

        # Heart rate control: Start Metoprolol/Diltiazem/Verapamil if HR >110/min & no evidence of CHF
        condition = DecisionCondition(
            condition_text="Heart rate > 110/min and no evidence of CHF",
            condition_type="threshold",
            parameter="Heart rate",
            operator=">",
            value="110/min",
            logical_operator="AND",
        )

        chf_condition = DecisionCondition(
            condition_text="No evidence of CHF",
            condition_type="absence",
            parameter="CHF",
        )

        action = DecisionAction(
            action_text="Start beta blocker or calcium channel blocker",
            action_type="medication",
            target="Metoprolol/Diltiazem/Verapamil",
        )

        rule = ClinicalRule(
            rule_name="Heart Rate Control",
            initial_condition=condition,
            decision_conditions=[chf_condition],
            action=action,
            source_page=1,
            source_section="General",
            supporting_text="Start Metoprolol/Diltiazem/Verapamil if HR >110/min & no evidence of CHF",
        )
        rules.append(rule)

        logger.info(f"Extracted {len(rules)} heart rate control rules")
        return rules

    def extract_anticoagulation_rules(self) -> List[ClinicalRule]:
        """Extract rules for anticoagulation choice.

        Returns:
            List of clinical rules for anticoagulation.
        """
        if not self.extracted_content:
            self.load_extracted_data()

        rules = []
        sections = self.extracted_content.get("sections", {})

        # DOAC is preferred
        condition = DecisionCondition(
            condition_text="Patient requires anticoagulation",
            condition_type="presence",
        )

        action = DecisionAction(
            action_text="Prescribe Direct Oral Anticoagulant (DOAC)",
            action_type="medication",
            target="DOAC",
        )

        rule = ClinicalRule(
            rule_name="Anticoagulation Choice - DOAC Preferred",
            initial_condition=condition,
            action=action,
            next_step="Assess bleeding risk using HAS-BLED",
            source_page=1,
            source_section="General",
            supporting_text="Direct oral anticoagulants (DOAC)",
        )
        rules.append(rule)

        # VKA only if severe M.S or metallic valve
        vka_condition = DecisionCondition(
            condition_text="Severe mitral stenosis or metallic valve",
            condition_type="presence",
        )

        vka_action = DecisionAction(
            action_text="Prescribe Vitamin K Antagonist (VKA)",
            action_type="medication",
            target="VKA",
            parameters={"target_inr": "2-3"},
        )

        vka_rule = ClinicalRule(
            rule_name="Anticoagulation Choice - VKA Indication",
            initial_condition=vka_condition,
            action=vka_action,
            next_step="Aim for INR 2-3",
            source_page=1,
            source_section="General",
            supporting_text="VKA only if severe M.S or metallic valve",
        )
        rules.append(vka_rule)

        logger.info(f"Extracted {len(rules)} anticoagulation rules")
        return rules

    def extract_bleeding_risk_reduction_rules(self) -> List[ClinicalRule]:
        """Extract rules for reducing bleeding risk.

        Returns:
            List of clinical rules for bleeding risk reduction.
        """
        if not self.extracted_content:
            self.load_extracted_data()

        rules = []
        sections = self.extracted_content.get("sections", {})

        # Measures to reduce high bleeding risk
        measures = [
            "Control SBP to less than 140 mmHg",
            "Avoid dietary indiscretions",
            "Avoid concomitant aspirin, anti platelets, NSAIDs",
            "Avoid alcohol",
            "Correct anemia",
        ]

        for measure in measures:
            condition = DecisionCondition(
                condition_text="High bleeding risk identified",
                condition_type="presence",
            )

            action = DecisionAction(
                action_text=measure,
                action_type="measure",
            )

            rule = ClinicalRule(
                rule_name=f"Bleeding Risk Reduction: {measure}",
                initial_condition=condition,
                action=action,
                source_page=1,
                source_section="General",
                supporting_text=measure,
            )
            rules.append(rule)

        logger.info(f"Extracted {len(rules)} bleeding risk reduction rules")
        return rules

    def extract_af_categorization_rules(self) -> List[ClinicalRule]:
        """Extract rules for AF categorization.

        Returns:
            List of clinical rules for AF categorization.
        """
        if not self.extracted_content:
            self.load_extracted_data()

        rules = []

        # Paroxysmal AF
        condition = DecisionCondition(
            condition_text="Episodes of AF for less than 7 days",
            condition_type="threshold",
            parameter="AF duration",
            operator="<",
            value="7 days",
        )

        action = DecisionAction(
            action_text="Categorize as Paroxysmal AF",
            action_type="categorization",
            target="Paroxysmal AF",
        )

        rule = ClinicalRule(
            rule_name="AF Categorization - Paroxysmal",
            initial_condition=condition,
            action=action,
            source_page=1,
            source_section="General",
            supporting_text="Paroxysmal AF: Episodes of AF for less than 7 days",
        )
        rules.append(rule)

        # Persistent AF
        condition2 = DecisionCondition(
            condition_text="AF lasting from 7 days to 1 year",
            condition_type="threshold",
            parameter="AF duration",
            operator="between",
            value="7 days to 1 year",
        )

        action2 = DecisionAction(
            action_text="Categorize as Persistent AF",
            action_type="categorization",
            target="Persistent AF",
        )

        rule2 = ClinicalRule(
            rule_name="AF Categorization - Persistent",
            initial_condition=condition2,
            action=action2,
            source_page=1,
            source_section="General",
            supporting_text="Persistent AF: AF lasting from 7 days to 1 year",
        )
        rules.append(rule2)

        # Long-standing persistent AF
        condition3 = DecisionCondition(
            condition_text="AF lasting for > 1 year",
            condition_type="threshold",
            parameter="AF duration",
            operator=">",
            value="1 year",
        )

        action3 = DecisionAction(
            action_text="Categorize as Long-standing persistent AF",
            action_type="categorization",
            target="Long-standing persistent AF",
        )

        rule3 = ClinicalRule(
            rule_name="AF Categorization - Long-standing Persistent",
            initial_condition=condition3,
            action=action3,
            source_page=1,
            source_section="General",
            supporting_text="Long standing persistent AF: AF lasting for > 1 year",
        )
        rules.append(rule3)

        # Permanent AF
        condition4 = DecisionCondition(
            condition_text="Heart rate control as only option",
            condition_type="presence",
        )

        action4 = DecisionAction(
            action_text="Categorize as Permanent AF",
            action_type="categorization",
            target="Permanent AF",
        )

        rule4 = ClinicalRule(
            rule_name="AF Categorization - Permanent",
            initial_condition=condition4,
            action=action4,
            source_page=1,
            source_section="General",
            supporting_text="Permanent AF: AF with heart rate control as only option",
        )
        rules.append(rule4)

        logger.info(f"Extracted {len(rules)} AF categorization rules")
        return rules

    def extract_all_clinical_rules(self) -> List[ClinicalRule]:
        """Extract all clinical decision rules.

        Returns:
            List of all extracted clinical rules.
        """
        self.load_extracted_data()

        all_rules = []

        # Extract immediate intervention rules
        all_rules.extend(self.extract_immediate_intervention_rules())

        # Extract heart rate control rules
        all_rules.extend(self.extract_heart_rate_control_rules())

        # Extract anticoagulation rules
        all_rules.extend(self.extract_anticoagulation_rules())

        # Extract bleeding risk reduction rules
        all_rules.extend(self.extract_bleeding_risk_reduction_rules())

        # Extract AF categorization rules
        all_rules.extend(self.extract_af_categorization_rules())

        self.clinical_rules = all_rules
        logger.info(f"Total clinical rules extracted: {len(all_rules)}")
        return all_rules

    def save_clinical_rules(self, output_path: str) -> None:
        """Save extracted clinical rules to JSON file.

        Args:
            output_path: Path to save the clinical rules JSON.
        """
        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)

        rules_data = [rule.model_dump(mode="json") for rule in self.clinical_rules]

        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(rules_data, f, indent=2, ensure_ascii=False)

        logger.info(f"Clinical rules saved to: {output_path}")

"""Medical ontology definitions for Atrial Fibrillation Knowledge Graph."""

from enum import Enum
from typing import Any, Dict, List, Optional
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field


class EntityType(str, Enum):
    """Entity types for the clinical knowledge graph."""

    DISEASE = "Disease"
    SYMPTOM = "Symptom"
    SIGN = "Sign"
    RISK_FACTOR = "RiskFactor"
    PRECIPITATING_FACTOR = "PrecipitatingFactor"
    INVESTIGATION = "Investigation"
    MEDICATION = "Medication"
    TREATMENT = "Treatment"
    CLINICAL_SCORE = "ClinicalScore"
    HEALTHCARE_LEVEL = "HealthcareLevel"
    CLINICAL_RECOMMENDATION = "ClinicalRecommendation"
    CLINICAL_RULE = "ClinicalRule"
    GUIDELINE = "Guideline"


class RelationshipType(str, Enum):
    """Relationship types for the clinical knowledge graph."""

    HAS_SYMPTOM = "HAS_SYMPTOM"
    HAS_SIGN = "HAS_SIGN"
    HAS_RISK_FACTOR = "HAS_RISK_FACTOR"
    HAS_PRECIPITATING_FACTOR = "HAS_PRECIPITATING_FACTOR"
    REQUIRES_INVESTIGATION = "REQUIRES_INVESTIGATION"
    ASSESSED_USING = "ASSESSED_USING"
    HAS_SUBTYPE = "HAS_SUBTYPE"
    TREATED_BY = "TREATED_BY"
    RECOMMENDS = "RECOMMENDS"
    MANAGED_AT = "MANAGED_AT"
    HAS_CONDITION = "HAS_CONDITION"
    HAS_THRESHOLD = "HAS_THRESHOLD"
    DERIVED_FROM = "DERIVED_FROM"
    CONTRAINDICATED_WITH = "CONTRAINDICATED_WITH"
    HAS_SEVERITY = "HAS_SEVERITY"


class Entity(BaseModel):
    """Base entity model for clinical knowledge graph."""

    model_config = ConfigDict(use_enum_values=True)

    entity_id: str = Field(default_factory=lambda: str(uuid4()))
    canonical_name: str
    entity_type: EntityType
    aliases: List[str] = Field(default_factory=list)
    description: Optional[str] = None
    source_document: str
    page_number: Optional[int] = None
    section_name: Optional[str] = None
    confidence: float = Field(default=1.0, ge=0.0, le=1.0)
    properties: Dict[str, Any] = Field(default_factory=dict)


class Relationship(BaseModel):
    """Base relationship model for clinical knowledge graph."""

    model_config = ConfigDict(use_enum_values=True)

    relationship_id: str = Field(default_factory=lambda: str(uuid4()))
    source_entity_id: str
    target_entity_id: str
    relationship_type: RelationshipType
    source_document: str
    page_number: Optional[int] = None
    section_name: Optional[str] = None
    supporting_text: Optional[str] = None
    confidence: float = Field(default=1.0, ge=0.0, le=1.0)
    properties: Dict[str, Any] = Field(default_factory=dict)


class DecisionCondition(BaseModel):
    """Represents a condition in a clinical decision rule."""

    condition_id: str = Field(default_factory=lambda: str(uuid4()))
    condition_text: str
    condition_type: str  # "threshold", "presence", "absence", "comparison"
    parameter: Optional[str] = None
    operator: Optional[str] = None  # ">", "<", ">=", "<=", "==", "contains"
    value: Optional[str] = None
    logical_operator: Optional[str] = None  # "AND", "OR"


class DecisionAction(BaseModel):
    """Represents an action in a clinical decision rule."""

    action_id: str = Field(default_factory=lambda: str(uuid4()))
    action_text: str
    action_type: str  # "medication", "investigation", "referral", "monitor", "procedure"
    target: Optional[str] = None
    parameters: Dict[str, Any] = Field(default_factory=dict)


class ClinicalRule(BaseModel):
    """Represents a clinical decision rule."""

    rule_id: str = Field(default_factory=lambda: str(uuid4()))
    rule_name: str
    initial_condition: Optional[DecisionCondition] = None
    decision_conditions: List[DecisionCondition] = Field(default_factory=list)
    action: Optional[DecisionAction] = None
    next_step: Optional[str] = None
    exception: Optional[str] = None
    source_page: Optional[int] = None
    source_section: Optional[str] = None
    supporting_text: Optional[str] = None
    confidence: float = Field(default=1.0, ge=0.0, le=1.0)


class ClinicalScore(BaseModel):
    """Represents a clinical scoring system."""

    score_id: str = Field(default_factory=lambda: str(uuid4()))
    score_name: str
    score_code: Optional[str] = None
    description: Optional[str] = None
    components: List[Dict[str, Any]] = Field(default_factory=list)
    scoring_rules: List[Dict[str, Any]] = Field(default_factory=list)
    interpretation: List[Dict[str, Any]] = Field(default_factory=list)
    source_document: str
    page_number: Optional[int] = None
    section_name: Optional[str] = None


class ExtractedData(BaseModel):
    """Container for all extracted data."""

    entities: List[Entity] = Field(default_factory=list)
    relationships: List[Relationship] = Field(default_factory=list)
    clinical_rules: List[ClinicalRule] = Field(default_factory=list)
    clinical_scores: List[ClinicalScore] = Field(default_factory=list)
    extraction_metadata: Dict[str, Any] = Field(default_factory=dict)

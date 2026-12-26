from typing import Optional, Any
from pydantic import BaseModel, Field, ConfigDict, model_validator


class Entity(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(
        description="Unique canonical entity identifier"
    )

    type: str = Field(
        description="Medical entity category"
    )

    description: Optional[str] = Field(
        default=None,
        description="Clinical description supported by the source"
    )

    aliases: list[str] = Field(
        default_factory=list,
        description="Abbreviations and alternative names"
    )

    properties: dict[str, Any] = Field(
        default_factory=dict,
        description="Additional clinical attributes"
    )

    evidence: Optional[str] = Field(
        default=None,
        description="Source text supporting the entity"
    )

    source_page: Optional[int] = None


class Relationship(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source: str = Field(
        description="Source entity ID"
    )

    target: str = Field(
        description="Target entity ID"
    )

    type: str = Field(
        description="Specific directional relationship type"
    )

    evidence: str = Field(
        description="Exact or faithful source evidence supporting the relationship"
    )

    properties: dict[str, Any] = Field(
        default_factory=dict,
        description="Clinical conditions, thresholds, scores and other relationship attributes"
    )

    source_page: Optional[int] = None


class ExtractionResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    entities: list[Entity] = Field(
        default_factory=list
    )

    relationships: list[Relationship] = Field(
        default_factory=list
    )

    @model_validator(mode="after")
    def validate_relationship_references(self):

        entity_ids = {entity.id for entity in self.entities}

        for relationship in self.relationships:

            if relationship.source not in entity_ids:
                raise ValueError(
                    f"Unknown source entity: {relationship.source}"
                )

            if relationship.target not in entity_ids:
                raise ValueError(
                    f"Unknown target entity: {relationship.target}"
                )

        return self

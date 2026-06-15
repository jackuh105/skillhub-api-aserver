from pydantic import BaseModel, Field


class SkillMetadata(BaseModel):
    name: str = Field(..., description="Skill name (matches folder name)")
    description: str = Field(..., description="What the skill does and when to use it")
    license: str | None = Field(None, description="License name or reference")
    compatibility: str | None = Field(None, description="Environment requirements")
    metadata: dict[str, str] = Field(default_factory=dict, description="Arbitrary key-value metadata")
    allowed_tools: str | None = Field(None, description="Pre-approved tools", alias="allowed-tools")
    path: str | None = Field(None, exclude=True, description="Local filesystem path (internal use)")

    model_config = {
        "populate_by_name": True,
    }


class SkillPublic(BaseModel):
    """Public-facing skill model without internal path field."""
    name: str
    description: str
    license: str | None = None
    compatibility: str | None = None
    metadata: dict[str, str] = Field(default_factory=dict)
    allowed_tools: str | None = Field(None, alias="allowed-tools")

    model_config = {
        "populate_by_name": True,
    }

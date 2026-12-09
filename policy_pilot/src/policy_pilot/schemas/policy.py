
from pydantic import BaseModel, Field, field_validator
from typing import Optional


class PolicyMetadata(BaseModel):
    title: Optional[str] = None
    country: Optional[str] = None
    version: Optional[str] = None
    effective_date: Optional[str] = None
    audience: Optional[str] = None

    missing_fields: list[str] = Field(default_factory=list)

    sections: list[str] = Field(default_factory=list)
    eligibility_criteria: list[str] = Field(default_factory=list)
    responsibilities: list[str] = Field(default_factory=list)
    issues: list[str] = Field(default_factory=list)

    @field_validator("sections", mode="before")
    @classmethod
    def normalize_sections(cls, value):
        if value is None:
            return []

        if isinstance(value, str):
            return [value]

        if isinstance(value, list):
            result = []

            for section in value:
                if isinstance(section, dict):
                    title = section.get("title") or section.get("section_title", "")
                    content = section.get("content", "")

                    result.append(f"{title}: {content}" if title else content)

                else:
                    result.append(str(section))

            return result

        return value

    @field_validator(
        "eligibility_criteria",
        "responsibilities",
        "issues",
        mode="before"
    )
    @classmethod
    def normalize_list_fields(cls, value):
        if value is None:
            return []

        if isinstance(value, str):
            return [value]

        return value

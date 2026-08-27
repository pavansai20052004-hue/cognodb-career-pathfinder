from pydantic import BaseModel, Field, field_validator


class SkillInput(BaseModel):
    skills: list[str] = Field(default_factory=list, max_length=20)
    target_role: str

    @field_validator("skills")
    @classmethod
    def normalize_skills(cls, values: list[str]) -> list[str]:
        return list(dict.fromkeys(value.strip() for value in values if value.strip()))


class GraphNode(BaseModel):
    id: str
    label: str
    kind: str
    group: str | None = None
    level: int | None = None


class GraphEdge(BaseModel):
    source: str
    target: str
    type: str


class GraphPayload(BaseModel):
    nodes: list[GraphNode]
    edges: list[GraphEdge]

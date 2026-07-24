"""Universal Skill Intermediate Representation (USIR)."""

from __future__ import annotations

from enum import Enum
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, Field


class SkillPlatform(str, Enum):
    CLAUDE = "claude"
    CURSOR = "cursor"
    CODEX = "codex"
    VSCODE = "vscode"
    GENERIC = "generic"
    USIR = "usir"
    UNKNOWN = "unknown"


class WorkflowStep(BaseModel):
    id: str
    action: str
    description: str = ""
    details: str = ""


class ToolCapability(BaseModel):
    name: str
    required: bool = False
    notes: str = ""


class ScriptsCapability(BaseModel):
    enabled: bool = False
    paths: list[str] = Field(default_factory=list)


class Capabilities(BaseModel):
    tools: list[ToolCapability] = Field(default_factory=list)
    scripts: ScriptsCapability = Field(default_factory=ScriptsCapability)


class Resources(BaseModel):
    references: list[str] = Field(default_factory=list)
    assets: list[str] = Field(default_factory=list)
    examples: list[str] = Field(default_factory=list)


class FilesystemPermissions(BaseModel):
    read: bool = True
    write: bool = False


class NetworkPermissions(BaseModel):
    allowed: bool = False
    unrestricted: bool = False


class Permissions(BaseModel):
    filesystem: FilesystemPermissions = Field(default_factory=FilesystemPermissions)
    network: NetworkPermissions = Field(default_factory=NetworkPermissions)
    shell: bool = False
    credentials: bool = False


class Security(BaseModel):
    permissions: Permissions = Field(default_factory=Permissions)
    constraints: list[str] = Field(default_factory=list)
    findings: list[str] = Field(default_factory=list)


class Activation(BaseModel):
    triggers: list[str] = Field(default_factory=list)
    description: str = ""


class Purpose(BaseModel):
    category: str = ""
    domain: str = ""
    summary: str = ""


class SkillMeta(BaseModel):
    name: str
    version: str = "1.0.0"
    description: str = ""
    author: str = ""
    license: str = ""
    source_platform: SkillPlatform = SkillPlatform.UNKNOWN
    source_path: str = ""
    extra: dict[str, Any] = Field(default_factory=dict)


class ResourceFile(BaseModel):
    """In-memory copy of a resource file for round-trip conversion."""

    relative_path: str
    content: str = ""
    binary_base64: str | None = None


class SkillUSIR(BaseModel):
    """Platform-independent skill representation."""

    skill: SkillMeta
    purpose: Purpose = Field(default_factory=Purpose)
    activation: Activation = Field(default_factory=Activation)
    instructions: str = ""
    workflow: list[WorkflowStep] = Field(default_factory=list)
    examples: list[str] = Field(default_factory=list)
    capabilities: Capabilities = Field(default_factory=Capabilities)
    resources: Resources = Field(default_factory=Resources)
    security: Security = Field(default_factory=Security)
    files: list[ResourceFile] = Field(default_factory=list)
    raw_frontmatter: dict[str, Any] = Field(default_factory=dict)

    def to_yaml(self) -> str:
        data = self.model_dump(mode="json", exclude_none=True)
        return yaml.safe_dump(data, sort_keys=False, allow_unicode=True)

    def save(self, path: str | Path) -> Path:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(self.to_yaml(), encoding="utf-8")
        return path

    @classmethod
    def from_yaml(cls, path: str | Path) -> SkillUSIR:
        raw = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
        return cls.model_validate(raw)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> SkillUSIR:
        return cls.model_validate(data)

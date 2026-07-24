"""Generic agent skill package parser (manifest.yaml + instructions.md)."""

from __future__ import annotations

from pathlib import Path

import yaml

from usc.models.usir import (
    Activation,
    Capabilities,
    Purpose,
    ResourceFile,
    Resources,
    ScriptsCapability,
    SkillMeta,
    SkillPlatform,
    SkillUSIR,
    ToolCapability,
)
from usc.utils import collect_text_files, list_relative_files, read_text


def parse(root: Path) -> SkillUSIR:
    root = Path(root)
    manifest_path = root / "manifest.yaml"
    if not manifest_path.is_file():
        manifest_path = root / "manifest.yml"
    if not manifest_path.is_file():
        raise FileNotFoundError(f"No manifest.yaml in {root}")

    manifest = yaml.safe_load(read_text(manifest_path)) or {}
    if not isinstance(manifest, dict):
        manifest = {}

    name = str(manifest.get("name") or root.name)
    description = str(manifest.get("description") or "")
    version = str(manifest.get("version") or "1.0.0")

    instructions_path = root / "instructions.md"
    instructions = read_text(instructions_path) if instructions_path.is_file() else ""

    tools_raw = manifest.get("tools") or manifest.get("capabilities", {}).get("tools") or []
    tools = [ToolCapability(name=str(t)) for t in tools_raw]

    triggers = [str(t) for t in (manifest.get("triggers") or [])]
    script_paths = list_relative_files(root, "scripts")
    ref_paths = list_relative_files(root, "resources") + list_relative_files(root, "references")

    files = [
        ResourceFile(relative_path=rel, content=content)
        for rel, content in collect_text_files(root, ["scripts", "resources", "references", "assets"])
    ]

    return SkillUSIR(
        skill=SkillMeta(
            name=name,
            version=version,
            description=description,
            author=str(manifest.get("author") or ""),
            license=str(manifest.get("license") or ""),
            source_platform=SkillPlatform.GENERIC,
            source_path=str(root),
        ),
        purpose=Purpose(summary=description),
        activation=Activation(triggers=triggers, description=description),
        instructions=instructions.strip(),
        capabilities=Capabilities(
            tools=tools,
            scripts=ScriptsCapability(enabled=bool(script_paths), paths=script_paths),
        ),
        resources=Resources(references=ref_paths),
        files=files,
        raw_frontmatter=manifest,
    )

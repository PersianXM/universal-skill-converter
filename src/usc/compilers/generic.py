"""Compile USIR → generic agent skill package."""

from __future__ import annotations

from pathlib import Path

import yaml

from usc.compilers.common import build_instructions_body, write_resource_files
from usc.models.usir import SkillUSIR


def compile(usir: SkillUSIR, output_dir: Path) -> Path:
    skill_dir = output_dir / "skill-package"
    skill_dir.mkdir(parents=True, exist_ok=True)

    manifest = {
        "name": usir.skill.name,
        "version": usir.skill.version,
        "description": usir.skill.description or usir.purpose.summary,
        "author": usir.skill.author or None,
        "license": usir.skill.license or None,
        "triggers": usir.activation.triggers,
        "tools": [t.name for t in usir.capabilities.tools],
        "scripts": {"enabled": usir.capabilities.scripts.enabled},
        "security": usir.security.model_dump(),
    }
    # Drop nulls
    manifest = {k: v for k, v in manifest.items() if v not in (None, "", [])}

    (skill_dir / "manifest.yaml").write_text(
        yaml.safe_dump(manifest, sort_keys=False, allow_unicode=True),
        encoding="utf-8",
    )
    (skill_dir / "instructions.md").write_text(build_instructions_body(usir), encoding="utf-8")

    # Remap references/ → resources/ for generic package layout
    remapped = []
    for rf in usir.files:
        rel = rf.relative_path
        if rel.startswith("references/"):
            rel = "resources/" + rel[len("references/") :]
        remapped.append(rf.model_copy(update={"relative_path": rel}))
    cloned = usir.model_copy(deep=True)
    cloned.files = remapped
    write_resource_files(cloned, skill_dir)

    (skill_dir / "scripts").mkdir(exist_ok=True)
    (skill_dir / "resources").mkdir(exist_ok=True)
    return skill_dir

"""USIR YAML parser."""

from __future__ import annotations

from pathlib import Path

from usc.models.usir import SkillPlatform, SkillUSIR


def parse(root: Path) -> SkillUSIR:
    root = Path(root)
    if root.is_file():
        usir = SkillUSIR.from_yaml(root)
    else:
        candidate = root / "skill.usir.yaml"
        if not candidate.is_file():
            raise FileNotFoundError(f"No skill.usir.yaml in {root}")
        usir = SkillUSIR.from_yaml(candidate)
    usir.skill.source_platform = SkillPlatform.USIR
    usir.skill.source_path = str(root if root.is_dir() else root.parent)
    return usir

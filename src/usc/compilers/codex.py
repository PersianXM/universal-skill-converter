"""Compile USIR → Codex skill (.codex/skills/<name>/skill.md)."""

from __future__ import annotations

from pathlib import Path

from usc.compilers.common import ensure_dirs_from_capabilities, write_resource_files, write_skill_markdown
from usc.models.usir import SkillUSIR


def compile(usir: SkillUSIR, output_dir: Path) -> Path:
    skill_dir = output_dir / ".codex" / "skills" / usir.skill.name
    skill_dir.mkdir(parents=True, exist_ok=True)
    write_skill_markdown(skill_dir / "skill.md", usir)
    write_resource_files(usir, skill_dir)
    ensure_dirs_from_capabilities(usir, skill_dir)
    return skill_dir

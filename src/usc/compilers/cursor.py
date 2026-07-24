"""Compile USIR → Cursor skill (.cursor/skills/<name>/)."""

from __future__ import annotations

from pathlib import Path

from usc.compilers.common import ensure_dirs_from_capabilities, write_resource_files, write_skill_markdown
from usc.models.usir import SkillUSIR


def compile(usir: SkillUSIR, output_dir: Path) -> Path:
    """
    Emit Cursor-compatible skill layout.

    Primary layout (current Cursor Agent Skills):
      .cursor/skills/<name>/SKILL.md

    Also writes instructions.md as an alias copy for tools expecting the USC spec layout.
    """
    skill_dir = output_dir / ".cursor" / "skills" / usir.skill.name
    skill_dir.mkdir(parents=True, exist_ok=True)
    write_skill_markdown(skill_dir / "SKILL.md", usir)
    # Spec-compatible alias
    write_skill_markdown(skill_dir / "instructions.md", usir)
    write_resource_files(usir, skill_dir)
    ensure_dirs_from_capabilities(usir, skill_dir)
    return skill_dir

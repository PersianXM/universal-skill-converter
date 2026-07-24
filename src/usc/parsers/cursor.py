"""Cursor Skills parser (.cursor/skills/<name>/SKILL.md or instructions.md)."""

from __future__ import annotations

from pathlib import Path

from usc.models.usir import SkillPlatform, SkillUSIR
from usc.parsers.common import build_from_markdown


def _resolve_skill_root(path: Path) -> Path:
    path = Path(path)
    if path.is_file():
        return path.parent

    # Repo root containing .cursor/skills
    cursor_skills = path / ".cursor" / "skills"
    if cursor_skills.is_dir():
        for sd in sorted(cursor_skills.iterdir()):
            if not sd.is_dir():
                continue
            for name in ("SKILL.md", "instructions.md"):
                if (sd / name).is_file():
                    return sd

    # Already a skill directory
    for name in ("SKILL.md", "instructions.md"):
        if (path / name).is_file():
            return path

    raise FileNotFoundError(f"No Cursor skill entry found under {path}")


def parse(root: Path) -> SkillUSIR:
    skill_root = _resolve_skill_root(root)
    entry = skill_root / "SKILL.md"
    if not entry.is_file():
        entry = skill_root / "instructions.md"
    if not entry.is_file():
        raise FileNotFoundError(f"No SKILL.md or instructions.md in {skill_root}")

    return build_from_markdown(
        root=skill_root,
        entry=entry,
        platform=SkillPlatform.CURSOR,
        name_fallback=skill_root.name,
        resource_dirs=["scripts", "references", "assets"],
    )

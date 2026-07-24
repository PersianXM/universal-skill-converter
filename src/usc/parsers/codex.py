"""Codex Skills parser (.codex/skills/<name>/skill.md)."""

from __future__ import annotations

from pathlib import Path

from usc.models.usir import SkillPlatform, SkillUSIR
from usc.parsers.common import build_from_markdown


def _resolve_skill_root(path: Path) -> Path:
    path = Path(path)
    if path.is_file():
        return path.parent

    codex_skills = path / ".codex" / "skills"
    if codex_skills.is_dir():
        for sd in sorted(codex_skills.iterdir()):
            if sd.is_dir() and (sd / "skill.md").is_file():
                return sd

    if (path / "skill.md").is_file():
        return path

    raise FileNotFoundError(f"No Codex skill.md found under {path}")


def parse(root: Path) -> SkillUSIR:
    skill_root = _resolve_skill_root(root)
    entry = skill_root / "skill.md"
    if not entry.is_file():
        # Case-insensitive fallback
        candidates = list(skill_root.glob("skill.md")) + list(skill_root.glob("SKILL.md"))
        if not candidates:
            raise FileNotFoundError(f"No skill.md in {skill_root}")
        entry = candidates[0]

    return build_from_markdown(
        root=skill_root,
        entry=entry,
        platform=SkillPlatform.CODEX,
        name_fallback=skill_root.name,
        resource_dirs=["scripts", "references", "assets"],
    )

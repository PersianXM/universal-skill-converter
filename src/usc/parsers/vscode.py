"""VS Code Agent Skills parser."""

from __future__ import annotations

from pathlib import Path

from usc.models.usir import SkillPlatform, SkillUSIR
from usc.parsers.common import build_from_markdown


def _resolve_skill_root(path: Path) -> Path:
    path = Path(path)
    if path.is_file():
        return path.parent

    markers = [
        path / ".github" / "agents" / "skills",
        path / ".vscode" / "agents" / "skills",
        path / "agents" / "skills",
    ]
    for marker in markers:
        if not marker.is_dir():
            continue
        for sd in sorted(marker.iterdir()):
            if not sd.is_dir():
                continue
            for name in ("SKILL.md", "skill.md", "instructions.md"):
                if (sd / name).is_file():
                    return sd

    for name in ("SKILL.md", "skill.md", "instructions.md"):
        if (path / name).is_file():
            return path

    raise FileNotFoundError(f"No VS Code agent skill found under {path}")


def parse(root: Path) -> SkillUSIR:
    skill_root = _resolve_skill_root(root)
    entry = None
    for name in ("SKILL.md", "skill.md", "instructions.md"):
        candidate = skill_root / name
        if candidate.is_file():
            entry = candidate
            break
    if entry is None:
        raise FileNotFoundError(f"No skill entry file in {skill_root}")

    return build_from_markdown(
        root=skill_root,
        entry=entry,
        platform=SkillPlatform.VSCODE,
        name_fallback=skill_root.name,
        resource_dirs=["scripts", "references", "assets"],
    )

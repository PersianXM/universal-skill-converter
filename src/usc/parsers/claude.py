"""Claude Skills parser (SKILL.md + scripts/references/assets)."""

from __future__ import annotations

from pathlib import Path

from usc.models.usir import SkillPlatform, SkillUSIR
from usc.parsers.common import build_from_markdown


def parse(root: Path) -> SkillUSIR:
    root = Path(root)
    entry = root / "SKILL.md"
    if not entry.is_file():
        # Allow nested detection where root is already the skill folder with alternate casing
        candidates = list(root.glob("SKILL.md")) + list(root.glob("skill.md"))
        if not candidates:
            raise FileNotFoundError(f"No SKILL.md found in {root}")
        entry = candidates[0]
    return build_from_markdown(
        root=root,
        entry=entry,
        platform=SkillPlatform.CLAUDE,
        name_fallback=root.name,
        resource_dirs=["scripts", "references", "assets"],
    )

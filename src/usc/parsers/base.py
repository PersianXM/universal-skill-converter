"""Parser dispatch."""

from __future__ import annotations

from pathlib import Path

from usc.models.usir import SkillPlatform, SkillUSIR
from usc.parsers import claude, codex, cursor, generic, usir_parser, vscode


def parse_skill(path: str | Path, platform: SkillPlatform) -> SkillUSIR:
    root = Path(path)
    if platform == SkillPlatform.CLAUDE:
        return claude.parse(root)
    if platform == SkillPlatform.CURSOR:
        return cursor.parse(root)
    if platform == SkillPlatform.CODEX:
        return codex.parse(root)
    if platform == SkillPlatform.VSCODE:
        return vscode.parse(root)
    if platform == SkillPlatform.GENERIC:
        return generic.parse(root)
    if platform == SkillPlatform.USIR:
        return usir_parser.parse(root)
    raise ValueError(f"Cannot parse unknown platform: {platform}")

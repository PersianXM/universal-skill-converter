"""Compiler dispatch."""

from __future__ import annotations

from pathlib import Path

from usc.compilers import claude, codex, cursor, generic, usir_out, vscode
from usc.models.usir import SkillPlatform, SkillUSIR


def compile_skill(usir: SkillUSIR, target: SkillPlatform, output_dir: Path) -> Path:
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    if target == SkillPlatform.CLAUDE:
        return claude.compile(usir, output_dir)
    if target == SkillPlatform.CURSOR:
        return cursor.compile(usir, output_dir)
    if target == SkillPlatform.CODEX:
        return codex.compile(usir, output_dir)
    if target == SkillPlatform.VSCODE:
        return vscode.compile(usir, output_dir)
    if target == SkillPlatform.GENERIC:
        return generic.compile(usir, output_dir)
    if target == SkillPlatform.USIR:
        return usir_out.compile(usir, output_dir)
    raise ValueError(f"Unsupported compile target: {target}")

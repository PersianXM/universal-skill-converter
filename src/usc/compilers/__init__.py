"""Compiler package — USIR to target platforms."""

from __future__ import annotations

from pathlib import Path

from usc.compilers.base import compile_skill
from usc.models.usir import SkillPlatform, SkillUSIR


def compile_to(
    usir: SkillUSIR,
    target: SkillPlatform | str,
    output_dir: str | Path,
) -> Path:
    if isinstance(target, str):
        target = SkillPlatform(target.lower())
    return compile_skill(usir, target, Path(output_dir))


__all__ = ["compile_to", "compile_skill"]

"""Compile USIR → skill.usir.yaml."""

from __future__ import annotations

from pathlib import Path

from usc.models.usir import SkillUSIR


def compile(usir: SkillUSIR, output_dir: Path) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    path = output_dir / "skill.usir.yaml"
    # Avoid dumping huge file bodies into USIR by default — keep metadata lean
    lean = usir.model_copy(deep=True)
    # Keep file paths but truncate very large contents in YAML export
    for f in lean.files:
        if f.content and len(f.content) > 20_000:
            f.content = f.content[:20_000] + "\n# ... truncated ...\n"
    lean.save(path)
    return path

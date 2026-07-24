"""Shared compile helpers."""

from __future__ import annotations

from pathlib import Path

from usc.models.usir import SkillUSIR
from usc.utils import dump_frontmatter


def write_resource_files(usir: SkillUSIR, skill_dir: Path) -> None:
    for rf in usir.files:
        dest = skill_dir / rf.relative_path
        dest.parent.mkdir(parents=True, exist_ok=True)
        if rf.content is not None and rf.binary_base64 is None:
            dest.write_text(rf.content, encoding="utf-8")


def ensure_dirs_from_capabilities(usir: SkillUSIR, skill_dir: Path) -> None:
    if usir.capabilities.scripts.enabled or usir.capabilities.scripts.paths:
        (skill_dir / "scripts").mkdir(parents=True, exist_ok=True)
    if usir.resources.references:
        # Only create references/ if paths look nested under it
        if any(p.startswith("references/") or p == "references" for p in usir.resources.references):
            (skill_dir / "references").mkdir(parents=True, exist_ok=True)
    if usir.resources.assets:
        (skill_dir / "assets").mkdir(parents=True, exist_ok=True)


def build_instructions_body(usir: SkillUSIR) -> str:
    body = usir.instructions.strip()
    if not body:
        parts: list[str] = [f"# {usir.skill.name.replace('-', ' ').title()}", ""]
        if usir.purpose.summary:
            parts.extend([usir.purpose.summary, ""])
        if usir.workflow:
            parts.append("## Workflow")
            parts.append("")
            for i, step in enumerate(usir.workflow, 1):
                parts.append(f"{i}. **{step.description or step.id}** ({step.action})")
                if step.details:
                    parts.append(f"   {step.details}")
            parts.append("")
        if usir.examples:
            parts.append("## Examples")
            parts.append("")
            for ex in usir.examples:
                parts.append(ex)
                parts.append("")
        body = "\n".join(parts).strip()
    elif usir.examples and "## example" not in body.lower():
        body = body.rstrip() + "\n\n## Examples\n\n" + "\n\n".join(usir.examples)
    return body + "\n"


def frontmatter_for(usir: SkillUSIR, *, include_extra: bool = True) -> dict:
    meta: dict = {
        "name": usir.skill.name,
        "description": usir.skill.description or usir.purpose.summary or usir.activation.description,
    }
    if usir.skill.version and usir.skill.version != "1.0.0":
        meta["version"] = usir.skill.version
    if include_extra:
        for k, v in usir.raw_frontmatter.items():
            if k not in meta and k not in {"name", "description"}:
                meta[k] = v
        for k, v in usir.skill.extra.items():
            if k not in meta:
                meta[k] = v
    return meta


def write_skill_markdown(path: Path, usir: SkillUSIR, *, filename_note: str = "") -> None:
    meta = frontmatter_for(usir)
    body = build_instructions_body(usir)
    path.write_text(dump_frontmatter(meta, body), encoding="utf-8")

"""Deterministic skill optimizer (no LLM required for v1)."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from usc.models.usir import SkillUSIR
from usc.utils import extract_triggers_from_description


@dataclass
class OptimizeResult:
    usir: SkillUSIR
    changes: list[str] = field(default_factory=list)

    def summary(self) -> str:
        if not self.changes:
            return "No optimizations applied."
        lines = ["Optimizations:"]
        for c in self.changes:
            lines.append(f"  - {c}")
        return "\n".join(lines)


def _dedupe_blank_lines(text: str) -> str:
    return re.sub(r"\n{3,}", "\n\n", text).strip() + "\n"


def _dedupe_lines(text: str) -> tuple[str, int]:
    lines = text.splitlines()
    seen: set[str] = set()
    out: list[str] = []
    removed = 0
    for line in lines:
        key = line.strip()
        if key and key in seen and len(key) > 40:
            removed += 1
            continue
        if key:
            seen.add(key)
        out.append(line)
    return "\n".join(out), removed


def optimize(usir: SkillUSIR) -> OptimizeResult:
    changes: list[str] = []
    skill = usir.model_copy(deep=True)

    # Normalize name
    normalized = re.sub(r"[^a-z0-9]+", "-", skill.skill.name.lower()).strip("-")
    if normalized and normalized != skill.skill.name:
        changes.append(f"Normalized name: {skill.skill.name} → {normalized}")
        skill.skill.name = normalized

    # Improve description / triggers
    desc = skill.skill.description.strip()
    if desc and "use when" not in desc.lower() and skill.activation.triggers:
        trigger_phrase = ", ".join(skill.activation.triggers[:3])
        skill.skill.description = f"{desc.rstrip('.')} Use when {trigger_phrase}."
        changes.append("Improved trigger phrasing in description")
    elif not skill.activation.triggers and desc:
        skill.activation.triggers = extract_triggers_from_description(desc)
        if skill.activation.triggers:
            changes.append("Extracted activation triggers from description")

    # Deduplicate instructions
    if skill.instructions:
        cleaned, removed = _dedupe_lines(skill.instructions)
        cleaned = _dedupe_blank_lines(cleaned)
        if removed:
            changes.append(f"Removed {removed} duplicate instruction lines")
        if cleaned != skill.instructions:
            skill.instructions = cleaned
            if "dedup" not in " ".join(changes).lower() and cleaned != usir.instructions:
                changes.append("Normalized instruction whitespace")

    # Flag missing examples as soft optimization note
    if not skill.examples and "## example" not in skill.instructions.lower():
        stub = (
            "## Examples\n\n"
            f"### Example\nUser asks for help related to {skill.skill.name}.\n"
            "Follow the workflow above and produce the expected output.\n"
        )
        skill.instructions = skill.instructions.rstrip() + "\n\n" + stub
        changes.append("Added placeholder Examples section")

    # Sync purpose summary
    if not skill.purpose.summary and skill.skill.description:
        skill.purpose.summary = skill.skill.description
        changes.append("Synced purpose.summary from description")

    return OptimizeResult(usir=skill, changes=changes)

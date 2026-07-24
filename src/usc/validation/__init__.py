"""Validation engine for skills and USIR."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from usc.models.usir import SkillUSIR


@dataclass
class ValidationIssue:
    level: str  # error | warning
    message: str


@dataclass
class ValidationResult:
    valid: bool
    issues: list[ValidationIssue] = field(default_factory=list)

    def summary(self) -> str:
        status = "VALID" if self.valid else "INVALID"
        lines = [f"Validation: {status}"]
        if self.issues:
            for issue in self.issues:
                lines.append(f"  [{issue.level}] {issue.message}")
        else:
            lines.append("  No issues.")
        return "\n".join(lines)


NAME_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,63}$")


def validate_usir(usir: SkillUSIR) -> ValidationResult:
    issues: list[ValidationIssue] = []

    if not usir.skill.name:
        issues.append(ValidationIssue("error", "skill.name is required"))
    elif not NAME_RE.match(usir.skill.name):
        issues.append(
            ValidationIssue(
                "error",
                "skill.name must be lowercase kebab-case (max 64 chars)",
            )
        )

    if not (usir.skill.description or usir.purpose.summary):
        issues.append(ValidationIssue("error", "description is required"))
    elif len(usir.skill.description or usir.purpose.summary) > 1024:
        issues.append(ValidationIssue("warning", "description exceeds 1024 characters"))

    if not usir.instructions.strip():
        issues.append(ValidationIssue("warning", "instructions body is empty"))

    for step in usir.workflow:
        if not step.id:
            issues.append(ValidationIssue("error", "workflow step missing id"))

    # Progressive disclosure check
    if usir.instructions and len(usir.instructions) > 15_000 and not usir.resources.references:
        issues.append(
            ValidationIssue(
                "warning",
                "Large instructions without references/ — consider progressive disclosure",
            )
        )

    valid = not any(i.level == "error" for i in issues)
    return ValidationResult(valid=valid, issues=issues)

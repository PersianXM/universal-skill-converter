"""Skill quality analyzer."""

from __future__ import annotations

from dataclasses import dataclass, field

from usc.models.usir import SkillPlatform, SkillUSIR
from usc.security import SecurityReport, scan_usir


@dataclass
class QualityIssue:
    code: str
    message: str
    severity: str = "warning"  # error | warning | info


@dataclass
class AnalysisReport:
    platform: SkillPlatform
    quality_score: int
    issues: list[QualityIssue] = field(default_factory=list)
    security: SecurityReport | None = None
    stats: dict = field(default_factory=dict)

    def summary(self) -> str:
        lines = [
            f"Skill Type: {self.platform.value.title()}",
            f"Quality: {self.quality_score}/100",
        ]
        if self.issues:
            lines.append("Issues:")
            for issue in self.issues:
                lines.append(f"  - {issue.message}")
        else:
            lines.append("Issues: none")
        if self.security and self.security.findings:
            lines.append("")
            lines.append(self.security.summary())
        if self.stats:
            lines.append("")
            lines.append("Stats:")
            for k, v in self.stats.items():
                lines.append(f"  {k}: {v}")
        return "\n".join(lines)


def analyze(usir: SkillUSIR, *, run_security: bool = True) -> AnalysisReport:
    issues: list[QualityIssue] = []
    score = 100

    if not usir.skill.name:
        issues.append(QualityIssue("missing_name", "Missing skill name", "error"))
        score -= 25
    if not usir.skill.description and not usir.purpose.summary:
        issues.append(QualityIssue("missing_description", "Missing description", "error"))
        score -= 20
    elif usir.skill.description and len(usir.skill.description) < 40:
        issues.append(QualityIssue("weak_description", "Weak trigger description (too short)", "warning"))
        score -= 10

    if not usir.activation.triggers:
        issues.append(QualityIssue("weak_triggers", "Weak or missing trigger conditions", "warning"))
        score -= 10

    if not usir.instructions or len(usir.instructions.strip()) < 80:
        issues.append(QualityIssue("thin_instructions", "Core instructions are thin or missing", "warning"))
        score -= 15

    if not usir.examples and "## example" not in usir.instructions.lower():
        issues.append(QualityIssue("missing_examples", "Missing examples", "warning"))
        score -= 8

    if not usir.workflow:
        issues.append(QualityIssue("no_workflow", "No structured workflow steps detected", "info"))
        score -= 5

    if not usir.capabilities.tools:
        issues.append(QualityIssue("no_tools", "No tool requirements inferred", "info"))
        score -= 3

    desc = usir.skill.description.lower()
    if desc and "use when" not in desc and "when" not in desc:
        issues.append(
            QualityIssue(
                "trigger_phrasing",
                "Description should include when-to-use phrasing for progressive disclosure",
                "info",
            )
        )
        score -= 5

    security = scan_usir(usir) if run_security else None
    if security:
        for finding in security.findings:
            if finding.severity == "critical":
                score -= 15
            elif finding.severity == "high":
                score -= 8
            elif finding.severity == "medium":
                score -= 3

    score = max(0, min(100, score))
    return AnalysisReport(
        platform=usir.skill.source_platform,
        quality_score=score,
        issues=issues,
        security=security,
        stats={
            "name": usir.skill.name,
            "instruction_chars": len(usir.instructions),
            "workflow_steps": len(usir.workflow),
            "examples": len(usir.examples),
            "tools": len(usir.capabilities.tools),
            "scripts": len(usir.capabilities.scripts.paths),
            "references": len(usir.resources.references),
        },
    )

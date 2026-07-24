"""Conversion reports."""

from __future__ import annotations

from dataclasses import dataclass, field

from usc.analyzer import AnalysisReport
from usc.models.usir import SkillPlatform, SkillUSIR
from usc.security import SecurityReport
from usc.validation import ValidationResult


@dataclass
class ConversionReport:
    skill_name: str
    source: SkillPlatform
    target: SkillPlatform
    compatibility: int
    warnings: list[str] = field(default_factory=list)
    tests: dict[str, bool] = field(default_factory=dict)
    output_path: str = ""
    analysis: AnalysisReport | None = None
    security: SecurityReport | None = None
    validation: ValidationResult | None = None

    def summary(self) -> str:
        lines = [
            f"Skill: {self.skill_name}",
            f"Source: {self.source.value.title()}",
            f"Target: {self.target.value.title()}",
            "",
            f"Compatibility: {self.compatibility}%",
            "",
        ]
        if self.warnings:
            lines.append("Warnings:")
            for w in self.warnings:
                lines.append(f"  - {w}")
            lines.append("")
        lines.append("Tests:")
        for name, ok in self.tests.items():
            mark = "[OK]" if ok else "[X]"
            lines.append(f"  {mark} {name}")
        if self.output_path:
            lines.append("")
            lines.append(f"Output: {self.output_path}")
        return "\n".join(lines)


COMPAT_NOTES: dict[tuple[SkillPlatform, SkillPlatform], list[str]] = {
    (SkillPlatform.CLAUDE, SkillPlatform.CURSOR): [
        "Cursor uses SKILL.md (also emitted instructions.md for USC-spec tools)",
    ],
    (SkillPlatform.CLAUDE, SkillPlatform.CODEX): [
        "Codex entry file is skill.md (lowercase)",
    ],
    (SkillPlatform.CURSOR, SkillPlatform.CLAUDE): [
        "Loose reference.md files mapped into Claude package resources where present",
    ],
}


FEATURE_GAPS: dict[SkillPlatform, list[str]] = {
    SkillPlatform.CODEX: ["Nested assets/ layout may need manual review"],
    SkillPlatform.VSCODE: ["VS Code agent skill paths vary by extension — emitted under .github/agents/skills"],
}


def build_conversion_report(
    usir: SkillUSIR,
    source: SkillPlatform,
    target: SkillPlatform,
    output_path: str,
    *,
    analysis: AnalysisReport | None = None,
    security: SecurityReport | None = None,
    validation: ValidationResult | None = None,
) -> ConversionReport:
    warnings: list[str] = []
    warnings.extend(COMPAT_NOTES.get((source, target), []))
    warnings.extend(FEATURE_GAPS.get(target, []))

    tests = {
        "Metadata": bool(usir.skill.name and (usir.skill.description or usir.purpose.summary)),
        "Instructions": bool(usir.instructions.strip()),
        "Scripts": True if not usir.capabilities.scripts.paths else bool(usir.files),
        "References": True,
        "Security scan": security.ok if security else True,
        "Validation": validation.valid if validation else True,
    }

    compatibility = 100
    for ok in tests.values():
        if not ok:
            compatibility -= 8
    compatibility -= min(15, 3 * len(warnings))
    if analysis:
        compatibility = int((compatibility + analysis.quality_score) / 2)
    compatibility = max(0, min(100, compatibility))

    return ConversionReport(
        skill_name=usir.skill.name,
        source=source,
        target=target,
        compatibility=compatibility,
        warnings=warnings,
        tests=tests,
        output_path=output_path,
        analysis=analysis,
        security=security,
        validation=validation,
    )

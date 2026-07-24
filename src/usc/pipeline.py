"""High-level conversion pipeline."""

from __future__ import annotations

from pathlib import Path

from usc.analyzer import AnalysisReport, analyze
from usc.compilers import compile_to
from usc.discovery import DetectionResult, detect_skill, format_detection
from usc.models.usir import SkillPlatform, SkillUSIR
from usc.optimize import OptimizeResult, optimize
from usc.parsers import load_skill
from usc.report import ConversionReport, build_conversion_report
from usc.security import SecurityReport, scan_usir
from usc.validation import ValidationResult, validate_usir


def discover(path: str | Path) -> DetectionResult:
    return detect_skill(path)


def parse(path: str | Path, platform: SkillPlatform | str | None = None) -> SkillUSIR:
    return load_skill(str(path), platform)


def convert(
    path: str | Path,
    *,
    source: SkillPlatform | str | None = None,
    target: SkillPlatform | str,
    output_dir: str | Path,
    run_optimize: bool = False,
) -> ConversionReport:
    if isinstance(source, str):
        source = SkillPlatform(source.lower())
    if isinstance(target, str):
        target = SkillPlatform(target.lower())

    detection = detect_skill(path)
    resolved_source = source or detection.platform
    if resolved_source == SkillPlatform.UNKNOWN:
        raise ValueError(f"Could not detect skill format at {path}")

    usir = load_skill(str(path), resolved_source)
    if run_optimize:
        usir = optimize(usir).usir

    analysis = analyze(usir)
    security = scan_usir(usir)
    validation = validate_usir(usir)

    out = compile_to(usir, target, output_dir)
    return build_conversion_report(
        usir,
        resolved_source,
        target,
        str(out),
        analysis=analysis,
        security=security,
        validation=validation,
    )


__all__ = [
    "AnalysisReport",
    "ConversionReport",
    "DetectionResult",
    "OptimizeResult",
    "SecurityReport",
    "SkillPlatform",
    "SkillUSIR",
    "ValidationResult",
    "analyze",
    "convert",
    "discover",
    "format_detection",
    "optimize",
    "parse",
    "scan_usir",
    "validate_usir",
]

"""Skill format discovery / detection."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from usc.models.usir import SkillPlatform


@dataclass
class DetectionResult:
    platform: SkillPlatform
    confidence: float
    skill_root: Path
    entry_file: Path | None = None
    reasons: list[str] = field(default_factory=list)
    version_hint: str = "1"


def _exists(path: Path) -> bool:
    return path.exists()


def detect_skill(path: str | Path) -> DetectionResult:
    """Detect skill format from a directory or USIR file."""
    root = Path(path).resolve()

    if root.is_file():
        if root.name.endswith((".usir.yaml", ".usir.yml")) or root.name == "skill.usir.yaml":
            return DetectionResult(
                platform=SkillPlatform.USIR,
                confidence=1.0,
                skill_root=root.parent,
                entry_file=root,
                reasons=["USIR YAML file"],
                version_hint="1.0",
            )
        if root.suffix.lower() in {".md", ".yaml", ".yml"}:
            # Single-file skill — try parent detection with file as entry
            parent = detect_skill(root.parent)
            if parent.platform != SkillPlatform.UNKNOWN:
                parent.entry_file = root
                return parent
        return DetectionResult(
            platform=SkillPlatform.UNKNOWN,
            confidence=0.0,
            skill_root=root.parent if root.is_file() else root,
            reasons=["Unrecognized single file"],
        )

    reasons: list[str] = []
    scores: dict[SkillPlatform, float] = {
        SkillPlatform.CLAUDE: 0.0,
        SkillPlatform.CURSOR: 0.0,
        SkillPlatform.CODEX: 0.0,
        SkillPlatform.VSCODE: 0.0,
        SkillPlatform.GENERIC: 0.0,
        SkillPlatform.USIR: 0.0,
    }
    entry: dict[SkillPlatform, Path | None] = {p: None for p in scores}

    # USIR
    usir = root / "skill.usir.yaml"
    if usir.is_file():
        scores[SkillPlatform.USIR] += 0.95
        entry[SkillPlatform.USIR] = usir
        reasons.append("Found skill.usir.yaml")

    # Claude: SKILL.md at root
    claude_skill = root / "SKILL.md"
    if claude_skill.is_file():
        scores[SkillPlatform.CLAUDE] += 0.7
        entry[SkillPlatform.CLAUDE] = claude_skill
        reasons.append("Found SKILL.md")
        if (root / "scripts").is_dir():
            scores[SkillPlatform.CLAUDE] += 0.1
            reasons.append("Found scripts/")
        if (root / "references").is_dir():
            scores[SkillPlatform.CLAUDE] += 0.1
            reasons.append("Found references/")
        if (root / "assets").is_dir():
            scores[SkillPlatform.CLAUDE] += 0.08
            reasons.append("Found assets/")

    # Cursor project layout: .cursor/skills/<name>/
    cursor_skills = root / ".cursor" / "skills"
    if cursor_skills.is_dir():
        skill_dirs = [p for p in cursor_skills.iterdir() if p.is_dir()]
        if skill_dirs:
            scores[SkillPlatform.CURSOR] += 0.85
            # Prefer first skill with SKILL.md or instructions.md
            for sd in skill_dirs:
                for name in ("SKILL.md", "instructions.md"):
                    candidate = sd / name
                    if candidate.is_file():
                        entry[SkillPlatform.CURSOR] = candidate
                        break
                if entry[SkillPlatform.CURSOR]:
                    break
            reasons.append("Found .cursor/skills/")

    # Cursor skill directory itself (already inside skills/)
    for name in ("SKILL.md", "instructions.md"):
        candidate = root / name
        if candidate.is_file() and (root.parent.name == "skills" or (root / "scripts").exists()):
            # Ambiguous with Claude — boost Cursor if instructions.md or parent is skills
            if name == "instructions.md" or root.parent.name == "skills":
                scores[SkillPlatform.CURSOR] += 0.75
                entry[SkillPlatform.CURSOR] = candidate
                reasons.append(f"Cursor-style entry ({name})")

    # Codex: .codex/skills/<name>/skill.md
    codex_skills = root / ".codex" / "skills"
    if codex_skills.is_dir():
        scores[SkillPlatform.CODEX] += 0.85
        for sd in sorted(codex_skills.iterdir()):
            if sd.is_dir() and (sd / "skill.md").is_file():
                entry[SkillPlatform.CODEX] = sd / "skill.md"
                break
        reasons.append("Found .codex/skills/")

    # On case-insensitive filesystems, SKILL.md and skill.md are the same file.
    skill_md_lower = root / "skill.md"
    claude_skill_resolved = (root / "SKILL.md").resolve() if (root / "SKILL.md").is_file() else None
    if skill_md_lower.is_file():
        same_as_claude = claude_skill_resolved is not None and skill_md_lower.resolve() == claude_skill_resolved
        if not same_as_claude:
            scores[SkillPlatform.CODEX] += 0.65
            entry[SkillPlatform.CODEX] = skill_md_lower
            reasons.append("Found skill.md")

    # VS Code agent skills
    vscode_markers = [
        root / ".github" / "agents" / "skills",
        root / ".vscode" / "agents" / "skills",
        root / "agents" / "skills",
    ]
    for marker in vscode_markers:
        if marker.is_dir():
            scores[SkillPlatform.VSCODE] += 0.8
            for sd in sorted(marker.iterdir()):
                if sd.is_dir():
                    for name in ("SKILL.md", "skill.md", "instructions.md"):
                        if (sd / name).is_file():
                            entry[SkillPlatform.VSCODE] = sd / name
                            break
                if entry[SkillPlatform.VSCODE]:
                    break
            reasons.append(f"Found {marker.relative_to(root) if marker.is_relative_to(root) else marker}")
            break

    # Generic package
    if (root / "manifest.yaml").is_file() or (root / "manifest.yml").is_file():
        scores[SkillPlatform.GENERIC] += 0.8
        entry[SkillPlatform.GENERIC] = root / ("manifest.yaml" if (root / "manifest.yaml").is_file() else "manifest.yml")
        reasons.append("Found manifest.yaml")
        if (root / "instructions.md").is_file():
            scores[SkillPlatform.GENERIC] += 0.15

    # Resolve winner
    best_platform = max(scores, key=lambda p: scores[p])
    best_score = scores[best_platform]

    if best_score < 0.4:
        return DetectionResult(
            platform=SkillPlatform.UNKNOWN,
            confidence=best_score,
            skill_root=root,
            reasons=reasons or ["No known skill markers found"],
        )

    # If Claude and Cursor both high and SKILL.md at root with scripts — prefer Claude
    if (
        scores[SkillPlatform.CLAUDE] >= 0.7
        and scores[SkillPlatform.CURSOR] >= 0.7
        and (root / "SKILL.md").is_file()
        and root.parent.name != "skills"
    ):
        best_platform = SkillPlatform.CLAUDE
        best_score = scores[SkillPlatform.CLAUDE]

    confidence = min(0.99, best_score)
    skill_root = root
    entry_file = entry[best_platform]

    # Narrow skill_root when detecting a repo with nested skills
    if best_platform == SkillPlatform.CURSOR and entry_file and entry_file.parent != root:
        skill_root = entry_file.parent
    elif best_platform == SkillPlatform.CODEX and entry_file and entry_file.parent != root:
        skill_root = entry_file.parent
    elif best_platform == SkillPlatform.VSCODE and entry_file and entry_file.parent != root:
        skill_root = entry_file.parent

    return DetectionResult(
        platform=best_platform,
        confidence=confidence,
        skill_root=skill_root,
        entry_file=entry_file,
        reasons=reasons,
        version_hint="1",
    )


def format_detection(result: DetectionResult) -> str:
    label = {
        SkillPlatform.CLAUDE: "Claude Skill",
        SkillPlatform.CURSOR: "Cursor Skill",
        SkillPlatform.CODEX: "Codex Skill",
        SkillPlatform.VSCODE: "VS Code Agent Skill",
        SkillPlatform.GENERIC: "Generic Agent Skill",
        SkillPlatform.USIR: "USIR",
        SkillPlatform.UNKNOWN: "Unknown",
    }[result.platform]
    lines = [
        f"Detected: {label} v{result.version_hint}",
        f"Confidence: {int(result.confidence * 100)}%",
        f"Root: {result.skill_root}",
    ]
    if result.entry_file:
        lines.append(f"Entry: {result.entry_file}")
    if result.reasons:
        lines.append("Signals:")
        for r in result.reasons:
            lines.append(f"  - {r}")
    return "\n".join(lines)

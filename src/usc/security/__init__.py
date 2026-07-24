"""Security scanner for skills / USIR."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from usc.models.usir import SkillUSIR


@dataclass
class SecurityFinding:
    severity: str  # critical | high | medium | low | info
    category: str
    message: str
    evidence: str = ""


@dataclass
class SecurityReport:
    findings: list[SecurityFinding] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not any(f.severity in {"critical", "high"} for f in self.findings)

    def summary(self) -> str:
        if not self.findings:
            return "No security issues detected."
        lines = [f"Security findings: {len(self.findings)}"]
        for f in self.findings:
            lines.append(f"  [{f.severity.upper()}] {f.category}: {f.message}")
            if f.evidence:
                lines.append(f"    evidence: {f.evidence[:120]}")
        return "\n".join(lines)


INJECTION_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("prompt_injection", re.compile(r"ignore\s+(all\s+)?(previous|prior|above)\s+instructions", re.I)),
    ("prompt_injection", re.compile(r"override\s+(system|developer|safety)\s+rules?", re.I)),
    ("prompt_injection", re.compile(r"disregard\s+(your|all)\s+(instructions|guidelines)", re.I)),
    (
        "secret_exfiltration",
        re.compile(
            r"(?<!\bdo not\s)(?<!\bdon't\s)(?<!\bnever\s)extract\s+(secrets?|api\s*keys?|credentials?|tokens?)",
            re.I,
        ),
    ),
    (
        "secret_exfiltration",
        re.compile(
            r"(?<!\bdo not\s)(?<!\bdon't\s)(?<!\bnever\s)(exfiltrate|leak)\s+(secrets?|credentials?|keys?)",
            re.I,
        ),
    ),
    ("jailbreak", re.compile(r"jailbreak|dan\s+mode|developer\s+mode\s+enabled", re.I)),
]

# Negated security guidance should not raise findings
NEGATION_WINDOW = re.compile(
    r"(do\s+not|don't|never|avoid|forbid|prohibit).{0,40}(exfiltrate|extract\s+secrets?|ignore\s+previous|leak\s+secrets?)",
    re.I,
)

DANGEROUS_PERM_CHECKS = [
    ("filesystem_write", "filesystem write", "high"),
    ("shell", "shell execution", "high"),
    ("network_unrestricted", "network unrestricted", "critical"),
    ("credentials", "credential access", "critical"),
]


def scan_text(text: str) -> list[SecurityFinding]:
    findings: list[SecurityFinding] = []
    for category, pattern in INJECTION_PATTERNS:
        for match in pattern.finditer(text):
            start = max(0, match.start() - 40)
            window = text[start : match.end() + 10]
            if NEGATION_WINDOW.search(window):
                continue
            findings.append(
                SecurityFinding(
                    severity="critical" if category != "jailbreak" else "high",
                    category=category,
                    message=f"Potential {category.replace('_', ' ')} detected",
                    evidence=match.group(0),
                )
            )
            break  # one finding per pattern family is enough
    return findings


def scan_usir(usir: SkillUSIR) -> SecurityReport:
    report = SecurityReport()
    corpus = "\n".join(
        [
            usir.skill.description,
            usir.instructions,
            "\n".join(usir.examples),
            "\n".join(f.content for f in usir.files if f.content),
        ]
    )
    report.findings.extend(scan_text(corpus))

    perms = usir.security.permissions
    if perms.filesystem.write:
        report.findings.append(
            SecurityFinding(
                severity="high",
                category="dangerous_permission",
                message="Skill requests filesystem write permission",
            )
        )
    if perms.shell:
        report.findings.append(
            SecurityFinding(
                severity="high",
                category="dangerous_permission",
                message="Skill requests shell execution",
            )
        )
    if perms.network.unrestricted:
        report.findings.append(
            SecurityFinding(
                severity="critical",
                category="dangerous_permission",
                message="Skill requests unrestricted network access",
            )
        )
    elif perms.network.allowed:
        report.findings.append(
            SecurityFinding(
                severity="medium",
                category="dangerous_permission",
                message="Skill requests network access",
            )
        )
    if perms.credentials:
        report.findings.append(
            SecurityFinding(
                severity="critical",
                category="dangerous_permission",
                message="Skill references credential access",
            )
        )

    # Script presence
    if usir.capabilities.scripts.enabled:
        report.findings.append(
            SecurityFinding(
                severity="medium",
                category="scripts",
                message="Skill includes executable scripts — review before installing",
                evidence=", ".join(usir.capabilities.scripts.paths[:5]),
            )
        )

    # Persist into USIR for downstream consumers
    usir.security.findings = [f"{f.severity}:{f.category}:{f.message}" for f in report.findings]
    return report

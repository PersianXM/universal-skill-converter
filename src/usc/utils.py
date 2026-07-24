"""Shared markdown / frontmatter utilities."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import yaml

FRONTMATTER_RE = re.compile(r"\A---\s*\n(.*?)\n---\s*\n?(.*)\Z", re.DOTALL)


def parse_frontmatter(text: str) -> tuple[dict[str, Any], str]:
    """Split YAML frontmatter from markdown body."""
    match = FRONTMATTER_RE.match(text)
    if not match:
        return {}, text
    raw_yaml, body = match.group(1), match.group(2)
    try:
        meta = yaml.safe_load(raw_yaml) or {}
        if not isinstance(meta, dict):
            meta = {}
    except yaml.YAMLError:
        meta = {}
    return meta, body.lstrip("\n")


def dump_frontmatter(meta: dict[str, Any], body: str) -> str:
    """Serialize frontmatter + body into a skill markdown file."""
    cleaned = {k: v for k, v in meta.items() if v is not None and v != ""}
    fm = yaml.safe_dump(cleaned, sort_keys=False, allow_unicode=True).strip()
    body = body.lstrip("\n")
    return f"---\n{fm}\n---\n\n{body}".rstrip() + "\n"


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def list_relative_files(root: Path, subdir: str) -> list[str]:
    base = root / subdir
    if not base.is_dir():
        return []
    files: list[str] = []
    for path in sorted(base.rglob("*")):
        if path.is_file():
            files.append(path.relative_to(root).as_posix())
    return files


def collect_text_files(root: Path, subdirs: list[str]) -> list[tuple[str, str]]:
    collected: list[tuple[str, str]] = []
    for sub in subdirs:
        base = root / sub
        if not base.is_dir():
            continue
        for path in sorted(base.rglob("*")):
            if not path.is_file():
                continue
            rel = path.relative_to(root).as_posix()
            try:
                collected.append((rel, path.read_text(encoding="utf-8")))
            except UnicodeDecodeError:
                continue
    return collected


def extract_triggers_from_description(description: str) -> list[str]:
    """Heuristic trigger extraction from 'Use when ...' style descriptions."""
    if not description:
        return []
    triggers: list[str] = []
    lower = description.lower()
    for marker in ("use when", "when the user", "use if", "triggers when"):
        idx = lower.find(marker)
        if idx >= 0:
            fragment = description[idx + len(marker) :].strip(" :.")
            # Split on common delimiters
            parts = re.split(r"[,;]| or | and |\.", fragment)
            for part in parts:
                cleaned = part.strip().strip('"').strip("'")
                if 3 <= len(cleaned) <= 80:
                    triggers.append(cleaned)
            break
    if not triggers and description:
        # Fall back to first sentence keywords
        first = description.split(".")[0].strip()
        if first:
            triggers.append(first[:80])
    # Dedupe preserving order
    seen: set[str] = set()
    unique: list[str] = []
    for t in triggers:
        key = t.lower()
        if key not in seen:
            seen.add(key)
            unique.append(t)
    return unique[:10]


def extract_workflow_steps(instructions: str) -> list[dict[str, str]]:
    """Pull numbered / headed steps from markdown instructions."""
    steps: list[dict[str, str]] = []
    # Prefer explicit Step N headings
    step_heading_re = re.compile(
        r"^#{2,4}\s+Step\s+(\d+)\s*[:.)-]?\s*(.+)$",
        re.MULTILINE | re.IGNORECASE,
    )
    numbered_re = re.compile(r"^(\d+)[.)]\s+(.+)$", re.MULTILINE)

    for match in step_heading_re.finditer(instructions):
        title = match.group(2).strip()
        step_id = re.sub(r"[^a-z0-9]+", "_", title.lower()).strip("_")[:48] or f"step_{match.group(1)}"
        steps.append({"id": step_id, "action": "instruction", "description": title})

    if len(steps) < 2:
        steps = []
        for match in numbered_re.finditer(instructions):
            title = match.group(2).strip()
            if len(title) < 3:
                continue
            step_id = re.sub(r"[^a-z0-9]+", "_", title.lower()).strip("_")[:48] or f"step_{match.group(1)}"
            steps.append({"id": step_id, "action": "instruction", "description": title})

    return steps[:30]


def extract_examples(instructions: str) -> list[str]:
    """Extract example blocks under Examples headings or fenced example sections."""
    examples: list[str] = []
    section = re.search(
        r"^#{1,2}\s+Examples?\s*$([\s\S]*?)(?=^#{1,2}\s+\S|\Z)",
        instructions,
        re.MULTILINE | re.IGNORECASE,
    )
    if section:
        body = section.group(1).strip()
        chunks = re.split(r"(?=^###\s+)", body, flags=re.MULTILINE)
        for chunk in chunks:
            cleaned = chunk.strip()
            if cleaned:
                examples.append(cleaned)
    return examples[:20]


def infer_tools(text: str) -> list[str]:
    """Keyword-based tool capability inference."""
    lower = text.lower()
    mapping = {
        "web": ["web search", "browser", "http", "fetch url", "internet"],
        "filesystem": ["read file", "write file", "filesystem", "path", "directory"],
        "shell": ["shell", "terminal", "bash", "powershell", "command line"],
        "git": ["git ", "commit", "pull request", "repository"],
        "browser": ["browser_navigate", "screenshot", "dom"],
        "mcp": ["mcp", "callmcptool"],
    }
    found: list[str] = []
    for tool, keywords in mapping.items():
        if any(k in lower for k in keywords):
            found.append(tool)
    return found


def infer_security_from_text(text: str) -> dict[str, Any]:
    lower = text.lower()
    # Only treat credential *access/use* as a permission signal, not mere mentions in security guidance.
    credential_hit = any(
        k in lower
        for k in (
            "read credentials",
            "access credentials",
            "use api key",
            "load api key",
            "read .env",
            "access secrets",
            "steal password",
        )
    )
    return {
        "filesystem_write": any(
            k in lower for k in ("write file", "create file", "overwrite", "delete file", "filesystem write")
        ),
        "shell": any(k in lower for k in ("shell", "subprocess", "os.system", "bash -c", "powershell")),
        "network": any(k in lower for k in ("network", "http", "fetch", "api request", "web search", "web research")),
        "credentials": credential_hit,
    }

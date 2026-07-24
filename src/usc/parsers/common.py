"""Shared helpers to build USIR from markdown skill files."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from usc.models.usir import (
    Activation,
    Capabilities,
    FilesystemPermissions,
    NetworkPermissions,
    Permissions,
    Purpose,
    ResourceFile,
    Resources,
    ScriptsCapability,
    Security,
    SkillMeta,
    SkillPlatform,
    SkillUSIR,
    ToolCapability,
    WorkflowStep,
)
from usc.utils import (
    collect_text_files,
    extract_examples,
    extract_triggers_from_description,
    extract_workflow_steps,
    infer_security_from_text,
    infer_tools,
    list_relative_files,
    parse_frontmatter,
    read_text,
)


def build_from_markdown(
    *,
    root: Path,
    entry: Path,
    platform: SkillPlatform,
    name_fallback: str | None = None,
    resource_dirs: list[str] | None = None,
) -> SkillUSIR:
    resource_dirs = resource_dirs or ["scripts", "references", "assets"]
    text = read_text(entry)
    meta, body = parse_frontmatter(text)

    name = str(meta.get("name") or name_fallback or root.name)
    description = str(meta.get("description") or "")
    version = str(meta.get("version") or "1.0.0")

    triggers = extract_triggers_from_description(description)
    if isinstance(meta.get("triggers"), list):
        triggers = [str(t) for t in meta["triggers"]] + triggers

    workflow_raw = extract_workflow_steps(body)
    workflow = [WorkflowStep(**s) for s in workflow_raw]

    examples = extract_examples(body)
    tools = [ToolCapability(name=t) for t in infer_tools(body + "\n" + description)]

    script_paths = list_relative_files(root, "scripts")
    ref_paths = list_relative_files(root, "references")
    asset_paths = list_relative_files(root, "assets")
    # Also pick up loose reference.md / examples.md at root (Cursor style)
    for loose in ("reference.md", "references.md", "examples.md"):
        if (root / loose).is_file():
            ref_paths.append(loose)

    sec_flags = infer_security_from_text(body + "\n" + description)
    security = Security(
        permissions=Permissions(
            filesystem=FilesystemPermissions(read=True, write=bool(sec_flags["filesystem_write"])),
            network=NetworkPermissions(allowed=bool(sec_flags["network"]), unrestricted=False),
            shell=bool(sec_flags["shell"]),
            credentials=bool(sec_flags["credentials"]),
        )
    )

    files = [
        ResourceFile(relative_path=rel, content=content)
        for rel, content in collect_text_files(root, resource_dirs)
    ]
    # Include loose companion markdown files
    for loose in ("reference.md", "examples.md", "AGENTS.md"):
        loose_path = root / loose
        if loose_path.is_file() and not any(f.relative_path == loose for f in files):
            files.append(ResourceFile(relative_path=loose, content=read_text(loose_path)))

    extra = {k: v for k, v in meta.items() if k not in {"name", "description", "version", "author", "license", "triggers"}}

    return SkillUSIR(
        skill=SkillMeta(
            name=name,
            version=version,
            description=description,
            author=str(meta.get("author") or ""),
            license=str(meta.get("license") or ""),
            source_platform=platform,
            source_path=str(root),
            extra=extra,
        ),
        purpose=Purpose(
            summary=description,
            category=str(meta.get("category") or ""),
            domain=str(meta.get("domain") or ""),
        ),
        activation=Activation(triggers=triggers, description=description),
        instructions=body.strip(),
        workflow=workflow,
        examples=examples,
        capabilities=Capabilities(
            tools=tools,
            scripts=ScriptsCapability(enabled=bool(script_paths), paths=script_paths),
        ),
        resources=Resources(references=ref_paths, assets=asset_paths, examples=[]),
        security=security,
        files=files,
        raw_frontmatter=meta,
    )


def empty_usir(name: str, platform: SkillPlatform, root: Path) -> SkillUSIR:
    return SkillUSIR(
        skill=SkillMeta(name=name, source_platform=platform, source_path=str(root)),
    )

"""
USC Web — FastAPI surface over the Universal Skill Converter library.

THESIS: One convert desk — paste or drop a skill, pick a target, leave with a zip.
OWN-WORLD: Cool paper field, ink type (Figtree), charcoal action, hairline wells; no cards/dashboard.
STORY: User understands USC converts skills across agents; believes output is usable; downloads package.
FIRST VIEWPORT: Wordmark USC left-aligned, one sentence, then input well + target + Convert.
FORM: Desk converter / Operate / restrained; seed skipped (brief pinned: بسیار ساده و مینیمال).
"""

from __future__ import annotations

import base64
import io
import json
import tempfile
import zipfile
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles

from usc.analyzer import analyze
from usc.compilers import compile_to
from usc.discovery import detect_skill
from usc.models.usir import SkillPlatform
from usc.optimize import optimize
from usc.parsers import load_skill
from usc.report import build_conversion_report
from usc.security import scan_usir
from usc.utils import dump_frontmatter
from usc.validation import validate_usir

WEB_DIR = Path(__file__).resolve().parent
TEMPLATES = WEB_DIR / "templates"
STATIC = WEB_DIR / "static"

app = FastAPI(title="Universal Skill Converter", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-USC-Report", "Content-Disposition"],
)
app.mount("/static", StaticFiles(directory=str(STATIC)), name="static")

TARGETS = [
    SkillPlatform.CLAUDE,
    SkillPlatform.CURSOR,
    SkillPlatform.CODEX,
    SkillPlatform.VSCODE,
    SkillPlatform.GENERIC,
    SkillPlatform.USIR,
]


def _parse_platform(value: str | None) -> SkillPlatform | None:
    if not value or value.lower() in {"auto", "detect", ""}:
        return None
    try:
        return SkillPlatform(value.lower())
    except ValueError as exc:
        raise HTTPException(400, f"Unknown platform: {value}") from exc


def _write_pasted_skill(workdir: Path, content: str, skill_name: str = "pasted-skill") -> Path:
    """Treat pasted markdown as a minimal Claude-style skill package."""
    skill_dir = workdir / skill_name
    skill_dir.mkdir(parents=True, exist_ok=True)
    text = content.strip()
    if not text.startswith("---"):
        # Wrap bare instructions so parsers get a name/description
        text = dump_frontmatter(
            {
                "name": skill_name,
                "description": "Pasted skill. Use when converting via USC web.",
            },
            text,
        )
    (skill_dir / "SKILL.md").write_text(text, encoding="utf-8")
    return skill_dir


def _extract_zip(upload: UploadFile, workdir: Path) -> Path:
    raw = upload.file.read()
    if not raw:
        raise HTTPException(400, "Empty zip upload")
    zpath = workdir / "upload.zip"
    zpath.write_bytes(raw)
    dest = workdir / "unzipped"
    dest.mkdir()
    with zipfile.ZipFile(io.BytesIO(raw)) as zf:
        zf.extractall(dest)
    # If zip contains a single top-level folder, use it
    children = [p for p in dest.iterdir() if p.name != "__MACOSX"]
    if len(children) == 1 and children[0].is_dir():
        return children[0]
    return dest


def _zip_directory(path: Path) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        if path.is_file():
            zf.write(path, path.name)
        else:
            for file in sorted(path.rglob("*")):
                if file.is_file():
                    zf.write(file, file.relative_to(path).as_posix())
    return buf.getvalue()


def _run_convert(
    source_path: Path,
    *,
    source: SkillPlatform | None,
    target: SkillPlatform,
    do_optimize: bool,
    out_dir: Path,
) -> dict:
    detection = detect_skill(source_path)
    resolved = source or detection.platform
    if resolved == SkillPlatform.UNKNOWN:
        raise HTTPException(400, "Could not detect skill format. Paste a SKILL.md or upload a skill zip.")

    usir = load_skill(str(source_path), resolved)
    if do_optimize:
        usir = optimize(usir).usir

    analysis = analyze(usir)
    security = scan_usir(usir)
    validation = validate_usir(usir)
    compiled = compile_to(usir, target, out_dir)
    report = build_conversion_report(
        usir,
        resolved,
        target,
        str(compiled),
        analysis=analysis,
        security=security,
        validation=validation,
    )

    package_bytes = _zip_directory(compiled)
    return {
        "report": {
            "skill": report.skill_name,
            "source": report.source.value,
            "target": report.target.value,
            "compatibility": report.compatibility,
            "warnings": report.warnings,
            "tests": report.tests,
            "quality": analysis.quality_score,
            "security": [
                {"severity": f.severity, "category": f.category, "message": f.message}
                for f in (security.findings if security else [])
            ],
            "validation_ok": validation.valid,
            "detection_confidence": int(detection.confidence * 100),
        },
        "filename": f"{usir.skill.name}-{target.value}.zip",
        "package": package_bytes,
    }


@app.get("/", response_class=HTMLResponse)
def index() -> HTMLResponse:
    html = (TEMPLATES / "index.html").read_text(encoding="utf-8")
    return HTMLResponse(html)


@app.get("/api/targets")
def list_targets() -> dict:
    return {
        "targets": [
            {"id": p.value, "label": p.value.replace("vscode", "VS Code").title() if p != SkillPlatform.VSCODE else "VS Code"}
            for p in TARGETS
        ]
    }


@app.post("/api/convert")
async def convert_api(
    target: str = Form(...),
    source: str = Form("auto"),
    optimize_flag: str = Form("false"),
    content: str = Form(""),
    file: UploadFile | None = File(None),
):
    target_platform = _parse_platform(target)
    if target_platform is None or target_platform not in TARGETS:
        raise HTTPException(400, "Choose a target platform")
    source_platform = _parse_platform(source)
    do_optimize = optimize_flag.lower() in {"1", "true", "yes", "on"}

    with tempfile.TemporaryDirectory(prefix="usc-web-") as tmp:
        workdir = Path(tmp)
        if file is not None and file.filename:
            name = file.filename.lower()
            if name.endswith(".zip"):
                source_path = _extract_zip(file, workdir)
            elif name.endswith(".md") or name.endswith(".yaml") or name.endswith(".yml"):
                text = (await file.read()).decode("utf-8", errors="replace")
                source_path = _write_pasted_skill(workdir, text, Path(file.filename).stem)
            else:
                raise HTTPException(400, "Upload a .zip skill folder or a .md skill file")
        elif content.strip():
            source_path = _write_pasted_skill(workdir, content)
        else:
            raise HTTPException(400, "Paste SKILL.md content or upload a skill zip")

        out_dir = workdir / "out"
        out_dir.mkdir()
        result = _run_convert(
            source_path,
            source=source_platform,
            target=target_platform,
            do_optimize=do_optimize,
            out_dir=out_dir,
        )

        headers = {
            "Content-Disposition": f'attachment; filename="{result["filename"]}"',
            "X-USC-Report": base64.b64encode(
                json.dumps(result["report"], ensure_ascii=True).encode("utf-8")
            ).decode("ascii"),
        }
        return StreamingResponse(
            io.BytesIO(result["package"]),
            media_type="application/zip",
            headers=headers,
        )


@app.post("/api/analyze")
async def analyze_api(
    source: str = Form("auto"),
    content: str = Form(""),
    file: UploadFile | None = File(None),
):
    source_platform = _parse_platform(source)
    with tempfile.TemporaryDirectory(prefix="usc-analyze-") as tmp:
        workdir = Path(tmp)
        if file is not None and file.filename and file.filename.lower().endswith(".zip"):
            source_path = _extract_zip(file, workdir)
        elif content.strip():
            source_path = _write_pasted_skill(workdir, content)
        elif file is not None and file.filename:
            text = (await file.read()).decode("utf-8", errors="replace")
            source_path = _write_pasted_skill(workdir, text, Path(file.filename).stem)
        else:
            raise HTTPException(400, "Paste content or upload a skill")

        detection = detect_skill(source_path)
        resolved = source_platform or detection.platform
        if resolved == SkillPlatform.UNKNOWN:
            raise HTTPException(400, "Could not detect skill format")
        usir = load_skill(str(source_path), resolved)
        analysis = analyze(usir)
        return {
            "detection": {
                "platform": detection.platform.value,
                "confidence": int(detection.confidence * 100),
            },
            "quality": analysis.quality_score,
            "issues": [{"code": i.code, "message": i.message, "severity": i.severity} for i in analysis.issues],
            "security": [
                {"severity": f.severity, "category": f.category, "message": f.message}
                for f in (analysis.security.findings if analysis.security else [])
            ],
            "stats": analysis.stats,
        }


def main() -> None:
    import uvicorn

    uvicorn.run("usc.web.app:app", host="127.0.0.1", port=8787, reload=True)


if __name__ == "__main__":
    main()

"""USC command-line interface."""

from __future__ import annotations

from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.panel import Panel

from usc import __version__
from usc.analyzer import analyze
from usc.compilers import compile_to
from usc.discovery import detect_skill, format_detection
from usc.models.usir import SkillPlatform
from usc.optimize import optimize
from usc.parsers import load_skill
from usc.pipeline import convert as pipeline_convert
from usc.security import scan_usir
from usc.validation import validate_usir

app = typer.Typer(
    name="usc",
    help="Universal Skill Converter — convert AI agent skills across ecosystems.",
    add_completion=False,
    no_args_is_help=True,
)
# Force UTF-8 friendly output on Windows consoles that default to cp1252.
console = Console(force_terminal=True, emoji=False)


def _platform(value: str) -> SkillPlatform:
    try:
        return SkillPlatform(value.lower())
    except ValueError as exc:
        allowed = ", ".join(p.value for p in SkillPlatform if p != SkillPlatform.UNKNOWN)
        raise typer.BadParameter(f"Unknown platform '{value}'. Choose from: {allowed}") from exc


@app.callback(invoke_without_command=True)
def main(
    ctx: typer.Context,
    version: bool = typer.Option(False, "--version", "-V", help="Show version and exit."),
) -> None:
    if version:
        console.print(f"universal-skill-converter {__version__}")
        raise typer.Exit()
    if ctx.invoked_subcommand is None:
        console.print(ctx.get_help())
        raise typer.Exit()


@app.command("detect")
def detect_cmd(
    path: Path = typer.Argument(..., exists=True, help="Skill directory or file"),
) -> None:
    """Phase 1 — discover skill format."""
    result = detect_skill(path)
    console.print(Panel(format_detection(result), title="Discovery", border_style="cyan"))
    if result.platform == SkillPlatform.UNKNOWN:
        raise typer.Exit(code=1)


@app.command("analyze")
def analyze_cmd(
    path: Path = typer.Argument(..., exists=True, help="Skill directory or file"),
    source: Optional[str] = typer.Option(None, "--from", "-f", help="Force source platform"),
) -> None:
    """Analyze skill quality and security."""
    platform = _platform(source) if source else None
    usir = load_skill(str(path), platform)
    report = analyze(usir)
    console.print(Panel(report.summary(), title="Analyze", border_style="green"))


@app.command("validate")
def validate_cmd(
    path: Path = typer.Argument(..., exists=True, help="Skill directory or USIR file"),
    source: Optional[str] = typer.Option(None, "--from", "-f", help="Force source platform"),
) -> None:
    """Validate skill structure / USIR."""
    platform = _platform(source) if source else None
    usir = load_skill(str(path), platform)
    result = validate_usir(usir)
    console.print(Panel(result.summary(), title="Validate", border_style="yellow"))
    if not result.valid:
        raise typer.Exit(code=1)


@app.command("optimize")
def optimize_cmd(
    path: Path = typer.Argument(..., exists=True, help="Skill directory or file"),
    source: Optional[str] = typer.Option(None, "--from", "-f", help="Force source platform"),
    output: Path = typer.Option(Path("./optimized.usir.yaml"), "--output", "-o", help="Write optimized USIR"),
    write_source: bool = typer.Option(
        False, "--in-place", help="Also rewrite as Claude SKILL package beside output"
    ),
) -> None:
    """Deterministically optimize a skill (dedupe, triggers, examples stub)."""
    platform = _platform(source) if source else None
    usir = load_skill(str(path), platform)
    result = optimize(usir)
    result.usir.save(output)
    console.print(Panel(result.summary() + f"\n\nWrote: {output}", title="Optimize", border_style="magenta"))
    if write_source:
        out_dir = output.parent / "optimized-skill"
        compile_to(result.usir, SkillPlatform.CLAUDE, out_dir)
        console.print(f"Also wrote Claude package under {out_dir}")


@app.command("convert")
def convert_cmd(
    path: Path = typer.Argument(..., exists=True, help="Source skill path"),
    source: Optional[str] = typer.Option(None, "--from", "-f", help="Source platform (auto-detect if omitted)"),
    target: str = typer.Option(..., "--to", "-t", help="Target platform"),
    output: Path = typer.Option(Path("./converted"), "--output", "-o", help="Output directory"),
    optimize_first: bool = typer.Option(False, "--optimize", help="Run optimizer before compile"),
) -> None:
    """Convert a skill from one ecosystem to another via USIR."""
    report = pipeline_convert(
        path,
        source=source,
        target=target,
        output_dir=output,
        run_optimize=optimize_first,
    )
    console.print(Panel(report.summary(), title="Conversion Report", border_style="cyan"))
    if report.security and report.security.findings:
        console.print(Panel(report.security.summary(), title="Security", border_style="red"))


@app.command("compile")
def compile_cmd(
    input_path: Path = typer.Argument(..., exists=True, help="skill.usir.yaml or skill directory"),
    target: str = typer.Option(..., "--target", "-t", help="Target platform"),
    output: Path = typer.Option(Path("./compiled"), "--output", "-o", help="Output directory"),
) -> None:
    """Compile USIR (or any skill, parsed first) to a target format."""
    detection = detect_skill(input_path)
    platform = detection.platform if detection.platform != SkillPlatform.UNKNOWN else SkillPlatform.USIR
    usir = load_skill(str(input_path), platform)
    out = compile_to(usir, _platform(target), output)
    console.print(f"Compiled → {out}")


@app.command("security")
def security_cmd(
    path: Path = typer.Argument(..., exists=True, help="Skill directory or file"),
) -> None:
    """Run security scanner only."""
    usir = load_skill(str(path))
    report = scan_usir(usir)
    console.print(Panel(report.summary(), title="Security Scan", border_style="red"))
    if not report.ok:
        raise typer.Exit(code=2)


@app.command("web")
def web_cmd(
    host: str = typer.Option("127.0.0.1", help="Bind host"),
    port: int = typer.Option(8787, help="Bind port"),
    reload: bool = typer.Option(False, help="Auto-reload on code changes"),
) -> None:
    """Open the minimal web UI (no CLI typing required)."""
    try:
        import uvicorn
    except ImportError as exc:
        console.print("Install web extras first: pip install -e \".[web]\"")
        raise typer.Exit(code=1) from exc
    console.print(f"USC web → http://{host}:{port}")
    uvicorn.run("usc.web.app:app", host=host, port=port, reload=reload)


@app.command("to-usir")
def to_usir_cmd(
    path: Path = typer.Argument(..., exists=True, help="Source skill"),
    output: Path = typer.Option(Path("./skill.usir.yaml"), "--output", "-o"),
    source: Optional[str] = typer.Option(None, "--from", "-f"),
) -> None:
    """Parse a skill and emit skill.usir.yaml."""
    platform = _platform(source) if source else None
    usir = load_skill(str(path), platform)
    usir.save(output)
    console.print(f"Wrote USIR → {output}")


if __name__ == "__main__":
    app()

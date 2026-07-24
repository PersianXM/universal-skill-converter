# Universal Skill Converter (USC)

Platform-independent conversion engine for AI Agent Skills.

```
SOURCE SKILL → Parser → USIR → Compiler → Claude | Cursor | Codex | VS Code | Generic
```

## Install

```bash
pip install -e ".[dev]"
```

## Web app

```bash
pip install -e ".[web]"
usc web
# or: usc-web
# → http://127.0.0.1:8787
```

Paste a `SKILL.md`, or drop a skill `.zip`, choose a target, convert, download.

# Analyze quality + security
usc analyze examples/sample-claude-skill

# Convert Claude → Cursor
usc convert --to cursor examples/sample-claude-skill -o ./out

# Convert with explicit platforms
usc convert --from claude --to codex examples/sample-claude-skill -o ./out

# Emit intermediate representation
usc to-usir examples/sample-claude-skill -o skill.usir.yaml

# Compile USIR to a target
usc compile skill.usir.yaml --target cursor -o ./compiled

# Validate / optimize / security
usc validate examples/sample-claude-skill
usc optimize examples/sample-claude-skill -o optimized.usir.yaml
usc security examples/sample-claude-skill
```

## Supported platforms (v1.0)

| Platform | Detect | Parse | Compile |
|----------|--------|-------|---------|
| Claude (`SKILL.md`) | ✓ | ✓ | ✓ |
| Cursor (`.cursor/skills/`) | ✓ | ✓ | ✓ |
| Codex (`.codex/skills/`) | ✓ | ✓ | ✓ |
| VS Code Agent Skills | ✓ | ✓ | ✓ |
| Generic (`manifest.yaml`) | ✓ | ✓ | ✓ |
| USIR (`skill.usir.yaml`) | ✓ | ✓ | ✓ |

## Architecture

- **Discovery** — detect skill format and confidence
- **Parsers** — extract metadata, instructions, resources into **USIR**
- **Validation / Analyzer** — structural checks + quality score
- **Security scanner** — dangerous permissions + injection patterns
- **Optimizer** — deterministic cleanup (triggers, dedupe, example stubs)
- **Compilers** — emit target ecosystem layouts
- **Conversion report** — compatibility %, warnings, test checklist

## USIR

Intermediate format: `skill.usir.yaml` (Pydantic model `SkillUSIR`).

Preserves purpose, activation triggers, workflow, tools, scripts, references, assets, and security constraints without depending on any vendor markdown dialect.

## Development

```bash
pip install -e ".[dev]"
pytest -q
```

## Success criteria (v1.0)

- Read standard Claude skills
- Extract structure into USIR
- Convert to Cursor / Codex / Claude / VS Code / generic packages
- Score skill quality
- Report security issues
- Produce usable output packages

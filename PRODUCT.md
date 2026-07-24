# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

Developers and agent builders who already have a skill in one ecosystem (Claude, Cursor, Codex, VS Code) and need it in another — without opening a terminal.

## Product Purpose

Universal Skill Converter (USC) turns an uploaded or pasted agent skill into a downloadable package for a chosen target platform, preserving intent, workflow, metadata, and constraints via USIR.

Success: the user pastes or drops a skill, picks a target, and leaves with a usable package plus a short conversion report — no CLI.

## Positioning

A platform-independent conversion engine (USIR in the middle), not a skill marketplace and not a prompt rewriter. Conversion and fidelity are the product; chat is not.

## Operating Context

Single-session browser task at a desk. Input is a skill directory (zip) or `SKILL.md` text. Output is a zip of the target layout. Optional quality/security notes appear beside the download.

## Capabilities and Constraints

- Convert between Claude, Cursor, Codex, VS Code, and generic agent skill packages
- Auto-detect source when possible
- Show compatibility / validation / security summary
- No account, no cloud skill store in v1
- Backend reuses the existing Python USC library
- **Assumed from brief:** primary interaction is paste-or-upload → choose target → download (not a multi-page dashboard)

## Brand Commitments

- Product name: **Universal Skill Converter** / **USC**
- Visual constraint from user: **very simple and minimal** — no marketing spectacle, no dashboard chrome
- Voice: direct, technical, short

## Evidence on Hand

- Working converter library under `src/usc/`
- Sample Claude skill: `examples/sample-claude-skill/`
- CLI already proven (`usc convert`, analyze, validate)

## Product Principles

1. The convert task is the entire product surface
2. Prefer clarity over features on screen
3. Never invent capabilities the library does not have
4. Show problems (validation/security) without blocking download unless conversion fails
5. Progressive disclosure: report details collapse; primary action stays obvious

## Accessibility & Inclusion

Keyboard-operable form controls, visible focus, contrast ≥ WCAG AA for body text. No product-specific AT requirement beyond that.

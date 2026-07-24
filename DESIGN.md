# Design System

<!-- impeccable:design-schema 1 -->

## World

**Desk converter** — one quiet work surface. Light room, paper-white field, ink type, a single charcoal action. No dashboard, no cards-as-layout, no gradient theater.

Mode: **Operate**. Color strategy: **Restrained** (neutrals + one ink accent used only for the primary action and focus).

## Typography

- UI face: **Figtree** (Google Fonts) — one family for all UI; not a display pairing
- Scale (rem, fixed): 0.8125 / 0.9375 / 1.125 / 1.5 / 2
- Body measure for helper copy ≤ 65ch
- Skill / report code blocks: **IBM Plex Mono** (code only)

## Color

| Token | Value | Role |
|-------|-------|------|
| `--bg` | `#F6F5F2` | Page field (cool paper, not cream-terracotta) |
| `--surface` | `#FFFFFF` | Input well |
| `--ink` | `#141414` | Primary text |
| `--muted` | `#5C5A56` | Secondary text (≥4.5:1 on `--bg`) |
| `--line` | `#D9D6CF` | Hairlines |
| `--action` | `#1B1B1B` | Primary button |
| `--action-text` | `#FAFAF8` | On-action |
| `--focus` | `#2F6FED` | Focus ring only |
| `--warn` | `#8A5A00` | Warning text |
| `--danger` | `#9B1C1C` | Error text |
| `--ok` | `#1F6B3A` | Success text |

Light scene: daytime desk work → light UI (not dark-by-default).

## Layout

- Max width ~40rem centered
- First viewport = brand wordmark + one sentence + the convert form (input → target → action)
- Report appears below after convert; download is adjacent to the action result
- Mobile: single column, same order; tap targets ≥44px

## Components

- Textarea / file drop share one surface vocabulary (1px `--line`, 2px radius max)
- Native `<select>` and `<button>` restyled minimally — same corner and border language
- States: hover darken action 8%; focus 2px `--focus` ring; disabled 40% opacity; loading replaces label with “Converting…”
- Empty: placeholder teaches paste of `SKILL.md` or drop a zip

## Motion

- One moment: result panel fades/slides in 180ms ease-out when conversion completes
- No page-load choreography

## Refuse (this world)

- Purple gradients, glow, glass cards, stat strips, pill clusters
- Multi-column marketing hero
- Card grids of features
- Dark mode toggle in v1

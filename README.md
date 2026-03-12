# claude-context-dashboard

> A Claude Code skill that generates an interactive HTML dashboard showing your session's context health, token usage, cache efficiency, and tool breakdown — with AI-powered insights.

![Dashboard preview showing KPI cards, context fill chart, tool usage donut, and health zones](assets/preview.png)

## What it does

Point it at any Claude Code session file and get a self-contained HTML dashboard with:

- **KPI cards** — total turns, peak context %, cache hit rate, output tokens
- **Context fill over time** — hourly bar chart, color-coded green/yellow/red by pressure
- **Tool usage breakdown** — doughnut chart of all tools called (Bash, TodoWrite, WebSearch, etc.)
- **Token composition** — stacked bars showing cache read vs cache create vs input vs output per turn
- **Cache efficiency** — hit rate line chart over the session lifetime
- **Context health zones** — proportional bar + counts for Healthy / Moderate / High turns
- **AI insights** — 5 auto-generated, data-driven observations with specific numbers and actions
- **Turn-by-turn log** — sampled table with health badges and token breakdown
- **Filters** — time period (7d/3d/1d), view toggle (tokens vs %), model filter

## Install

### In Cowork (desktop app)
Click **"Copy to your skills"** on the `.skill` file card.

### In Claude Code (terminal)
```bash
cp claude-context-dashboard.skill ~/.claude/skills/
```

## Usage

Once installed, just ask naturally:

> *"Show me a dashboard of my Claude Code usage"*
> *"Am I running out of context? Show me the stats"*
> *"Build me a context health dashboard"*
> *"Which tools am I calling most?"*

Claude will auto-detect your session file, extract the data, and save a ready-to-open HTML file.

You can also run the scripts directly:

```bash
# Extract data from a session file
python3 scripts/extract_data.py \
  --jsonl ~/.claude/projects/<project>/<session-uuid>.jsonl \
  --output /tmp/session_data.json

# Generate the dashboard
python3 scripts/generate_dashboard.py \
  --data /tmp/session_data.json \
  --output ~/Desktop/dashboard.html
```

## Health thresholds

| Zone | Context Fill | Meaning |
|------|-------------|---------|
| 🟢 Healthy | 0–60% | Good headroom, no action needed |
| 🟡 Moderate | 60–80% | Consider `/compact` soon |
| 🔴 High | 80%+ | Run `/compact` now — quality may degrade |

**Tip:** The companion `context_guard.py` script can monitor your live session and alert you when to compact.

## Files

```
claude-context-dashboard/
├── SKILL.md                    # Skill definition and instructions
├── scripts/
│   ├── extract_data.py         # Parses .jsonl → structured JSON
│   └── generate_dashboard.py   # JSON → self-contained HTML dashboard
└── evals/
    └── evals.json              # Test cases (18/18 assertions passing)
```

## Companion tools

These were built alongside the skill and work great together:

| File | What it does |
|------|-------------|
| `context_guard.py` | Live context monitor — alerts at 60% / 75% thresholds |
| `utils.py` | Session toolkit: `token_summary()`, `inspect_dir()`, `tool_usage()`, `read_file()` |
| `docx_postprocess.py` | One-call DOCX OOXML repair (fixes recurring python-docx bugs) |

## Requirements

- Python 3.8+
- No pip installs needed — stdlib only for extraction; dashboard HTML loads Chart.js from CDN at view time

## About

Built by **Guhan Vaithialingam** / [For the Love of AI](https://fortheloveofai.com)
*bringing AI to you*

Part of the **RapiDSL** project — a unified declarative programming language with bi-directional AST engine and omni-runtime compiler. USPTO Patent Pending, filed March 10, 2026.

---

MIT License · Contributions welcome

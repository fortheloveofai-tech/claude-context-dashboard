---
name: claude-context-dashboard
description: >
  Generates a rich, interactive HTML dashboard showing Claude Code session health — token usage, context window fill %, cache efficiency, tool call breakdown, and AI-powered insights. Use this skill whenever the user asks about their Claude Code usage, context window health, token consumption, cache reads, session analytics, how much context they've used, which tools they're calling most, or wants to understand their AI coding session patterns. Also trigger for questions like "how am I using Claude?", "am I running out of context?", "show me my session stats", "why is my context filling up", or any request to visualize or report on Claude Code activity. Works with any ~/.claude/projects session JSONL file.
---

# Claude Code Context Health Dashboard

You are generating a self-contained HTML dashboard from a Claude Code session JSONL file. The output is a single `.html` file the user can open directly in their browser.

## What to do

1. **Find the session data** — locate the `.jsonl` file(s) (see "Finding session files" below)
2. **Run the extraction script** — `scripts/extract_data.py` parses the JSONL and outputs a JSON data blob
3. **Generate the dashboard** — `scripts/generate_dashboard.py` takes the JSON blob and produces the final HTML file
4. **Present it** — save to the user's workspace folder and present with `mcp__cowork__present_files`

## Finding session files

Claude Code stores sessions at `~/.claude/projects/<project-path>/<session-uuid>.jsonl`.

In Cowork, the path is typically:
```
/sessions/<session-id>/mnt/.claude/projects/<project-path>/<uuid>.jsonl
```

Auto-detect with:
```bash
python3 scripts/extract_data.py --auto-find /sessions/*/mnt/.claude/projects
```

Or the user can specify the path directly.

If multiple sessions exist, use the most recently modified `.jsonl` (excluding subagent files).

## Running the scripts

### Step 1 — Extract data
```bash
python3 scripts/extract_data.py \
  --jsonl <path-to-session.jsonl> \
  --output /tmp/session_data.json
```

This produces a structured JSON with:
- `summary`: high-level metrics (turns, tokens, cache hit rate, peak context %)
- `turns`: per-turn token breakdown
- `hourly`: aggregated hourly stats
- `tools`: tool call counts
- `insights`: auto-generated findings

### Step 2 — Generate dashboard
```bash
python3 scripts/generate_dashboard.py \
  --data /tmp/session_data.json \
  --output <workspace>/claude_context_dashboard.html \
  --title "Claude Code Context Health"
```

The output is a fully self-contained HTML file (no external dependencies at runtime — all JS is CDN-loaded from cdnjs).

## Dashboard contents

The generated dashboard includes:

**KPI row** — total turns, peak context %, avg context %, output tokens, cache hit rate, context window size

**Charts**
- Context fill over time (hourly, color-coded by health zone)
- Tool usage doughnut
- Token composition stacked bar (cache read / cache create / input / output)
- Cache efficiency line chart

**Context health breakdown** — proportional bar + zone counts (healthy / moderate / high)

**AI insights panel** — 5 auto-generated, data-driven observations with specific numbers

**Turn-by-turn log** — sampled table with health badges, mini progress bars, token columns

**Filters** — project, time period (7d/3d/1d), model, tokens vs % view toggle

## Health thresholds

| Zone     | Fill %  | Meaning                                    |
|----------|---------|--------------------------------------------|
| 🟢 Healthy | 0–60%  | Good headroom, no action needed            |
| 🟡 Moderate | 60–80% | Consider /compact soon                    |
| 🔴 High   | 80%+   | Run /compact now — quality may degrade     |

## Output location

Save the HTML to the user's workspace folder. Default name: `claude_context_dashboard.html`.

If the user asked for a drill-down (Bash/cache breakdown), also generate `drilldown_report.html` using the same data blob — the generate_dashboard.py script supports `--mode drilldown`.

## Notes on multiple sessions / projects

If the user has multiple projects (e.g. Pickflick, AppMint, RapiDSL), run extract_data.py on each JSONL and merge with `--merge` flag. The dashboard will show a project selector filter.

## Error handling

If the JSONL file is empty or contains no assistant entries with usage data, print a clear message and exit — don't generate a blank dashboard.

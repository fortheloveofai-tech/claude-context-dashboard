"""
extract_data.py — Claude Code Session Data Extractor
Part of the claude-context-dashboard skill.

Parses a Claude Code .jsonl session file and outputs structured JSON
ready for generate_dashboard.py.

Usage:
    python3 extract_data.py --jsonl <path> --output <out.json>
    python3 extract_data.py --auto-find <projects-dir> --output <out.json>
    python3 extract_data.py --merge file1.json file2.json --output merged.json
"""

import argparse
import json
import os
import pathlib
import re
import sys
from collections import defaultdict
from datetime import datetime, timezone
from typing import Optional

CONTEXT_WINDOW = 200_000


# ── JSONL parsing ────────────────────────────────────────────────────────

def find_latest_jsonl(projects_dir: str) -> Optional[pathlib.Path]:
    """Auto-detect the most recently modified session JSONL."""
    root = pathlib.Path(projects_dir)
    candidates = []
    for p in root.rglob("*.jsonl"):
        if p.parent.name == "subagents":
            continue
        if p.stat().st_size > 1000:          # skip tiny/empty files
            candidates.append(p)
    if not candidates:
        return None
    return max(candidates, key=lambda p: p.stat().st_mtime)


def parse_jsonl(path: pathlib.Path) -> list[dict]:
    lines = path.read_text(encoding="utf-8").strip().split("\n")
    entries = []
    for l in lines:
        try:
            entries.append(json.loads(l))
        except Exception:
            continue
    return entries


# ── Turn extraction ───────────────────────────────────────────────────────

def extract_turns(entries: list[dict]) -> list[dict]:
    turns = []
    for i, e in enumerate(entries):
        if e.get("type") != "assistant":
            continue
        msg = e.get("message", {})
        u = msg.get("usage", {})
        if not u:
            continue
        cr  = u.get("cache_read_input_tokens", 0)
        cc  = u.get("cache_creation_input_tokens", 0)
        inp = u.get("input_tokens", 0)
        out = u.get("output_tokens", 0)
        ctx = cr + cc + inp
        turns.append({
            "turn": len(turns) + 1,
            "ts":   e.get("timestamp", ""),
            "input": inp,
            "cache_create": cc,
            "cache_read":   cr,
            "output": out,
            "total_context": ctx,
            "context_pct": round(ctx / CONTEXT_WINDOW * 100, 1),
            "model": msg.get("model", "unknown"),
        })
    return turns


# ── Tool usage ────────────────────────────────────────────────────────────

def extract_tools(entries: list[dict]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for e in entries:
        if e.get("type") != "assistant":
            continue
        for item in e.get("message", {}).get("content", []):
            if isinstance(item, dict) and item.get("type") == "tool_use":
                name = item.get("name", "unknown")
                # Shorten MCP tool names for readability
                name = re.sub(r"^mcp__[^_]+__", "mcp:", name)
                counts[name] = counts.get(name, 0) + 1
    return dict(sorted(counts.items(), key=lambda x: -x[1]))


# ── Hourly aggregation ────────────────────────────────────────────────────

def aggregate_hourly(turns: list[dict]) -> list[dict]:
    hourly: dict[str, dict] = {}
    for t in turns:
        h = t["ts"][:13] if t["ts"] else "unknown"
        if h not in hourly:
            hourly[h] = {
                "hour": h, "calls": 0, "output_tokens": 0,
                "max_ctx": 0, "cache_read": 0, "cache_create": 0,
            }
        hourly[h]["calls"]         += 1
        hourly[h]["output_tokens"] += t["output"]
        hourly[h]["cache_read"]    += t["cache_read"]
        hourly[h]["cache_create"]  += t["cache_create"]
        if t["total_context"] > hourly[h]["max_ctx"]:
            hourly[h]["max_ctx"] = t["total_context"]
    return sorted(hourly.values(), key=lambda x: x["hour"])


# ── Summary ───────────────────────────────────────────────────────────────

def build_summary(turns: list[dict], session_id: str = "", project: str = "") -> dict:
    if not turns:
        return {}
    total_cr  = sum(t["cache_read"]   for t in turns)
    total_cc  = sum(t["cache_create"] for t in turns)
    total_out = sum(t["output"]       for t in turns)
    peak      = max(turns, key=lambda t: t["total_context"])
    avg_ctx   = sum(t["total_context"] for t in turns) // len(turns)
    hit_rate  = total_cr / (total_cr + total_cc) * 100 if (total_cr + total_cc) else 0
    return {
        "session_id":          session_id,
        "project":             project,
        "total_turns":         len(turns),
        "total_output_tokens": total_out,
        "total_cache_read":    total_cr,
        "total_cache_create":  total_cc,
        "cache_hit_rate":      round(hit_rate, 1),
        "peak_context_tokens": peak["total_context"],
        "peak_context_pct":    peak["context_pct"],
        "peak_context_turn":   peak["turn"],
        "avg_context":         avg_ctx,
        "avg_context_pct":     round(avg_ctx / CONTEXT_WINDOW * 100, 1),
        "context_window":      CONTEXT_WINDOW,
        "date_start":          turns[0]["ts"],
        "date_end":            turns[-1]["ts"],
    }


# ── Auto-insights ─────────────────────────────────────────────────────────

def generate_insights(summary: dict, tools: dict[str, int]) -> list[dict]:
    insights = []
    peak_pct = summary.get("peak_context_pct", 0)
    hit_rate = summary.get("cache_hit_rate", 0)
    avg_pct  = summary.get("avg_context_pct", 0)
    total_turns = summary.get("total_turns", 1)
    bash_count = tools.get("Bash", 0)
    top_tool = next(iter(tools), "N/A") if tools else "N/A"
    top_count = tools.get(top_tool, 0)

    # Context pressure
    if peak_pct >= 80:
        insights.append({
            "icon": "🔴", "level": "critical",
            "title": f"Peak context hit {peak_pct}% — compaction was overdue",
            "body": f"Context reached {peak_pct}% of the 200k window. Best practice is to run /compact at 60–70% to avoid quality degradation and excess cache reads.",
            "action": "Set a reminder to /compact when context crosses 60%.",
        })
    elif peak_pct >= 60:
        insights.append({
            "icon": "🟡", "level": "warning",
            "title": f"Peak at {peak_pct}% — approaching moderate pressure",
            "body": f"Context reached {peak_pct}%. Still manageable, but running /compact proactively would reduce cache reads per turn.",
            "action": "Consider /compact before large multi-file tasks.",
        })
    else:
        insights.append({
            "icon": "🟢", "level": "ok",
            "title": f"Context stayed healthy — peak {peak_pct}%",
            "body": "Excellent context management. Compact usage or short focused sessions kept the window well within bounds.",
            "action": "Keep it up — short, focused sessions are more efficient.",
        })

    # Cache efficiency
    if hit_rate >= 90:
        insights.append({
            "icon": "⚡", "level": "ok",
            "title": f"{hit_rate}% cache hit rate — highly efficient",
            "body": "Over 90% of context tokens were served from cache, minimising fresh computation costs. This is excellent.",
            "action": "No action needed — cache reuse is working well.",
        })
    else:
        insights.append({
            "icon": "⚡", "level": "warning",
            "title": f"Cache hit rate {hit_rate}% — room to improve",
            "body": "Lower hit rates indicate frequent cache invalidation, often caused by many small tool calls or context resets.",
            "action": "Batch tool calls where possible and avoid unnecessary session restarts.",
        })

    # Top tool
    if bash_count > 20:
        pct = round(bash_count / top_count * 100) if top_count else 0
        insights.append({
            "icon": "🔨", "level": "info",
            "title": f"Bash is your top tool ({bash_count} calls)",
            "body": "High Bash usage often means file-reads (cat), directory checks (ls), and build/validate loops that could be consolidated.",
            "action": "Replace cat calls with the Read tool; add self-reporting to build scripts to cut post-build ls calls.",
        })
    elif top_tool != "N/A":
        insights.append({
            "icon": "🔧", "level": "info",
            "title": f"Top tool: {top_tool} ({top_count} calls)",
            "body": f"{top_tool} dominated this session. Review whether any calls are redundant or can be batched.",
            "action": f"Audit {top_tool} usage for consolidation opportunities.",
        })

    # Avg context
    if avg_pct > 50:
        excess = round((avg_pct - 30) / 100 * CONTEXT_WINDOW)
        insights.append({
            "icon": "📊", "level": "warning",
            "title": f"Avg context {avg_pct}% per turn — working set is large",
            "body": f"Average of {summary.get('avg_context',0):,} tokens per turn. At 30% avg context you'd save ~{excess:,} tokens/turn in cache reads.",
            "action": "Break large tasks into focused sub-sessions with /compact between them.",
        })
    else:
        insights.append({
            "icon": "📊", "level": "ok",
            "title": f"Avg context {avg_pct}% per turn — efficient",
            "body": f"Low average context per turn means lean, focused sessions. Good signal.",
            "action": "Maintain this pattern.",
        })

    # Session length
    try:
        start = datetime.fromisoformat(summary["date_start"].replace("Z", "+00:00"))
        end   = datetime.fromisoformat(summary["date_end"].replace("Z", "+00:00"))
        hours = (end - start).total_seconds() / 3600
        tph   = round(total_turns / hours) if hours > 0 else total_turns
        insights.append({
            "icon": "🕐", "level": "info",
            "title": f"{total_turns} turns over {hours:.1f}h — {tph} turns/hour",
            "body": f"Session ran from {start.strftime('%b %d %H:%M')} to {end.strftime('%b %d %H:%M')}. High turn density ({tph}/hr) suggests active iterative work.",
            "action": "For sustained sessions, schedule /compact breaks every 30–45 turns.",
        })
    except Exception:
        pass

    return insights[:5]


# ── Merge mode ────────────────────────────────────────────────────────────

def merge_data_files(paths: list[str]) -> dict:
    """Merge multiple session data JSONs (for multi-project dashboard)."""
    merged = {"projects": [], "summary": {}, "turns": [], "hourly": [], "tools": {}, "insights": []}
    for p in paths:
        d = json.loads(pathlib.Path(p).read_text())
        merged["projects"].append(d.get("summary", {}).get("project", p))
        merged["turns"].extend(d.get("turns", []))
        for tool, cnt in d.get("tools", {}).items():
            merged["tools"][tool] = merged["tools"].get(tool, 0) + cnt
        merged["hourly"].extend(d.get("hourly", []))
    merged["summary"]["total_projects"] = len(paths)
    return merged


# ── Main ──────────────────────────────────────────────────────────────────

def main():
    ap = argparse.ArgumentParser(description="Extract Claude Code session data for dashboard")
    ap.add_argument("--jsonl",      help="Path to session .jsonl file")
    ap.add_argument("--auto-find",  help="Directory to search for latest .jsonl")
    ap.add_argument("--merge",      nargs="+", help="Merge multiple data JSON files")
    ap.add_argument("--output",     default="/tmp/session_data.json", help="Output JSON path")
    ap.add_argument("--project",    default="", help="Project name label")
    args = ap.parse_args()

    # Merge mode
    if args.merge:
        data = merge_data_files(args.merge)
        pathlib.Path(args.output).write_text(json.dumps(data, indent=2))
        print(f"✓ Merged {len(args.merge)} sessions → {args.output}")
        return

    # Find JSONL
    if args.jsonl:
        jsonl_path = pathlib.Path(args.jsonl)
    elif args.auto_find:
        jsonl_path = find_latest_jsonl(args.auto_find)
        if not jsonl_path:
            print(f"ERROR: No session .jsonl found under {args.auto_find}", file=sys.stderr)
            sys.exit(1)
        print(f"  Auto-detected: {jsonl_path}")
    else:
        print("ERROR: Provide --jsonl or --auto-find", file=sys.stderr)
        sys.exit(1)

    if not jsonl_path.exists():
        print(f"ERROR: File not found: {jsonl_path}", file=sys.stderr)
        sys.exit(1)

    # Parse
    entries = parse_jsonl(jsonl_path)
    turns   = extract_turns(entries)

    if not turns:
        print("ERROR: No assistant turns with usage data found. Is this a valid Claude Code session file?", file=sys.stderr)
        sys.exit(1)

    tools   = extract_tools(entries)
    hourly  = aggregate_hourly(turns)
    project = args.project or jsonl_path.parent.parent.name.replace("-", "/").lstrip("-")
    summary = build_summary(turns, str(jsonl_path.stem), project)
    insights = generate_insights(summary, tools)

    data = {
        "summary":  summary,
        "turns":    turns,
        "tools":    tools,
        "hourly":   hourly,
        "insights": insights,
    }

    out = pathlib.Path(args.output)
    out.write_text(json.dumps(data, indent=2))

    print(f"✓ Extracted {len(turns)} turns, {len(hourly)} hours, {len(tools)} tools → {out}")
    print(f"  Peak context: {summary['peak_context_pct']}%  |  Cache hit rate: {summary['cache_hit_rate']}%")


if __name__ == "__main__":
    main()

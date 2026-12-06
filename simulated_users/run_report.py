"""Write a run's goals, timings, transcript and accessibility issues to a file
(JSON or one self-contained HTML page) that CI can keep as an artifact."""

from __future__ import annotations

import html
import json
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path

from .audit import Issue
from .user import SessionReport, SimulatedUser

SUPPORTED_EXTENSIONS = (".json", ".html", ".htm")


def user_entry(report: SessionReport, transcript: list) -> dict:
    """One profile's entry. Works on plain data, so it needs no browser."""
    return {
        "profile": report.profile,
        "elapsed": report.elapsed,
        "succeeded": report.succeeded,
        "goals": [asdict(g) for g in report.goals],
        "transcript": [{"kind": u.kind, "text": u.text} for u in transcript],
    }


def assemble_report(page_title: str, entries: list[dict], issues: list[Issue]) -> dict:
    return {
        "page_title": page_title,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "users": list(entries),
        "issues": [asdict(i) for i in issues],
    }


def build_report(page_title: str, users: list[SimulatedUser], issues: list[Issue]) -> dict:
    """A JSON-safe dict describing a run of one or more simulated users."""
    entries = [user_entry(u.report, u.sr.transcript) for u in users]
    return assemble_report(page_title, entries, issues)


def write_report(path, report: dict) -> None:
    """Write the report; the format comes from the extension (.json, .html, .htm)."""
    path = Path(path)
    ext = path.suffix.lower()
    if ext == ".json":
        text = json.dumps(report, indent=2, ensure_ascii=False)
    elif ext in (".html", ".htm"):
        text = _render_html(report)
    else:
        raise ValueError(
            f"Unsupported report extension {path.suffix!r}; use one of: {', '.join(SUPPORTED_EXTENSIONS)}"
        )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


# --- HTML ------------------------------------------------------------------

_CSS = """
body{font-family:system-ui,sans-serif;margin:2rem auto;max-width:60rem;padding:0 1rem;color:#1a1a1a;line-height:1.4}
table{border-collapse:collapse;width:100%;margin:.5rem 0 1rem}
th,td{border:1px solid #bbb;padding:.3rem .5rem;text-align:left;vertical-align:top}
th{background:#eee}
.pass{color:#0a5c1f;font-weight:bold}
.fail{color:#a3120b;font-weight:bold}
pre{background:#f5f5f5;padding:.5rem;overflow:auto;white-space:pre-wrap}
summary{cursor:pointer}
"""


def _e(value) -> str:
    return html.escape(str(value))


def _status(ok: bool) -> str:
    return '<span class="pass">PASS</span>' if ok else '<span class="fail">FAIL</span>'


def _render_html(report: dict) -> str:
    title = report.get("page_title", "")
    out = [
        "<!DOCTYPE html>",
        '<html lang="en"><head><meta charset="utf-8">',
        f"<title>Simulated users report - {_e(title)}</title>",
        f"<style>{_CSS}</style></head><body>",
        f"<h1>Simulated users report</h1>",
        f"<p>Page: {_e(title)}<br>Generated: {_e(report.get('generated_at', ''))}</p>",
        "<h2>Summary</h2>",
        "<table><tr><th>Profile</th><th>Simulated time (s)</th><th>Result</th></tr>",
    ]
    users = report.get("users", [])
    for u in users:
        out.append(
            f"<tr><td>{_e(u['profile'])}</td><td>{u['elapsed']:.1f}</td><td>{_status(u['succeeded'])}</td></tr>"
        )
    out.append("</table>")

    for u in users:
        out.append(f"<h2>Profile: {_e(u['profile'])}</h2>")
        out.append("<table><tr><th>Goal</th><th>Result</th><th>Steps</th><th>Seconds</th><th>Note</th></tr>")
        for g in u["goals"]:
            out.append(
                f"<tr><td>{_e(g['goal'])}</td><td>{_status(g['ok'])}</td><td>{_e(g['steps'])}</td>"
                f"<td>{g['seconds']:.1f}</td><td>{_e(g['note'])}</td></tr>"
            )
        out.append("</table>")
        lines = "\n".join(f"[{t['kind']}] {t['text']}" for t in u["transcript"])
        out.append(
            f"<details><summary>Transcript ({len(u['transcript'])} lines)</summary><pre>{_e(lines)}</pre></details>"
        )

    out.append(f"<h2>Accessibility issues ({len(report.get('issues', []))})</h2>")
    if report.get("issues"):
        out.append("<ul>")
        for i in report["issues"]:
            heard = f" (heard as: &quot;{_e(i['heard_as'])}&quot;)" if i.get("heard_as") else ""
            out.append(f"<li><strong>[{_e(i['rule'])}]</strong> {_e(i['message'])}{heard}</li>")
        out.append("</ul>")
    else:
        out.append("<p>None found.</p>")
    out.append("</body></html>")
    return "\n".join(out)

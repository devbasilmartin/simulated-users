"""Tests for run reports (JSON and HTML). Most need no browser."""

import json
import subprocess
import sys
from pathlib import Path

import pytest

from simulated_users import Issue, SessionReport, build_report, write_report
from simulated_users.run_report import assemble_report, user_entry
from simulated_users.screen_reader import Utterance
from simulated_users.user import GoalResult

ROOT = Path(__file__).parent.parent
EVIL = "<script>alert(1)</script>"


def _entries():
    ok = SessionReport("expert", [GoalResult("fill 'Email'", True, 1, 4.8)], elapsed=4.8)
    bad = SessionReport(
        "novice",
        [GoalResult(f"fill '{EVIL}'", False, 9, 12.5, note="gave up & left")],
        elapsed=12.5,
    )
    return [
        user_entry(ok, [Utterance(0.0, "Welcome - Example Library", "speech")]),
        user_entry(bad, [Utterance(1.0, EVIL, "note")]),
    ]


def _report():
    issues = [Issue("unnamed-control", "A textbox has no accessible name.", "edit, blank")]
    return assemble_report("Example Library", _entries(), issues)


def test_report_shape():
    r = _report()
    assert set(r) == {"page_title", "generated_at", "users", "issues"}
    assert r["generated_at"].endswith("+00:00")
    u = r["users"][0]
    assert u["profile"] == "expert" and u["elapsed"] == 4.8 and u["succeeded"] is True
    assert u["goals"] == [{"goal": "fill 'Email'", "ok": True, "steps": 1, "seconds": 4.8, "note": ""}]
    assert u["transcript"] == [{"kind": "speech", "text": "Welcome - Example Library"}]
    assert r["users"][1]["succeeded"] is False
    assert r["issues"] == [
        {"rule": "unnamed-control", "message": "A textbox has no accessible name.", "heard_as": "edit, blank"}
    ]


def test_build_report_uses_user_objects():
    class _SR:
        transcript = [Utterance(0.0, "hi", "speech")]

    class _User:
        report = SessionReport("expert", [], elapsed=1.0)
        sr = _SR()

    r = build_report("T", [_User()], [])
    assert r["users"][0]["transcript"] == [{"kind": "speech", "text": "hi"}]


def test_json_round_trip(tmp_path):
    out = tmp_path / "out.json"
    write_report(out, _report())
    data = json.loads(out.read_text(encoding="utf-8"))
    assert data["page_title"] == "Example Library"
    assert [u["profile"] for u in data["users"]] == ["expert", "novice"]
    assert data["issues"][0]["rule"] == "unnamed-control"


def test_html_contains_content(tmp_path):
    out = tmp_path / "out.html"
    write_report(out, _report())
    html = out.read_text(encoding="utf-8")
    for text in ("expert", "novice", "fill &#x27;Email&#x27;", "Welcome - Example Library",
                 "unnamed-control", "A textbox has no accessible name.", "edit, blank", "<details"):
        assert text in html
    assert "<script" not in html


def test_html_escapes_untrusted_text(tmp_path):
    out = tmp_path / "out.htm"
    write_report(out, _report())
    html = out.read_text(encoding="utf-8")
    assert EVIL not in html
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in html
    assert "gave up &amp; left" in html


def test_unknown_extension_raises(tmp_path):
    with pytest.raises(ValueError, match=r"\.json.*\.html"):
        write_report(tmp_path / "out.txt", _report())


def test_parent_folders_created(tmp_path):
    out = tmp_path / "a" / "b" / "out.json"
    write_report(out, _report())
    assert out.exists()


# --- end to end ------------------------------------------------------------

def test_compare_profiles_writes_reports(tmp_path):
    from simulated_users.session import user_session

    page = (ROOT / "examples" / "signup.html").resolve().as_uri()
    try:
        with user_session(page, "expert"):
            pass
    except Exception as exc:  # pragma: no cover
        pytest.skip(f"browser unavailable: {exc}")

    for name in ("out.json", "out.html"):
        out = tmp_path / name
        subprocess.run(
            [sys.executable, str(ROOT / "examples" / "compare_profiles.py"),
             "--profiles", "expert", "--report", str(out)],
            check=True, capture_output=True, timeout=180,
        )
        assert out.exists()
    data = json.loads((tmp_path / "out.json").read_text(encoding="utf-8"))
    assert len(data["users"]) == 1 and data["users"][0]["profile"] == "expert"
    assert "expert" in (tmp_path / "out.html").read_text(encoding="utf-8")

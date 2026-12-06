"""The silent-error and small-target audit rules."""

from pathlib import Path

import pytest

from simulated_users import audit
from simulated_users.ax import AXItem
from simulated_users.session import user_session

PAGE = (Path(__file__).parent / "pages" / "audit_rules.html").resolve().as_uri()


def _found(items, rule, kind="web"):
    return [i for i in audit("Title", items, kind=kind) if i.rule == rule]


@pytest.mark.parametrize("text", [
    "Enter a valid email address.",
    "Please select a country",
    "Email is required",
    "Password isn't valid.",
    "Invalid date",
    "Error: card declined",
    "You must agree to the terms.",
])
def test_error_wording_outside_a_live_region_is_flagged(text):
    assert len(_found([AXItem("StaticText", text)], "silent-error")) == 1
    assert _found([AXItem("StaticText", text, live=True)], "silent-error") == []


@pytest.mark.parametrize("text", [
    "Borrow e-books and audiobooks for free.",
    "Error handling in Python",
    "A library card is required to borrow books from any branch.",
])
def test_ordinary_text_is_not_flagged(text):
    assert _found([AXItem("StaticText", text)], "silent-error") == []


def test_new_rules_are_web_only():
    items = [AXItem("StaticText", "Invalid date"), AXItem("button", "x", rect=(0, 0, 10, 10), focusable=True)]
    assert audit("Title", items, kind="desktop") == []


def _button(x, size=16, **kw):
    return AXItem("button", f"b{x}", rect=(x, 0, size, size), **kw)


def test_crowded_small_targets_are_flagged():
    assert len(_found([_button(0), _button(18)], "small-target")) == 2


def test_small_target_next_to_a_big_one_is_flagged():
    found = _found([_button(0), _button(17, size=40)], "small-target")
    assert [i.heard_as for i in found] == ["b0, button"]


@pytest.mark.parametrize("items", [
    [_button(0)],                                # alone
    [_button(0), _button(30)],                   # small but spaced out
    [_button(0, size=24), _button(24, size=24)],  # big enough
    [_button(0, inline=True), _button(18, inline=True)],
    [_button(0), _button(18, states={"disabled": True})],
    [AXItem("button", "unmeasured")],
])
def test_acceptable_targets_are_not_flagged(items):
    assert _found(items, "small-target") == []


@pytest.fixture(scope="module")
def page_issues():
    try:
        with user_session(PAGE, "expert") as user:
            return audit(user.sr.title, user.sr.items)
    except Exception as exc:  # pragma: no cover
        pytest.skip(f"browser unavailable: {exc}")


def test_only_the_planted_bugs_are_found_on_the_test_page(page_issues):
    found = sorted((i.rule, i.heard_as) for i in page_issues)
    assert found == [
        ("silent-error", "Enter a valid phone number."),
        ("small-target", "Bold, button"),
        ("small-target", "Italic, button"),
    ]

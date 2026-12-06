"""Quick checks for problems a screen reader user would run into.

This is not a replacement for axe-core or a manual audit; it looks only at
what our virtual screen reader can see, which makes the link between a bug
and a user's experience easy to follow.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass

from .ax import LANDMARK_ROLES, AXItem
from .screen_reader import describe


# Controls a keyboard user must be able to Tab to. (Menu items and list items
# are reached with arrow keys instead, so they are not checked.)
_MUST_FOCUS = {"button", "checkbox", "radio", "textbox", "combobox", "link", "slider"}

# Wording that marks a piece of text as an error message.
_ERROR_TEXT = re.compile(
    r"^(error:|invalid |you must |(please )?enter (a|an|the|your) |please (select|choose|provide|fill) )"
    r"|\b(is required|is invalid|is not valid|isn't valid)[.!]?$",
    re.IGNORECASE)

# WCAG 2.5.8 Target Size (Minimum), in CSS pixels.
_MIN_TARGET = 24


@dataclass
class Issue:
    rule: str
    message: str
    heard_as: str = ""


def audit(title: str, items: list[AXItem], kind: str = "web") -> list[Issue]:
    """Check what a screen reader user would hear. kind is "web" or "desktop"
    (desktop apps have no headings/landmarks rules)."""
    issues: list[Issue] = []
    if not title:
        what = "Page" if kind == "web" else "Window"
        issues.append(Issue("title", f"{what} has no title; users cannot tell where they are."))

    if kind == "web":
        issues += _web_structure(items)
        issues += _silent_errors(items)
        issues += _small_targets(items)

    for i in items:
        if i.is_interactive and not i.name:
            issues.append(Issue("unnamed-control", f"A {i.role} has no accessible name.", describe(i)))
        if i.role in ("image", "img") and not i.name:
            issues.append(Issue("image-alt", "Image has no text alternative.", describe(i)))
        if i.role == "link" and i.name.casefold() in ("click here", "here", "more", "read more"):
            issues.append(Issue("vague-link", f"Link text {i.name!r} means nothing out of context.", describe(i)))
        if (kind == "desktop" and i.role in _MUST_FOCUS and not i.focusable
                and "disabled" not in i.states):
            issues.append(Issue("not-focusable", f"{i.role} {i.name!r} cannot be reached with the keyboard.",
                                describe(i)))
    return issues


def _web_structure(items: list[AXItem]) -> list[Issue]:
    issues: list[Issue] = []
    headings = [i for i in items if i.role == "heading"]
    if not any(h.level == 1 for h in headings):
        issues.append(Issue("h1", "No level 1 heading; users pressing 1 or H find no page heading."))
    last = 0
    for h in headings:
        if h.level and last and h.level > last + 1:
            issues.append(Issue("heading-skip", f"Heading jumps from level {last} to {h.level}.", describe(h)))
        last = h.level or last

    if not any(i.role == "main" for i in items):
        issues.append(Issue("main-landmark", "No main landmark; D / landmark navigation cannot skip to content."))
    if not any(i.role in LANDMARK_ROLES for i in items):
        issues.append(Issue("landmarks", "No landmarks at all."))
    return issues


def _silent_errors(items: list[AXItem]) -> list[Issue]:
    """Error text outside alert/status/aria-live. Judged by wording, so it can
    miss unusual messages or flag instructions phrased like errors."""
    return [Issue("silent-error", f"Error message {i.name!r} is not in a live region; "
                                  "it is not announced when it appears.", describe(i))
            for i in items
            if i.role == "StaticText" and not i.live and len(i.name) <= 150 and _ERROR_TEXT.search(i.name)]


def _small_targets(items: list[AXItem]) -> list[Issue]:
    """WCAG 2.5.8, with its spacing and inline-link exceptions."""
    # A 1px box is a visually hidden control, which nobody clicks.
    targets = [i for i in items
               if i.is_interactive and i.rect and min(i.rect[2:]) > 1 and "disabled" not in i.states]
    small = [i for i in targets if min(i.rect[2:]) < _MIN_TARGET - 0.01 and not i.inline]
    return [Issue("small-target",
                  f"{i.role} {i.name!r} is {i.rect[2]:.0f} by {i.rect[3]:.0f} pixels and crowded; "
                  f"targets need {_MIN_TARGET} by {_MIN_TARGET} or more space.", describe(i))
            for i in small if any(_crowds(other, i, any(other is s for s in small)) for other in targets if other is not i)]


def _crowds(other: AXItem, target: AXItem, other_is_small: bool) -> bool:
    """Does a 24px circle centred on target touch other (or other's circle)?"""
    cx, cy = _centre(target)
    x, y, w, h = other.rect
    if math.hypot(max(x - cx, 0, cx - x - w), max(y - cy, 0, cy - y - h)) < _MIN_TARGET / 2:
        return True
    ox, oy = _centre(other)
    return other_is_small and math.hypot(ox - cx, oy - cy) < _MIN_TARGET


def _centre(item: AXItem) -> tuple[float, float]:
    x, y, w, h = item.rect
    return x + w / 2, y + h / 2

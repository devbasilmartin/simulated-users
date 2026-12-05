"""Record the README demo GIF: a simulated screen reader user signing up.

Runs the sign-up task from compare_profiles.py as one profile, takes a
screenshot of the page every time the virtual screen reader speaks (and after
each thing the user types), captions each frame with what was said, and saves
an animated GIF.

    pip install pillow
    python examples/make_demo_gif.py                    # novice -> docs/demo.gif
    python examples/make_demo_gif.py --profile motor --out motor.gif
"""

from __future__ import annotations

import argparse
import io
import sys
import textwrap
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from simulated_users import BUILTIN_PROFILES, VirtualClock  # noqa: E402
from simulated_users.screen_reader import Speech  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
PAGE = (Path(__file__).parent / "signup.html").resolve().as_uri()

HEADER_PX = 36
CAPTION_PX = 84
MIN_FRAME_MS = 1200
MAX_FRAME_MS = 3500
MS_PER_CHAR = 45
END_HOLD_MS = 2500

BG = (24, 24, 27)
HEADER_FG = (161, 161, 170)
CAPTION_FG = (250, 250, 250)
ACTION_FG = (251, 191, 36)  # what the user did, or what the test found
FOCUS_CSS = ":focus { outline: 3px solid #f59e0b !important; outline-offset: 2px; }"


@dataclass
class Frame:
    png: bytes
    caption: str
    t: float  # simulated seconds since the session started
    kind: str = "speech"  # "speech" (what the screen reader said) or "action"


class FrameRecorder:
    """Collects a screenshot and caption each time something is said."""

    def __init__(self):
        self.frames: list[Frame] = []
        self._shot = None
        self._clock = None

    def attach(self, shot, clock) -> None:
        """Start recording. `shot()` returns PNG bytes; `clock.elapsed` is seconds."""
        self._shot, self._clock = shot, clock

    def capture(self, caption: str, kind: str = "speech") -> None:
        if self._shot is None:  # the page isn't ready yet
            return
        self.frames.append(Frame(self._shot(), caption, self._clock.elapsed, kind))


class RecordingSpeech(Speech):
    """A speech sink that turns every announcement into a GIF frame."""

    def __init__(self, recorder: FrameRecorder):
        self.recorder = recorder

    def say(self, text: str) -> None:
        self.recorder.capture(text)


def frame_duration_ms(caption: str) -> int:
    """Long enough to read the caption, within sensible bounds."""
    return max(MIN_FRAME_MS, min(MAX_FRAME_MS, MS_PER_CHAR * len(caption)))


def wrap(text: str, max_chars: int, max_lines: int) -> list[str]:
    lines = textwrap.wrap(text, max_chars) or [""]
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        lines[-1] = lines[-1][: max_chars - 3].rstrip() + "..."
    return lines


def _font(size: int):
    for name in ("segoeui.ttf", "DejaVuSans.ttf", "Arial.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default(size=size)


def compose_frame(screenshot_png: bytes, caption: str, header: str, width: int = 640,
                  caption_color=CAPTION_FG) -> Image.Image:
    """The screenshot scaled to `width`, with a header bar above and a caption bar below."""
    with Image.open(io.BytesIO(screenshot_png)) as shot:
        shot = shot.convert("RGB")
        height = round(shot.height * width / shot.width)
        shot = shot.resize((width, height), Image.LANCZOS)

    frame = Image.new("RGB", (width, HEADER_PX + height + CAPTION_PX), BG)
    frame.paste(shot, (0, HEADER_PX))
    draw = ImageDraw.Draw(frame)
    draw.text((12, HEADER_PX // 2), header, fill=HEADER_FG, font=_font(16), anchor="lm")

    size = 20
    max_chars = max(20, int(width / (size * 0.52)))
    lines = wrap(caption, max_chars=max_chars, max_lines=3)
    y = HEADER_PX + height + 10
    for line in lines:
        draw.text((12, y), line, fill=caption_color, font=_font(size))
        y += size + 4
    return frame


def save_gif(frames: list[Frame], out: Path, profile_name: str, width: int = 640) -> None:
    if not frames:
        raise ValueError("no frames were recorded")
    images, durations = [], []
    for f in frames:
        header = f"{profile_name} screen reader user  |  {f.t:5.1f} s simulated"
        color = ACTION_FG if f.kind == "action" else CAPTION_FG
        images.append(compose_frame(f.png, f.caption, header, width, color))
        durations.append(frame_duration_ms(f.caption))
    durations[-1] += END_HOLD_MS
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    images[0].save(out, save_all=True, append_images=images[1:], duration=durations, loop=0, optimize=True)


def record(profile_name: str) -> list[Frame]:
    from simulated_users import audit
    from simulated_users.session import user_session

    rec = FrameRecorder()
    clock = VirtualClock()
    profile = BUILTIN_PROFILES[profile_name].with_seed(42)
    with user_session(PAGE, profile, speech=RecordingSpeech(rec), clock=clock) as user:
        page = user.sr.backend.page
        page.set_viewport_size({"width": 720, "height": 380})
        page.add_style_tag(content=FOCUS_CSS)  # show where the keyboard is
        rec.attach(lambda: page.screenshot(), clock)

        user.sr.read_title()
        for label, value in [("Full name", "Ada Lovelace"), ("Email", "ada@example.org"),
                             ("Library card", "12345678")]:
            user.fill(label, value)
            note = user.report.goals[-1].note
            rec.capture(f'Types "{value}"' + (f" ({note})" if note else ""), "action")
        user.check("agree to the terms")
        issues = audit(user.sr.title, user.sr.items)  # shown on the sign-up page, before it goes away
        for issue in issues:
            heard = f' (heard as "{issue.heard_as}")' if issue.heard_as else ""
            rec.capture(f"Found: {issue.message}{heard}", "action")
        user.press("Create account")
        done = sum(g.ok for g in user.report.goals)
        rec.capture(f"Finished {done} of {len(user.report.goals)} steps in {clock.elapsed:.0f} s "
                    f"(simulated); {len(issues)} accessibility issues found", "action")
    return rec.frames


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--profile", default="novice", choices=list(BUILTIN_PROFILES))
    ap.add_argument("--out", type=Path, default=ROOT / "docs" / "demo.gif")
    ap.add_argument("--width", type=int, default=640)
    args = ap.parse_args()

    frames = record(args.profile)
    save_gif(frames, args.out, args.profile, args.width)
    print(f"{len(frames)} frames -> {args.out} ({args.out.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()

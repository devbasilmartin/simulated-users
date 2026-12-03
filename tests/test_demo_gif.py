"""Tests for examples/make_demo_gif.py (no browser needed)."""

import importlib.util
import io
import sys
from pathlib import Path

import pytest

PIL = pytest.importorskip("PIL")
from PIL import Image  # noqa: E402

SCRIPT = Path(__file__).resolve().parent.parent / "examples" / "make_demo_gif.py"
spec = importlib.util.spec_from_file_location("make_demo_gif", SCRIPT)
demo = importlib.util.module_from_spec(spec)
sys.modules["make_demo_gif"] = demo  # dataclasses look the module up while it loads
spec.loader.exec_module(demo)


def png(width=400, height=300, color=(255, 255, 255)) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (width, height), color).save(buf, "PNG")
    return buf.getvalue()


class FakeClock:
    def __init__(self):
        self.elapsed = 0.0


def test_short_captions_get_the_minimum_duration():
    assert demo.frame_duration_ms("button") == demo.MIN_FRAME_MS


def test_long_captions_are_capped():
    assert demo.frame_duration_ms("word " * 200) == demo.MAX_FRAME_MS


def test_longer_captions_stay_on_screen_longer():
    short = demo.frame_duration_ms("Email, edit, blank, required, type in text " * 1)
    longer = demo.frame_duration_ms("Email, edit, blank, required, type in text " * 2)
    assert short < longer


def test_frame_has_fixed_size_whatever_the_caption():
    shot = png(800, 600)
    a = demo.compose_frame(shot, "button", "novice, 1.0 s", width=640)
    b = demo.compose_frame(shot, "a long announcement " * 20, "novice, 1.0 s", width=640)
    assert a.size == b.size
    assert a.width == 640
    # Screenshot scaled to 640 wide (480 tall) plus the header and caption bars.
    assert a.height == 480 + demo.HEADER_PX + demo.CAPTION_PX


def test_wrap_keeps_every_word_and_respects_the_line_limit():
    lines = demo.wrap("one two three four five six seven", max_chars=10, max_lines=5)
    assert " ".join(lines) == "one two three four five six seven"
    assert all(len(line) <= 10 for line in lines)


def test_wrap_marks_text_it_had_to_cut():
    lines = demo.wrap("word " * 50, max_chars=10, max_lines=2)
    assert len(lines) == 2 and lines[-1].endswith("...")


def test_recorder_ignores_speech_before_the_page_is_attached():
    rec = demo.FrameRecorder()
    rec.capture("said while the page is still loading")
    assert rec.frames == []


def test_recorder_captures_screenshot_caption_and_time():
    rec, clock = demo.FrameRecorder(), FakeClock()
    rec.attach(lambda: png(), clock)
    clock.elapsed = 2.5
    rec.capture("Full name, edit")
    assert len(rec.frames) == 1
    frame = rec.frames[0]
    assert frame.caption == "Full name, edit" and frame.t == 2.5
    assert frame.png.startswith(b"\x89PNG")


def test_recording_speech_sends_each_announcement_to_the_recorder():
    rec = demo.FrameRecorder()
    rec.attach(lambda: png(), FakeClock())
    speech = demo.RecordingSpeech(rec)
    speech.say("Sign up, heading, level 1")
    speech.say("Email, edit")
    assert [f.caption for f in rec.frames] == ["Sign up, heading, level 1", "Email, edit"]


def test_save_gif_writes_an_animated_gif(tmp_path):
    rec, clock = demo.FrameRecorder(), FakeClock()
    rec.attach(lambda: png(), clock)
    for text in ["first", "second", "third"]:
        clock.elapsed += 1
        rec.capture(text)
    out = tmp_path / "demo.gif"
    demo.save_gif(rec.frames, out, profile_name="novice", width=320)
    with Image.open(out) as gif:
        assert gif.format == "GIF"
        assert gif.n_frames == 3
        assert gif.width == 320


def test_save_gif_refuses_an_empty_recording(tmp_path):
    with pytest.raises(ValueError):
        demo.save_gif([], tmp_path / "demo.gif", profile_name="novice")


def test_actions_and_speech_are_recorded_with_their_kind():
    rec = demo.FrameRecorder()
    rec.attach(lambda: png(), FakeClock())
    demo.RecordingSpeech(rec).say("Email, edit")
    rec.capture('Types "ada@example.org"', "action")
    assert [f.kind for f in rec.frames] == ["speech", "action"]


def test_action_captions_use_a_different_colour():
    speech = demo.compose_frame(png(), "Email, edit", "h", width=320)
    action = demo.compose_frame(png(), "Email, edit", "h", width=320, caption_color=demo.ACTION_FG)
    caption_area = (0, speech.height - demo.CAPTION_PX, 320, speech.height)
    assert demo.ACTION_FG in {c for _, c in action.crop(caption_area).getcolors(1 << 16)}
    assert demo.ACTION_FG not in {c for _, c in speech.crop(caption_area).getcolors(1 << 16)}

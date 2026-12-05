"""The package builds into a wheel with every module and the right metadata."""

import subprocess
import sys
import zipfile
from email.parser import Parser
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="module")
def wheel(tmp_path_factory) -> zipfile.ZipFile:
    out = tmp_path_factory.mktemp("wheel")
    result = subprocess.run(
        [sys.executable, "-m", "pip", "wheel", str(ROOT), "--no-deps", "--quiet", "-w", str(out)],
        capture_output=True, text=True,
    )
    if result.returncode != 0 and "No matching distribution" in result.stderr:
        pytest.skip("can't download the build backend (offline?)")
    assert result.returncode == 0, result.stderr
    (path,) = out.glob("simulated_users-*.whl")
    with zipfile.ZipFile(path) as zf:
        yield zf


def metadata(wheel: zipfile.ZipFile):
    (name,) = [n for n in wheel.namelist() if n.endswith(".dist-info/METADATA")]
    return Parser().parsestr(wheel.read(name).decode())


def test_wheel_contains_every_module(wheel):
    expected = {p.relative_to(ROOT).as_posix() for p in (ROOT / "simulated_users").rglob("*.py")}
    assert expected <= set(wheel.namelist())


def test_wheel_leaves_out_tests_and_examples(wheel):
    top_level = {name.split("/")[0] for name in wheel.namelist()}
    assert not top_level & {"tests", "examples", "docs", "profiles"}


def test_metadata_names_the_project_and_python_version(wheel):
    meta = metadata(wheel)
    assert meta["Name"] == "simulated-users"
    assert meta["Requires-Python"] == ">=3.10"
    assert meta["License-Expression"] == "MIT" or meta["License"] == "MIT"


def test_wheel_registers_the_pytest_plugin(wheel):
    (name,) = [n for n in wheel.namelist() if n.endswith(".dist-info/entry_points.txt")]
    entry_points = wheel.read(name).decode()
    assert "[pytest11]" in entry_points
    assert "simulated_users.pytest_plugin" in entry_points


def test_metadata_requires_the_runtime_libraries(wheel):
    requires = " ".join(metadata(wheel).get_all("Requires-Dist"))
    for lib in ("playwright", "pyyaml", "uiautomation"):
        assert lib in requires
    assert 'extra == "dev"' in requires

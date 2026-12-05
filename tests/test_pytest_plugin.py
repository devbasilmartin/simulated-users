"""The pytest plugin: installing the package gives other projects a `simulated_user` fixture.

Each test here writes a small test file into a temporary project and runs pytest on
it in a separate process, the way another project would use the plugin.
"""

import os
import sys
from pathlib import Path

import pytest

from simulated_users.session import user_session

pytest_plugins = ["pytester"]

PAGE = (Path(__file__).parent.parent / "examples" / "signup.html").resolve().as_uri()


def _playwright_browsers_dir() -> str:
    """Where `playwright install` put Chromium, worked out before pytester fakes HOME."""
    if os.environ.get("PLAYWRIGHT_BROWSERS_PATH"):
        return os.environ["PLAYWRIGHT_BROWSERS_PATH"]
    if sys.platform == "win32":
        return str(Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local")) / "ms-playwright")
    if sys.platform == "darwin":
        return str(Path.home() / "Library" / "Caches" / "ms-playwright")
    return str(Path(os.environ.get("XDG_CACHE_HOME", Path.home() / ".cache")) / "ms-playwright")


BROWSERS_DIR = _playwright_browsers_dir()


@pytest.fixture(autouse=True)
def _real_browsers_dir(monkeypatch):
    # pytester gives the inner run a temporary HOME; on Linux Playwright looks for
    # Chromium under HOME, so point it back at the real install.
    monkeypatch.setenv("PLAYWRIGHT_BROWSERS_PATH", BROWSERS_DIR)


@pytest.fixture(scope="module")
def browser_available():
    try:
        with user_session(PAGE, "expert"):
            pass
    except Exception as exc:  # pragma: no cover
        pytest.skip(f"browser unavailable: {exc}")


def test_installing_the_package_adds_the_headed_option(pytester):
    result = pytester.runpytest_subprocess("--help")
    result.stdout.fnmatch_lines(["*--sim-headed*"])


def test_a_novice_can_sign_up_through_the_fixture(pytester, browser_available):
    pytester.makepyfile(f"""
        def test_novice_signs_up(simulated_user):
            user = simulated_user({PAGE!r}, "novice", seed=7)
            assert user.fill("Full name", "Grace Hopper")
            assert user.fill("Email", "grace@example.org")
            assert user.check("agree to the terms")
            assert user.press("Create account")
            assert user.report.succeeded
            assert 0 < user.report.elapsed < 300
    """)
    result = pytester.runpytest_subprocess()
    result.assert_outcomes(passed=1)


def test_each_user_gets_their_own_page(pytester, browser_available):
    pytester.makepyfile(f"""
        def test_two_users(simulated_user):
            first = simulated_user({PAGE!r}, "expert", seed=1)
            second = simulated_user({PAGE!r}, "expert", seed=1)
            first.fill("Email", "first@example.org")
            assert first.backend.page.input_value("#email") == "first@example.org"
            assert second.backend.page.input_value("#email") == ""
    """)
    result = pytester.runpytest_subprocess()
    result.assert_outcomes(passed=1)


def test_profiles_can_be_passed_as_objects(pytester, browser_available):
    pytester.makepyfile(f"""
        from simulated_users import BUILTIN_PROFILES

        def test_profile_object(simulated_user):
            user = simulated_user({PAGE!r}, BUILTIN_PROFILES["motor"].with_seed(2))
            assert user.profile.name == "motor"
    """)
    result = pytester.runpytest_subprocess()
    result.assert_outcomes(passed=1)


def test_a_user_who_cannot_finish_fails_the_test(pytester, browser_available):
    pytester.makepyfile(f"""
        def test_missing_button(simulated_user):
            user = simulated_user({PAGE!r}, "expert", seed=1)
            assert user.press("A button that does not exist")
    """)
    result = pytester.runpytest_subprocess()
    result.assert_outcomes(failed=1)

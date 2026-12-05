"""pytest plugin: a `simulated_user` fixture for testing your own pages.

Installing simulated-users registers this plugin, so any project can write:

    def test_novice_can_sign_up(simulated_user):
        user = simulated_user("http://localhost:8000/signup", "novice")
        assert user.fill("Email", "me@example.org")
        assert user.press("Create account")
        assert user.report.elapsed < 90

All tests in one run share a single Chromium; each user gets a fresh browser
context (its own cookies and storage), closed when the test ends.
"""

from __future__ import annotations

import pytest

from .backends.browser import BrowserBackend
from .profiles import Profile, load_profile
from .session import _chromium_path
from .user import SimulatedUser


def pytest_addoption(parser):
    group = parser.getgroup("simulated-users")
    group.addoption(
        "--sim-headed", action="store_true", default=False,
        help="Show the browser while simulated users run.",
    )


@pytest.fixture(scope="session")
def simulated_users_browser(pytestconfig):
    """The Chromium that every simulated user in this test run shares."""
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=not pytestconfig.getoption("sim_headed"),
            executable_path=_chromium_path(),
        )
        try:
            yield browser
        finally:
            browser.close()


@pytest.fixture
def simulated_user(simulated_users_browser):
    """Call it with a URL and a profile to get a SimulatedUser on that page.

    simulated_user(url, profile, *, seed=None, speech=None, clock=None)

    `profile` is a built-in name ("expert", "novice", "motor", ...), a path to a
    JSON/YAML profile, or a Profile. `seed` makes the run repeatable.
    """
    contexts = []

    def open_page(url: str, profile: Profile | str, *, seed: int | None = None,
                  speech=None, clock=None) -> SimulatedUser:
        if isinstance(profile, str):
            profile = load_profile(profile)
        if seed is not None:
            profile = profile.with_seed(seed)
        context = simulated_users_browser.new_context()
        contexts.append(context)
        page = context.new_page()
        page.goto(url)
        return SimulatedUser(BrowserBackend(page), profile, speech=speech, clock=clock)

    yield open_page
    for context in contexts:
        context.close()

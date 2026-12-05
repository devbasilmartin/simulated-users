# Contributing

Thanks for helping. Bug reports, new profiles, audit rules and docs fixes are
all welcome.

## Set up

You need Python 3.10 or newer and Git.

```bash
git clone https://github.com/devbasilmartin/simulated-users
cd simulated-users
python -m venv .venv
# Windows:      .venv\Scripts\activate
# macOS/Linux:  source .venv/bin/activate
pip install -e ".[dev]"        # the package, editable, plus pytest and Pillow
playwright install chromium    # the browser the tests and examples drive
```

`-e` (editable) means your changes to `simulated_users/` take effect without
reinstalling. On Linux, if Chromium won't start, run
`playwright install --with-deps chromium` to add the system libraries it needs.

## Run the tests

```bash
python -m pytest                          # everything, about 30 seconds
python -m pytest tests/test_pointer.py    # one file
python -m pytest -k fitts                 # tests whose name matches
python -m pytest -rs                      # also say why any test was skipped
```

- The Windows desktop tests use fake UI Automation controls, so they run on
  any OS. Only the example scripts in `examples/windows/` need real Windows.
- Browser tests skip themselves if Chromium isn't installed. `-rs` shows that,
  so a quiet skip doesn't look like a pass.
- `tests/test_packaging.py` builds the wheel, so it needs network access the
  first time to download the build tool.

CI runs the same tests on Ubuntu and Windows with Python 3.10 and 3.12 for
every pull request.

## Make a change

1. Pick an [open issue](https://github.com/devbasilmartin/simulated-users/issues)
   (issues labelled `good first issue` are small and self-contained), or open
   one describing what you'd like to change. Comment on it so others know
   you've started.
2. Create a branch from `main`.
3. Write or update tests alongside the code. New functions and scripts get
   tests; bug fixes get a test that fails without the fix.
4. Keep to the style of the file you're editing: type hints, short docstrings
   that say *why*, and plain names. There's no formatter or linter to run.
5. Open a pull request with `Closes #N` in the description so the issue closes
   when it merges. Say what you changed and how you tested it.

## Useful pieces

- **New profile:** add it to `BUILTIN_PROFILES` in
  [`profiles.py`](simulated_users/profiles.py), or write a YAML file like
  [`profiles/example.yaml`](profiles/example.yaml).
- **New audit rule:** add it to [`audit.py`](simulated_users/audit.py), plus a
  planted bug in [`examples/signup.html`](examples/signup.html) or a fake page
  in the tests that the rule should catch.
- **Demo GIF:** after changing what users say or do, regenerate it with
  `python examples/make_demo_gif.py` and commit `docs/demo.gif`.
- The "How it works" table in the [README](README.md#how-it-works-read-the-code-in-this-order)
  lists the files in the order that makes them easiest to read.

## Scope

This project is for accessibility testing of sites and apps you own or are
allowed to test. Changes aimed at getting around bot detection, CAPTCHAs or
rate limits, or at posing as real people on services, won't be accepted. See
the [Scope](README.md#scope) section of the README.

## License

By contributing, you agree that your contributions are licensed under the
[MIT License](LICENSE).

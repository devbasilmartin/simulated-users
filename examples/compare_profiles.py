"""Run the same sign-up task as each built-in profile and compare.

    python examples/compare_profiles.py            # fast, simulated time
    python examples/compare_profiles.py --speak    # print speech as it happens
    python examples/compare_profiles.py --real 4   # real waits, 4x faster than life
    python examples/compare_profiles.py --report out.html   # or out.json, for CI
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from simulated_users import BUILTIN_PROFILES, PrintSpeech, RealClock, VirtualClock, audit, write_report
from simulated_users.run_report import assemble_report, user_entry
from simulated_users.session import user_session

PAGE = (Path(__file__).parent / "signup.html").resolve().as_uri()


def run(profile_name: str, speak: bool, real: float | None, headed: bool):
    clock = RealClock(speedup=real) if real else VirtualClock()
    speech = PrintSpeech() if speak else None
    profile = BUILTIN_PROFILES[profile_name].with_seed(42)

    with user_session(PAGE, profile, speech=speech, clock=clock, headless=not headed) as user:
        if speak:
            print(f"\n=== {profile.name}: {profile.description}")
        user.sr.read_title()
        user.fill("Full name", "Ada Lovelace")
        user.fill("Email", "ada@example.org")
        user.fill("Library card", "12345678")
        user.check("agree to the terms")
        user.press("Create account")
        return user.report, audit(user.sr.title, user.sr.items), user.sr.transcript


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--profiles", nargs="*", default=list(BUILTIN_PROFILES))
    ap.add_argument("--speak", action="store_true", help="print each announcement")
    ap.add_argument("--real", type=float, metavar="SPEEDUP", help="really wait, sped up by SPEEDUP")
    ap.add_argument("--report", metavar="PATH", help="write a report; format from extension (.html or .json)")
    ap.add_argument("--headed", action="store_true", help="show the browser window")
    args = ap.parse_args()

    entries = []
    for name in args.profiles:
        report, _, transcript = run(name, args.speak, args.real, args.headed)
        print(report.summary())
        entries.append(user_entry(report, transcript))

    # Audit the untouched page once.
    with user_session(PAGE, "expert") as user:
        page_title = user.sr.title
        issues = audit(page_title, user.sr.items)
    print("\nAccessibility issues on the page:")
    for issue in issues:
        heard = f'  (heard as: "{issue.heard_as}")' if issue.heard_as else ""
        print(f"  - [{issue.rule}] {issue.message}{heard}")

    if args.report:
        write_report(args.report, assemble_report(page_title, entries, issues))
        print(f"\nReport written to {args.report}")


if __name__ == "__main__":
    main()

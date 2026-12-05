# Roadmap

Where Simulated Users is heading. Each item is a GitHub issue; the issue has
the details and a "done when" line. Progress for each phase is on its
[milestone](https://github.com/devbasilmartin/simulated-users/milestones).
Ideas and help are welcome: see [CONTRIBUTING.md](CONTRIBUTING.md).

## 0.1: Ready to share (done)

- [x] Demo GIF in the README ([#4](https://github.com/devbasilmartin/simulated-users/issues/4))
- [x] Installable with pip ([#5](https://github.com/devbasilmartin/simulated-users/issues/5))
- [x] Contributing guide ([#6](https://github.com/devbasilmartin/simulated-users/issues/6))
- [x] This roadmap ([#3](https://github.com/devbasilmartin/simulated-users/issues/3))

## 0.2: Use it from other projects

Make simulated users easy to run from another project's test suite and CI.
[Milestone](https://github.com/devbasilmartin/simulated-users/milestone/1)

- [ ] A pytest fixture, so other projects can write "can a novice sign up?" tests ([#11](https://github.com/devbasilmartin/simulated-users/issues/11))
- [ ] HTML and JSON reports of each run, for CI ([#12](https://github.com/devbasilmartin/simulated-users/issues/12))
- [ ] Published on PyPI ([#13](https://github.com/devbasilmartin/simulated-users/issues/13))

## 0.3: Closer to real users

Check the simulation against a real screen reader, and cover more of WCAG and
more platforms.
[Milestone](https://github.com/devbasilmartin/simulated-users/milestone/2)

- [ ] Compare our transcript with what real NVDA says ([#14](https://github.com/devbasilmartin/simulated-users/issues/14))
- [ ] Audit rules for silent error messages and small targets, WCAG 2.5.8 ([#15](https://github.com/devbasilmartin/simulated-users/issues/15), a good first issue)
- [ ] A Linux backend using AT-SPI, the accessibility layer Orca reads ([#16](https://github.com/devbasilmartin/simulated-users/issues/16))

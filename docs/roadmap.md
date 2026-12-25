# Roadmap

## Milestone 1 — Web vertical slice (done in this repository)

Accounts and consent, child profiles, 3D Central City with touch and keyboard controls, the quest engine with three stage types, two worlds, six quests, mastery, badges, Lumi curated help, daily time limits, export and deletion, Docker Compose, CI.

Exit evidence: see [reports/vertical-slice-report.md](reports/vertical-slice-report.md).

## Milestone 2 — Web polish and playtesting (next)

- Playtest with at least 5 children per age band, supervised, with the consent of their parents.
- Quiet hours and a parent activity log.
- Kannada and Hindi content packs reviewed by native-speaking educators.
- Accessibility pass: contrast, text scaling, reduced motion.
- Performance: code-split the Three.js bundle and measure frame time on a mid-range phone browser.
- Security: move the parent token out of browser storage (HttpOnly cookie with CSRF protection).

## Milestone 3 — Android (in progress)

Status: Capacitor project created; debug build installs and runs on an emulator, and the play screen works on it. Release build, signing and physical-device tests are still open. See [android/README.md](android/README.md) and [reports/android-milestone-report.md](reports/android-milestone-report.md).

Preferred route (G-08): a Capacitor shell around the web build.

Steps:
1. Add the Capacitor Android project; run the web build inside it.
2. Measure against the targets below on two representative devices (one low-end, one mid-range). Record model, Android version and results.
3. Fix touch, back-button and lifecycle behaviour (pause on background, resume with the time limit intact).
4. Build a signed release bundle; store listing and child-app policy review.

Targets to validate (to be confirmed by the Founder before measurement):
- Playable at 30 fps on the mid-range device during city exploration.
- Cold start to the city within 6 seconds on Wi-Fi.
- App download under 60 MB.

Decision criteria for moving the Android client to Unity (G-08): if the targets above fail after reasonable optimisation, or if the scene needs more than the web renderer can deliver, a Unity client is built against the same API. The API and content do not change.

## Milestone 4 — Expansion

Remaining worlds from the catalogue, more mini-games, Creator Studio (moderated, visual blocks only), teacher portal, and any multiplayer (needs its own authoritative server design and its own ADR).

## Blocking items for any public use

Legal review for children's data; content review by educators and cultural reviewers; security review; the open items in [safety/child-safety.md](safety/child-safety.md).

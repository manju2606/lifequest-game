# Vertical slice report — web app, milestone 1

Scope agreed with the Founder: a new repository, ages 5–15, web app first, Android later.

## What was built

- **Backend (`apps/game-api`)**: parent accounts with versioned consent, child profiles with nickname and age rules, avatar options, parent-issued child sessions, server-enforced daily time, quest engine (visit, answer, collect), hints, mastery, adventure ledger, badges, progress summary, export, deletion of profiles and accounts. Alembic migration `6d19239c97d8`.
- **Content (`content/packs/lifequest-core-en-v1.json`)**: 2 worlds, 9 locations, 6 quests, 6 badges. Loaded and validated at startup.
- **Web app (`apps/game-web`)**: home, parent sign-in with consent, parent dashboard, 3D Central City (Three.js) with third-person controls, on-screen joystick and buttons, quest panel, answer dialog, Lumi panel, badges, avatar editor, time-up lock screen.
- **Infrastructure**: Dockerfiles, nginx with `/api` proxy, Compose with PostgreSQL, CI workflow.
- **Docs**: README, CLAUDE.md, architecture, API, child safety, content authoring, decisions, roadmap, audit reference.

## Verification

| Check | Command | Result |
|---|---|---|
| API and content tests (SQLite) | `python -m pytest -q` in `apps/game-api` | **31 passed** |
| Migration: upgrade, drift check, downgrade, upgrade | `alembic upgrade head`, `alembic check`, `alembic downgrade base` | Passed |
| Web typecheck | `npx tsc --noEmit` | Passed |
| Web production build | `npx vite build` | Passed (bundle 839 kB, 227 kB gzipped) |

| API tests on PostgreSQL 16 (fresh `lq_test` database) | `LQ_TEST_DATABASE_URL=... python -m pytest -q` | **31 passed** |
| Migration drift check inside the running container | `docker compose exec api alembic check` | No new upgrade operations |
| Docker Compose stack | `docker compose up -d --build` | postgres and api healthy; migration `6d19239c97d8` applied on start; web serves the build |
| End-to-end through nginx | register → login → add child → play token → accept → visit ×3 → badge | Quest completed, +20 XP, badge "First Steps" |
| Headless browser, play screen | `playwright-core` with Microsoft Edge, scripted in a scratch folder | Canvas renders at 1280×800; HUD and Lumi shown; keyboard movement and jump run; quest panel opens and starts a quest; **0 console errors** |

The browser check used Microsoft Edge driven by `playwright-core` because the Claude in Chrome extension was not connected. Screenshots were reviewed. They showed the buildings with labels, the trees and plaza, the character, the joystick and buttons, and the quest panel. The hair shape was corrected after the first screenshot.

## Known limitations

- **Headless rendering only.** The 3D city was checked in headless Edge with software WebGL. Frame rate and touch behaviour on real phones are not measured.
- **No Android device test.** Milestone 3.
- **Bundle size**: Three.js dominates the 839 kB bundle. Code-splitting is planned.
- **Rate limiting** is in-process only.
- **Parent token in local storage**: acceptable for the slice, flagged for hardening.
- **English only.** Kannada and Hindi are not present.
- **Few quests**: 6 quests in two worlds, which is enough to test the engine, not to retain children.
- **Lumi curated only**: its responses cover the authored hints and a few fixed messages, not open questions.
- **Not reviewed** by educators, cultural reviewers or lawyers. See safety open items.

## Next recommended action

Run the Compose stack, then play the city with two or three children under supervision and record what confused them. Then start Milestone 2.

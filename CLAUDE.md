# CLAUDE.md — working agreements for LifeQuest Game

## Product

LifeQuest is a child-safe 3D learning adventure for ages 5–15. Parents own the accounts. Children play in short, supervised sessions. Learning mastery and adventure rewards are separate systems and must stay that way.

## Non-negotiable rules

1. **Children are not users of accounts.** A parent creates a child profile and starts a play session. Child tokens are short-lived and scoped to one child.
2. **The server decides outcomes.** Quest completion, rewards, mastery and time limits are computed by the API. The client only sends actions.
3. **Content is data.** Quests, worlds and locations live in `content/packs`. Adding content must not require engine code. The loader must refuse unreviewed or broken packs.
4. **No free text from children reaches anyone or anything.** No chat, no AI generation for children, no uploads. Nicknames are set by parents and validated.
5. **No purchases, advertising, loot boxes, gambling or pay-to-win** mechanics. Do not add them behind feature flags.
6. **Consent is versioned.** Changing the consent text means bumping `CONSENT_VERSION` in both `apps/game-api/app/services/accounts.py` and `apps/game-web/src/consent.ts`.
7. **Deletion and export must stay complete.** Any new table that stores child data must cascade from `child_profiles` or `parents` and appear in the export.
8. **Never claim a feature works without running it.** Report the command and its result.

## Architecture

- `apps/game-api/app/services`: business rules (quests, accounts, sessions, avatar validation, Lumi lines). Routers only parse, authorise, call a service, commit and return.
- `apps/game-api/app/content`: content schema and loader. Startup fails on an invalid pack.
- `apps/game-web/src/game`: rendering and movement only. No scoring or rules.
- SQLite for local use, PostgreSQL for Compose. Schema changes go through Alembic, and `alembic check` must pass.

## Testing

- API: `python -m pytest -q` in `apps/game-api` must pass before any change is reported done.
- Content: every new quest needs a test that it loads, and broken-pack tests stay green.
- Web: `npm run build` must pass. Play-mode behaviour on a real device is verified separately and must be recorded in the report.

## Git

Feature branches named `feature/<topic>`. Commit messages say why. Do not commit `.env`, databases or build output.

## Definition of done

Acceptance criteria written down; tests added and passing; docs updated (API, safety, content, decisions); a child-safety check done for anything child-visible; the report updated with real evidence.

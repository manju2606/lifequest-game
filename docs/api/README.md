# API reference (v1)

Base path `/api/v1`. Interactive docs at `/api/docs` when the API runs. Errors use `{"error": {"code", "message"}}`. Validation errors add `details`.

## Parents

| Method | Path | Purpose |
|---|---|---|
| POST | `/parents/register` | Create account. Requires `consent_version` (current: `2026-12-v1`) and `consent_accepted: true`. Password 12+ characters |
| POST | `/parents/login` | Sign in. Rate limited per address |
| GET | `/parents/me` | Current parent |
| DELETE | `/parents/me` | Delete account and every child profile (204) |
| GET | `/parents/children` | List child profiles |
| POST | `/parents/children` | Add child: `nickname`, `age` (5–15), optional `daily_limit_minutes` (10–120), consent fields |
| PATCH | `/parents/children/{id}` | Change `daily_limit_minutes` or `avatar` |
| DELETE | `/parents/children/{id}` | Delete child profile and all its data (204) |
| GET | `/parents/children/{id}/progress` | Adventure totals, mastery, badges, quest states, today's play time |
| GET | `/parents/children/{id}/export` | Everything stored about the child, as JSON |
| POST | `/parents/children/{id}/play-token` | Start a play session. Returns a child token |

Another parent's child returns `404 child_not_found`, the same answer as a missing child.

## Child (child token)

| Method | Path | Purpose |
|---|---|---|
| GET | `/child/me` | Profile, avatar, daily limit, today's time, Lumi greeting |
| GET | `/child/avatar-options` | Options and presets (no gendered fields) |
| PUT | `/child/avatar` | Save avatar. Unknown options return `422 invalid_avatar` |
| GET | `/child/world` | Worlds and locations visible at this age |
| GET | `/child/quests` | Quests for this age with status, prerequisites and the current step (no answers) |
| POST | `/child/quests/{id}/accept` | Start a quest. Prerequisites, age, and a limit of 3 active quests apply |
| POST | `/child/quests/{id}/actions` | `{type: visit|answer|collect, location?, choice?, item?}`. Returns `result`, `message`, rewards |
| POST | `/child/quests/{id}/hint` | Next curated hint for the current step |
| POST | `/child/help` | "I need help": points to a trusted adult. Stores nothing |
| GET | `/child/progress` | Totals, mastery, badges, quests |
| GET | `/child/session` | Time used and remaining today |
| POST | `/child/session/heartbeat` | `{seconds: 1–60}`. Returns `403 time_limit_reached` when the day's limit is used |

Action results: `not_yet`, `advanced`, `quest_completed`, `incorrect`, `collected`, `already_collected`, `not_part_of_this_step`.

## Health

`GET /api/v1/health` returns service status and the active content version.

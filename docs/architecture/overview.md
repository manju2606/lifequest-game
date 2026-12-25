# Architecture

```mermaid
flowchart LR
    Child[Child: web app in browser] -->|child token, 4 h max| Nginx[nginx]
    Parent[Parent: dashboard in browser] -->|parent token, 8 h max| Nginx
    Nginx -->|/api| API[game API: FastAPI]
    Nginx -->|static files| Web[built web app]
    API --> DB[(PostgreSQL / SQLite)]
    API --> Content[[content packs: JSON, validated at start]]
    Android[Android app: Capacitor shell, planned] -.-> Nginx
```

## Components

| Component | Responsibility |
|---|---|
| `game-web` | 3D city (Three.js), touch and keyboard input, quest UI, Lumi panel, parent dashboard |
| `game-api` | Accounts and consent, child profiles, quest engine, progress ledgers, play-time limits, export and deletion |
| `content/packs` | Worlds, locations, quests, badges. Versioned; validated before the API starts |
| PostgreSQL | All child data. Cascades from `parents` and `child_profiles` |

## Two token types

| Token | Issued by | Lifetime | Can call |
|---|---|---|---|
| Parent | `POST /parents/login` | 8 h | `/parents/*` only |
| Child | `POST /parents/children/{id}/play-token` | 4 h | `/child/*` only, for one child |

A token of one type is refused by the other type's routes (tested).

## Progress model

- **Quest progress** (`quest_progress`): one row per child and quest; holds the stage index, attempts and collected items. The quest version is recorded at start.
- **Adventure ledger** (`adventure_ledger`): append-only XP and star entries, one per completed quest.
- **Badges** (`achievements_earned`): unique per child and badge.
- **Mastery** (`mastery`): correct and attempted counts per skill. Written only by answer stages.
- **Play time** (`play_sessions`): seconds used per child per UTC day.

## Why server-authoritative

Client-side scoring is easy to tamper with and makes it harder to prove what a child did. The server validates each action against the content, so rewards and mastery can be trusted and audited.

## Redis

Not used yet. Sign-in rate limiting is in-process. Redis becomes useful when there are several API instances (shared rate limits) or real-time features, which are not planned for the first releases.

## Multiplayer

Not designed in this slice. When it is, it needs a separate authoritative realtime service. Redis is not a game server.

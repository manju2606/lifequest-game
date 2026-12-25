# Relationship to the earlier audit

The LADO repository (`LifeQuest` folder) contains an audit of an earlier LifeQuest specification, with migration and risk documents under `docs/game-evolution/audit/`. That audit found no existing game code. This repository is the new game codebase.

Points carried over from the audit:
- Child-safety and consent model (risk R-03) — implemented as versioned consent and parent-controlled sessions.
- Lumi must be curated (risk R-07) — implemented.
- Content as data (catalogue sections 37 and the brief) — implemented.
- Culture review and legal review remain open (R-08, R-03) — see [safety/child-safety.md](safety/child-safety.md).

Points changed:
- Age band is 5–15 (G-02), not 6–12 with a preschool track.
- The first client is the web app (G-01), not Unity.

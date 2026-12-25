# Content authoring

Content lives in `content/packs/*.json`. Exactly one pack is active in this release. The API refuses to start if the pack is invalid, and the error names the file and the problem.

## Shape

- `worlds`: id, name, description, `min_age`, `max_age` (5–15).
- `locations`: id, name, `kind` (`building`, `landmark`, `portal`, `pickup`), position `x`/`z` in metres (-100..100), colour, description. Portals need `world_id`. Pickups need `item`.
- `quests`: id, version, title, `world_id`, age range (inside the world's range), difficulty 1–3, objectives, `prerequisites` (other quest ids), `skills`, `stages`, `rewards` (xp ≤ 200, stars ≤ 10, optional badge), `safety: "SAFE"`.
- `stages`: each has id, type, prompt and **at least one hint**.
  - `visit`: `target` is a location id.
  - `answer`: `question` with 2–4 options, `correct` index, `skill`, `explain_correct`, `explain_wrong`.
  - `collect`: `items` (pickup item ids), `count` ≤ number of items.
- `achievements`: id, name, description.

## Rules the loader enforces

- Ids are unique. Every reference resolves (world, location, item, prerequisite, badge).
- Quest age range sits inside its world's range.
- Prerequisites contain no cycles and no self-reference.
- Every stage has hints. Answer indices are within range.
- Every collect item is placed exactly once.
- `safety` must be `SAFE`.

Run the content tests after editing: `python -m pytest -q tests/test_content.py`.

## Adding a quest

1. Add the quest to the pack with a new id and `version: 1`.
2. Add a badge if it rewards one.
3. Check the age range and the world.
4. Write hints that guide without giving the answer away.
5. Run the tests. The API lists the quest for the right ages automatically.

## Languages

The pack declares `language: "en"`. Kannada and Hindi will be separate packs that mirror the same ids, reviewed by a native-speaking educator. Child-visible text must not be machine-translated without review.

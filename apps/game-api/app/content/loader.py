"""Loads and cross-validates content packs at startup. An invalid pack stops the server."""

import json
from dataclasses import dataclass, field
from pathlib import Path

from pydantic import ValidationError

from app.content.models import ContentPack, Quest


class ContentError(RuntimeError):
    pass


@dataclass
class Registry:
    pack: ContentPack
    worlds: dict[str, object] = field(default_factory=dict)
    locations: dict[str, object] = field(default_factory=dict)
    quests: dict[str, Quest] = field(default_factory=dict)
    achievements: dict[str, object] = field(default_factory=dict)
    items_to_location: dict[str, str] = field(default_factory=dict)

    @property
    def version(self) -> str:
        return f"{self.pack.pack_id}@{self.pack.version}"

    def quests_for_age(self, age: int) -> list[Quest]:
        return [q for q in self.quests.values() if q.min_age <= age <= q.max_age]


def validate_pack(pack: ContentPack) -> Registry:
    """Cross-reference checks that the per-field schema cannot express."""
    worlds = {w.id: w for w in pack.worlds}
    if len(worlds) != len(pack.worlds):
        raise ContentError("duplicate world id")
    locations = {loc.id: loc for loc in pack.locations}
    if len(locations) != len(pack.locations):
        raise ContentError("duplicate location id")
    quests = {q.id: q for q in pack.quests}
    if len(quests) != len(pack.quests):
        raise ContentError("duplicate quest id")
    achievements = {a.id: a for a in pack.achievements}
    if len(achievements) != len(pack.achievements):
        raise ContentError("duplicate achievement id")

    items: dict[str, str] = {}
    for loc in pack.locations:
        if loc.world_id and loc.world_id not in worlds:
            raise ContentError(f"location {loc.id}: unknown world {loc.world_id}")
        if loc.kind == "pickup":
            if loc.item in items:
                raise ContentError(f"item {loc.item} placed twice")
            items[loc.item] = loc.id

    for quest in pack.quests:
        world = worlds.get(quest.world_id)
        if world is None:
            raise ContentError(f"quest {quest.id}: unknown world {quest.world_id}")
        if quest.min_age < world.min_age or quest.max_age > world.max_age:
            raise ContentError(f"quest {quest.id}: age range outside world {world.id}")
        for prereq in quest.prerequisites:
            if prereq not in quests:
                raise ContentError(f"quest {quest.id}: unknown prerequisite {prereq}")
            if prereq == quest.id:
                raise ContentError(f"quest {quest.id}: cannot require itself")
        if quest.rewards.achievement and quest.rewards.achievement not in achievements:
            raise ContentError(f"quest {quest.id}: unknown achievement {quest.rewards.achievement}")
        stage_ids = [s.id for s in quest.stages]
        if len(set(stage_ids)) != len(stage_ids):
            raise ContentError(f"quest {quest.id}: duplicate stage id")
        for stage in quest.stages:
            if stage.type == "visit" and stage.target not in locations:
                raise ContentError(f"quest {quest.id}/{stage.id}: unknown location {stage.target}")
            if stage.type == "collect":
                unknown = [i for i in stage.items if i not in items]
                if unknown:
                    raise ContentError(f"quest {quest.id}/{stage.id}: no pickup for items {unknown}")

    # Prerequisite cycles would make quests unreachable.
    state: dict[str, int] = {}

    def visit(qid: str) -> None:
        if state.get(qid) == 1:
            raise ContentError(f"prerequisite cycle through {qid}")
        if state.get(qid) == 2:
            return
        state[qid] = 1
        for p in quests[qid].prerequisites:
            visit(p)
        state[qid] = 2

    for qid in quests:
        visit(qid)

    return Registry(pack=pack, worlds=worlds, locations=locations, quests=quests,
                    achievements=achievements, items_to_location=items)


def load_registry(pack_dir: Path) -> Registry:
    files = sorted(pack_dir.glob("*.json"))
    if not files:
        raise ContentError(f"no content packs found in {pack_dir}")
    registries: list[Registry] = []
    for path in files:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            pack = ContentPack.model_validate(data)
        except (json.JSONDecodeError, ValidationError) as exc:
            raise ContentError(f"{path.name}: {exc}") from exc
        registries.append(validate_pack(pack))
    if len(registries) != 1:
        # One active pack per language/version is enforced here until pack merging exists.
        raise ContentError("exactly one content pack must be active in this release")
    return registries[0]

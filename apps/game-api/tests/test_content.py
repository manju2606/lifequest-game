"""Content validation: the loader must refuse packs a child could reach broken, unsafe or out of age range."""

import copy
import json
from pathlib import Path

import pytest

from app.content.loader import ContentError, load_registry, validate_pack
from app.content.models import ContentPack

PACK_DIR = Path(__file__).resolve().parents[3] / "content" / "packs"


def _data():
    return copy.deepcopy(json.loads((PACK_DIR / "lifequest-core-en-v1.json").read_text(encoding="utf-8")))


def _set_prereqs_cycle(d):
    d["quests"][0]["prerequisites"] = ["star-coin-hunt"]
    d["quests"][1]["prerequisites"] = ["welcome-to-city"]


def _duplicate_location(d):
    d["locations"].append(dict(d["locations"][0]))


BROKEN = [
    (lambda d: d["quests"][0]["stages"][0].update(target="nowhere"), "unknown location"),
    (lambda d: d["quests"][1].update(prerequisites=["ghost-quest"]), "unknown prerequisite"),
    (lambda d: d["quests"][0].update(prerequisites=["welcome-to-city"]), "cannot require itself"),
    (_set_prereqs_cycle, "prerequisite cycle"),
    (lambda d: d["worlds"][1].update(min_age=8), "outside world"),
    (lambda d: d["quests"][3]["stages"][0]["question"].update(correct=9), "correct index"),
    (lambda d: d["quests"][3]["stages"][0].update(hints=[]), "hints"),
    (lambda d: d["quests"][0].update(safety="UNREVIEWED"), "safety"),
    (lambda d: d["quests"][0]["rewards"].update(achievement="does-not-exist"), "unknown achievement"),
    (_duplicate_location, "duplicate location"),
    (lambda d: d["locations"][6].update(item="star-coin-2"), "placed twice"),
    (lambda d: d["quests"][1]["stages"][0].update(items=["star-coin-1", "star-coin-2", "ghost-coin"]), "no pickup"),
]


@pytest.mark.parametrize("mutate, message", BROKEN, ids=[m for _, m in BROKEN])
def test_broken_packs_are_rejected(mutate, message):
    data = _data()
    mutate(data)
    with pytest.raises((ContentError, ValueError)) as excinfo:
        validate_pack(ContentPack.model_validate(data))
    assert message in str(excinfo.value)


def test_shipped_pack_loads_and_is_child_safe():
    registry = load_registry(PACK_DIR)
    assert registry.version == "lifequest-core@1.0.0"
    assert len(registry.quests) == 6
    for quest in registry.quests.values():
        assert 5 <= quest.min_age <= quest.max_age <= 15
        assert quest.safety == "SAFE"
        assert all(stage.hints for stage in quest.stages)

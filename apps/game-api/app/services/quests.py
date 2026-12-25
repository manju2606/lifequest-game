"""Quest engine: the server decides every outcome. The client only sends actions.

A quest is a list of stages. Stage types:
  visit    - the child reaches a location (action: visit, location)
  answer   - the child answers a question (action: answer, choice)
  collect  - the child gathers items (action: collect, item)
Every stage has curated hints; wrong answers never cost stars or XP.
"""

import json
from dataclasses import dataclass

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.content.loader import Registry
from app.content.models import Quest, Stage
from app.core.errors import DomainError
from app.core.time import utcnow
from app.db.session import new_id
from app.models import Achievement, ChildProfile, LedgerEntry, Mastery, QuestProgress

MAX_ACTIVE_QUESTS = 3


@dataclass
class Outcome:
    result: str
    message: str
    completed: bool = False
    next_prompt: str | None = None
    rewards: dict | None = None
    new_achievements: list[str] | None = None


def _progress(db: Session, child: ChildProfile, quest_id: str) -> QuestProgress | None:
    return db.scalar(select(QuestProgress).where(QuestProgress.child_id == child.id,
                                                QuestProgress.quest_id == quest_id))


def _completed_ids(db: Session, child: ChildProfile) -> set[str]:
    return set(db.scalars(select(QuestProgress.quest_id).where(
        QuestProgress.child_id == child.id, QuestProgress.status == "COMPLETED")).all())


def visible_quests(registry: Registry, age: int) -> list[Quest]:
    return sorted(registry.quests_for_age(age), key=lambda q: (q.world_id, q.id))


def _current_view(quest: Quest, row: QuestProgress) -> dict:
    """What the child is asked to do now. The correct answer is never included."""
    stage = quest.stages[row.stage_index]
    view = {"stage_id": stage.id, "type": stage.type, "prompt": stage.prompt, "question": None,
            "collected": 0, "needed": None, "target": stage.target if stage.type == "visit" else None}
    if stage.type == "answer":
        view["question"] = {"prompt": stage.question.prompt, "options": stage.question.options}
    if stage.type == "collect":
        view["collected"] = len(json.loads(row.collected_json))
        view["needed"] = stage.count
    return view


def quest_states(db: Session, registry: Registry, child: ChildProfile) -> list[dict]:
    done = _completed_ids(db, child)
    progress = {p.quest_id: p for p in db.scalars(select(QuestProgress).where(QuestProgress.child_id == child.id)).all()}
    states = []
    for quest in visible_quests(registry, child.age):
        row = progress.get(quest.id)
        if row is not None:
            status = row.status
        else:
            missing = [p for p in quest.prerequisites if p not in done]
            status = "LOCKED" if missing else "AVAILABLE"
        states.append({
            "id": quest.id, "title": quest.title, "world_id": quest.world_id, "difficulty": quest.difficulty,
            "objectives": quest.objectives, "status": status,
            "stage_index": row.stage_index if row else 0,
            "stage_count": len(quest.stages),
            "missing_prerequisites": [p for p in quest.prerequisites if p not in done] if row is None else [],
            "current": _current_view(quest, row) if row is not None and row.status == "ACTIVE" else None,
        })
    return states


def ensure_time_left(db: Session, child: ChildProfile) -> None:
    from app.services.sessions import remaining_seconds
    if remaining_seconds(db, child) <= 0:
        raise DomainError(403, "time_limit_reached", "Today's play time is finished. See you tomorrow!")


def accept(db: Session, registry: Registry, child: ChildProfile, quest_id: str) -> QuestProgress:
    ensure_time_left(db, child)
    quest = registry.quests.get(quest_id)
    if quest is None or not quest.min_age <= child.age <= quest.max_age:
        raise DomainError(404, "quest_not_found", "Quest not available for this profile")
    if _progress(db, child, quest_id) is not None:
        raise DomainError(409, "quest_already_started", "This quest is already started or completed")
    done = _completed_ids(db, child)
    missing = [p for p in quest.prerequisites if p not in done]
    if missing:
        raise DomainError(409, "quest_locked", f"Finish {', '.join(missing)} first")
    active = db.scalar(select(func.count()).select_from(QuestProgress).where(
        QuestProgress.child_id == child.id, QuestProgress.status == "ACTIVE")) or 0
    if active >= MAX_ACTIVE_QUESTS:
        raise DomainError(409, "too_many_active_quests", f"You can have {MAX_ACTIVE_QUESTS} quests at a time")
    row = QuestProgress(id=new_id(), child_id=child.id, quest_id=quest.id, quest_version=quest.version,
                        status="ACTIVE", stage_index=0, stage_attempts=0, collected_json="[]",
                        started_at=utcnow())
    db.add(row)
    db.flush()
    return row


def _current_stage(registry: Registry, quest_id: str, row: QuestProgress) -> tuple[Quest, Stage]:
    quest = registry.quests[quest_id]
    return quest, quest.stages[row.stage_index]


def _advance(db: Session, registry: Registry, child: ChildProfile, row: QuestProgress, quest: Quest) -> Outcome:
    row.stage_index += 1
    row.stage_attempts = 0
    row.collected_json = "[]"
    if row.stage_index < len(quest.stages):
        return Outcome(result="advanced", message="Nice work! On to the next step.",
                       next_prompt=quest.stages[row.stage_index].prompt)
    row.status = "COMPLETED"
    row.completed_at = utcnow()
    rewards = {"xp": quest.rewards.xp, "stars": quest.rewards.stars}
    db.add(LedgerEntry(id=new_id(), child_id=child.id, kind="XP", amount=quest.rewards.xp,
                       source=f"quest:{quest.id}", created_at=utcnow()))
    if quest.rewards.stars:
        db.add(LedgerEntry(id=new_id(), child_id=child.id, kind="STAR", amount=quest.rewards.stars,
                           source=f"quest:{quest.id}", created_at=utcnow()))
    new_achievements: list[str] = []
    ach = quest.rewards.achievement
    if ach and not db.scalar(select(Achievement.id).where(Achievement.child_id == child.id,
                                                          Achievement.achievement_id == ach)):
        db.add(Achievement(id=new_id(), child_id=child.id, achievement_id=ach, awarded_at=utcnow()))
        new_achievements.append(ach)
    return Outcome(result="quest_completed", message=f"Quest complete: {quest.title}!", completed=True,
                   rewards=rewards, new_achievements=new_achievements)


def _mastery(db: Session, child: ChildProfile, skill: str, correct: bool) -> None:
    row = db.scalar(select(Mastery).where(Mastery.child_id == child.id, Mastery.skill == skill))
    if row is None:
        row = Mastery(id=new_id(), child_id=child.id, skill=skill, correct=0, attempted=0)
        db.add(row)
    row.attempted += 1
    if correct:
        row.correct += 1


def act(db: Session, registry: Registry, child: ChildProfile, quest_id: str, action: dict) -> Outcome:
    ensure_time_left(db, child)
    row = _progress(db, child, quest_id)
    if row is None or row.status != "ACTIVE":
        raise DomainError(409, "quest_not_active", "Start this quest first")
    quest, stage = _current_stage(registry, quest_id, row)
    kind = action.get("type")

    if stage.type == "visit":
        if kind != "visit":
            raise DomainError(422, "action_not_valid", "This step needs a visit")
        if action.get("location") != stage.target:
            return Outcome(result="not_yet", message="Not quite there yet. Keep exploring!")
        place = registry.locations[stage.target].name
        outcome = _advance(db, registry, child, row, quest)
        outcome.message = f"You reached the {place}! " + outcome.message
        return outcome

    if stage.type == "answer":
        if kind != "answer":
            raise DomainError(422, "action_not_valid", "This step needs an answer")
        choice = action.get("choice")
        if not isinstance(choice, int) or not 0 <= choice < len(stage.question.options):
            raise DomainError(422, "invalid_choice", "Choose one of the options")
        correct = choice == stage.question.correct
        _mastery(db, child, stage.question.skill, correct)
        if not correct:
            row.stage_attempts += 1
            return Outcome(result="incorrect", message=stage.question.explain_wrong)
        outcome = _advance(db, registry, child, row, quest)
        outcome.message = stage.question.explain_correct + " " + outcome.message
        return outcome

    if stage.type == "collect":
        if kind != "collect":
            raise DomainError(422, "action_not_valid", "This step needs a pickup")
        item = action.get("item")
        if item not in stage.items:
            return Outcome(result="not_part_of_this_step", message="That is not needed for this quest.")
        collected = json.loads(row.collected_json)
        if item in collected:
            return Outcome(result="already_collected", message="You already have that one!")
        collected.append(item)
        row.collected_json = json.dumps(collected)
        if len(collected) < stage.count:
            return Outcome(result="collected", message=f"Got it! {stage.count - len(collected)} more to find.")
        outcome = _advance(db, registry, child, row, quest)
        outcome.message = "You found them all! " + outcome.message
        return outcome

    raise DomainError(500, "unknown_stage", "Unknown stage type")


def hint(db: Session, registry: Registry, child: ChildProfile, quest_id: str) -> str:
    row = _progress(db, child, quest_id)
    if row is None or row.status != "ACTIVE":
        raise DomainError(409, "quest_not_active", "Start this quest first")
    _, stage = _current_stage(registry, quest_id, row)
    index = min(row.stage_attempts, len(stage.hints) - 1)
    return stage.hints[index]


def adventure_totals(db: Session, child: ChildProfile) -> dict:
    totals = {"XP": 0, "STAR": 0}
    for kind, amount in db.execute(select(LedgerEntry.kind, func.sum(LedgerEntry.amount))
                                   .where(LedgerEntry.child_id == child.id).group_by(LedgerEntry.kind)).all():
        totals[kind] = int(amount or 0)
    return {"xp": totals["XP"], "stars": totals["STAR"]}


def mastery_view(db: Session, child: ChildProfile) -> list[dict]:
    rows = db.scalars(select(Mastery).where(Mastery.child_id == child.id).order_by(Mastery.skill)).all()
    return [{"skill": r.skill, "correct": r.correct, "attempted": r.attempted,
             "accuracy": round(r.correct / r.attempted, 2) if r.attempted else None} for r in rows]


def achievements_view(db: Session, registry: Registry, child: ChildProfile) -> list[dict]:
    rows = db.scalars(select(Achievement).where(Achievement.child_id == child.id)).all()
    out = []
    for r in rows:
        meta = registry.achievements.get(r.achievement_id)
        out.append({"id": r.achievement_id, "name": meta.name if meta else r.achievement_id,
                    "description": meta.description if meta else "", "awarded_at": r.awarded_at.isoformat()})
    return sorted(out, key=lambda a: a["awarded_at"])

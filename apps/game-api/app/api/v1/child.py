from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import current_child, registry_of
from app.content.loader import Registry
from app.db.session import get_db
from app.models import ChildProfile
from app.schemas import ActionIn, AvatarIn, HeartbeatIn, HelpOut, HintOut, OutcomeOut
from app.services import accounts, quests
from app.services.avatar import HAIR_COLOURS, PRESETS
from app.services.avatar import ACCESSORIES, BOTTOM_STYLES, HAIR_STYLES, SKIN_TONES, TOP_COLOURS
from app.services.lumi import GREETING, HELP_TRUSTED_ADULT, MEDICAL_OR_UNSAFE_NOTE
from app.services.sessions import heartbeat, status as session_status

router = APIRouter(prefix="/child", tags=["child"])


@router.get("/me")
def me(child: ChildProfile = Depends(current_child), db: Session = Depends(get_db)):
    return {"id": child.id, "nickname": child.nickname, "age": child.age,
            "avatar": accounts.avatar_of(child), "daily_limit_minutes": child.daily_limit_minutes,
            "today": session_status(db, child), "lumi": GREETING}


@router.get("/avatar-options")
def avatar_options():
    return {"skin": SKIN_TONES, "hair": HAIR_STYLES, "hair_colour": HAIR_COLOURS, "top": TOP_COLOURS,
            "bottom": BOTTOM_STYLES, "accessory": ACCESSORIES, "presets": PRESETS}


@router.put("/avatar")
def set_avatar(payload: AvatarIn, child: ChildProfile = Depends(current_child), db: Session = Depends(get_db)):
    avatar = accounts.set_avatar(child, payload.model_dump())
    db.commit()
    return {"avatar": avatar}


@router.get("/world")
def world(child: ChildProfile = Depends(current_child), registry: Registry = Depends(registry_of)):
    visible_worlds = [w for w in registry.worlds.values() if w.min_age <= child.age <= w.max_age]
    visible_ids = {w.id for w in visible_worlds}
    locations = [loc for loc in registry.locations.values()
                 if loc.kind != "portal" or loc.world_id in visible_ids]
    return {
        "worlds": [w.model_dump() for w in visible_worlds],
        "locations": [loc.model_dump() for loc in locations],
    }


@router.get("/quests")
def list_quests(child: ChildProfile = Depends(current_child), db: Session = Depends(get_db),
                registry: Registry = Depends(registry_of)):
    return quests.quest_states(db, registry, child)


@router.post("/quests/{quest_id}/accept", status_code=201)
def accept(quest_id: str, child: ChildProfile = Depends(current_child), db: Session = Depends(get_db),
           registry: Registry = Depends(registry_of)):
    row = quests.accept(db, registry, child, quest_id)
    db.commit()
    stage = registry.quests[quest_id].stages[row.stage_index]
    return {"quest_id": quest_id, "status": row.status, "stage_index": row.stage_index, "prompt": stage.prompt}


@router.post("/quests/{quest_id}/actions", response_model=OutcomeOut)
def action(quest_id: str, payload: ActionIn, child: ChildProfile = Depends(current_child),
           db: Session = Depends(get_db), registry: Registry = Depends(registry_of)):
    outcome = quests.act(db, registry, child, quest_id, payload.model_dump(exclude_none=True))
    db.commit()
    return OutcomeOut(result=outcome.result, message=outcome.message, completed=outcome.completed,
                      next_prompt=outcome.next_prompt, rewards=outcome.rewards,
                      new_achievements=outcome.new_achievements)


@router.post("/quests/{quest_id}/hint", response_model=HintOut)
def hint(quest_id: str, child: ChildProfile = Depends(current_child), db: Session = Depends(get_db),
         registry: Registry = Depends(registry_of)):
    return HintOut(hint=quests.hint(db, registry, child, quest_id))


@router.post("/help", response_model=HelpOut)
def help_request():
    """Lumi cannot answer personal or unsafe questions. The child is pointed to a trusted adult.
    No message text is recorded."""
    return HelpOut(message=HELP_TRUSTED_ADULT, note=MEDICAL_OR_UNSAFE_NOTE)


@router.get("/progress")
def progress(child: ChildProfile = Depends(current_child), db: Session = Depends(get_db),
             registry: Registry = Depends(registry_of)):
    return {
        "adventure": quests.adventure_totals(db, child),
        "mastery": quests.mastery_view(db, child),
        "achievements": quests.achievements_view(db, registry, child),
        "quests": quests.quest_states(db, registry, child),
    }


@router.get("/session")
def session(child: ChildProfile = Depends(current_child), db: Session = Depends(get_db)):
    return session_status(db, child)


@router.post("/session/heartbeat")
def session_heartbeat(payload: HeartbeatIn, child: ChildProfile = Depends(current_child), db: Session = Depends(get_db)):
    result = heartbeat(db, child, payload.seconds)
    db.commit()
    return result

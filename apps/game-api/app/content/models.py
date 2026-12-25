"""Content pack schema. Packs are data: adding a quest or world never requires engine code changes."""

from typing import Literal

from pydantic import BaseModel, Field, model_validator

LocationKind = Literal["building", "portal", "landmark", "pickup"]
StageType = Literal["visit", "answer", "collect"]


class Location(BaseModel):
    id: str = Field(pattern=r"^[a-z][a-z0-9-]{1,59}$")
    name: str = Field(min_length=2, max_length=60)
    kind: LocationKind
    x: float = Field(ge=-100, le=100)
    z: float = Field(ge=-100, le=100)
    color: str = Field(pattern=r"^#[0-9a-fA-F]{6}$")
    description: str = Field(min_length=5, max_length=200)
    world_id: str | None = None  # portals only: the world they open
    item: str | None = None  # pickups only: the item id a quest can collect

    @model_validator(mode="after")
    def _kind_fields(self):
        if self.kind == "portal" and not self.world_id:
            raise ValueError(f"portal {self.id} needs world_id")
        if self.kind == "pickup" and not self.item:
            raise ValueError(f"pickup {self.id} needs item")
        return self


class World(BaseModel):
    id: str = Field(pattern=r"^[a-z][a-z0-9-]{1,59}$")
    name: str = Field(min_length=2, max_length=60)
    description: str = Field(min_length=5, max_length=300)
    min_age: int = Field(ge=5, le=15)
    max_age: int = Field(ge=5, le=15)

    @model_validator(mode="after")
    def _age_order(self):
        if self.min_age > self.max_age:
            raise ValueError(f"world {self.id}: min_age > max_age")
        return self


class Question(BaseModel):
    prompt: str = Field(min_length=5, max_length=300)
    options: list[str] = Field(min_length=2, max_length=4)
    correct: int = Field(ge=0)
    skill: str = Field(pattern=r"^[a-z][a-z-]{1,39}$")
    explain_correct: str = Field(min_length=5, max_length=300)
    explain_wrong: str = Field(min_length=5, max_length=300)

    @model_validator(mode="after")
    def _correct_in_range(self):
        if self.correct >= len(self.options):
            raise ValueError("correct index outside options")
        return self


class Stage(BaseModel):
    id: str = Field(pattern=r"^[a-z][a-z0-9-]{1,59}$")
    type: StageType
    prompt: str = Field(min_length=5, max_length=300)
    target: str | None = None  # visit: location id
    question: Question | None = None  # answer
    items: list[str] | None = None  # collect: item ids
    count: int | None = Field(default=None, ge=1, le=20)  # collect: how many to gather
    hints: list[str] = Field(min_length=1, max_length=5)  # every stage has curated help

    @model_validator(mode="after")
    def _type_fields(self):
        if self.type == "visit" and not self.target:
            raise ValueError(f"stage {self.id}: visit needs target")
        if self.type == "answer" and self.question is None:
            raise ValueError(f"stage {self.id}: answer needs question")
        if self.type == "collect" and (not self.items or not self.count or self.count > len(self.items)):
            raise ValueError(f"stage {self.id}: collect needs items and count <= len(items)")
        return self


class Rewards(BaseModel):
    xp: int = Field(ge=0, le=200)
    stars: int = Field(ge=0, le=10)
    achievement: str | None = None


class Quest(BaseModel):
    id: str = Field(pattern=r"^[a-z][a-z0-9-]{1,59}$")
    version: int = Field(ge=1)
    title: str = Field(min_length=3, max_length=80)
    world_id: str
    min_age: int = Field(ge=5, le=15)
    max_age: int = Field(ge=5, le=15)
    difficulty: int = Field(ge=1, le=3)
    objectives: list[str] = Field(min_length=1, max_length=5)
    prerequisites: list[str] = Field(default_factory=list)
    skills: list[str] = Field(default_factory=list)
    stages: list[Stage] = Field(min_length=1, max_length=10)
    rewards: Rewards
    safety: Literal["SAFE"] = "SAFE"  # only reviewed, child-safe content is loadable

    @model_validator(mode="after")
    def _age_order(self):
        if self.min_age > self.max_age:
            raise ValueError(f"quest {self.id}: min_age > max_age")
        return self


class Achievement(BaseModel):
    id: str = Field(pattern=r"^[a-z][a-z0-9-]{1,59}$")
    name: str = Field(min_length=3, max_length=60)
    description: str = Field(min_length=5, max_length=200)


class ContentPack(BaseModel):
    pack_id: str = Field(pattern=r"^[a-z][a-z0-9-]{1,59}$")
    version: str = Field(min_length=1, max_length=20)
    language: Literal["en"]  # Kannada and Hindi are added as translated packs; see docs/content
    worlds: list[World] = Field(min_length=1)
    locations: list[Location] = Field(min_length=1)
    quests: list[Quest] = Field(min_length=1)
    achievements: list[Achievement] = Field(default_factory=list)

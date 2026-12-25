"""Avatar options and validation.

Presentation options are deliberately not gendered. Skin tones cover a broad range; hair and
clothing are general-purpose. Cosmetic choices never affect learning mastery.
"""

import re

from app.core.errors import DomainError

SKIN_TONES = ["light", "light-medium", "medium", "medium-dark", "dark", "deep"]
HAIR_STYLES = ["short", "curly", "straight", "braids", "bun", "afro", "wavy", "none"]
HAIR_COLOURS = ["black", "brown", "auburn", "blonde", "blue", "purple"]
TOP_COLOURS = ["#e4644f", "#2fb3c9", "#3fae5a", "#f2a33a", "#7b5cff", "#ffd23f", "#ffffff", "#333344"]
BOTTOM_STYLES = ["jeans", "shorts", "skirt", "joggers", "dungarees"]
ACCESSORIES = ["none", "cap", "backpack", "glasses", "scarf"]

PRESETS: dict[str, dict[str, str]] = {
    "explorer": {"skin": "medium", "hair": "curly", "hair_colour": "black", "top": "#3fae5a", "bottom": "jeans", "accessory": "backpack"},
    "artist": {"skin": "light-medium", "hair": "bun", "hair_colour": "auburn", "top": "#7b5cff", "bottom": "skirt", "accessory": "none"},
    "scientist": {"skin": "deep", "hair": "afro", "hair_colour": "black", "top": "#2fb3c9", "bottom": "dungarees", "accessory": "glasses"},
    "athlete": {"skin": "medium-dark", "hair": "braids", "hair_colour": "brown", "top": "#e4644f", "bottom": "shorts", "accessory": "cap"},
}

DEFAULT_AVATAR = PRESETS["explorer"]
_ALLOWED = {
    "skin": SKIN_TONES,
    "hair": HAIR_STYLES,
    "hair_colour": HAIR_COLOURS,
    "top": TOP_COLOURS,
    "bottom": BOTTOM_STYLES,
    "accessory": ACCESSORIES,
}
NICKNAME = re.compile(r"^[A-Za-z]+(?: [A-Za-z]+)*$")
_BLOCKED_WORDS = ("http", "www", "@", ".com")


def validate_avatar(avatar: dict[str, str]) -> dict[str, str]:
    if set(avatar) != set(_ALLOWED):
        raise DomainError(422, "invalid_avatar", "Avatar must set exactly: " + ", ".join(sorted(_ALLOWED)))
    for key, value in avatar.items():
        if value not in _ALLOWED[key]:
            raise DomainError(422, "invalid_avatar", f"'{value}' is not an option for {key}")
    return {k: avatar[k] for k in sorted(avatar)}


def validate_nickname(nickname: str) -> str:
    cleaned = " ".join(nickname.split())
    if not 2 <= len(cleaned) <= 20 or not NICKNAME.match(cleaned):
        raise DomainError(422, "invalid_nickname", "Nickname: 2–20 letters and spaces only, no numbers or symbols")
    if any(word in cleaned.lower() for word in _BLOCKED_WORDS):
        raise DomainError(422, "invalid_nickname", "Nickname cannot contain links or contact details")
    return cleaned

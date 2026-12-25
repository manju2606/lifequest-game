# Child safety and privacy

This document states what the product does. It is not legal advice. **A qualified legal review is required before real children use the service** (see the open items at the end).

## Principles

1. Parents are the account holders. Children do not create accounts.
2. Collect the least data that makes the game work.
3. No communication between children or with strangers.
4. The game never generates open text for children.
5. Time limits are enforced by the server.
6. Parents can see, export and delete everything.

## Data collected

| Data | Why | Where | Kept until |
|---|---|---|---|
| Parent email and password hash | Sign-in | `parents` | Account deleted |
| Consent version and time | Proof of consent | `consents` | Account deleted |
| Child nickname (letters and spaces, 2–20) | Display | `child_profiles` | Profile deleted |
| Child age (5–15) | Age-appropriate content | `child_profiles` | Profile deleted |
| Avatar choices | Appearance | `child_profiles` | Profile deleted |
| Quest, badge, XP, star and mastery records | Learning progress shown to the parent | progress tables | Profile deleted |
| Seconds played per day | Time limits | `play_sessions` | Profile deleted |

Not collected: surname, date of birth, photos, voice, location, contacts, device identifiers, free-text messages.

Lumi help requests store nothing. The request is answered with a fixed message.

## Nickname rules

Letters and single spaces only. 2–20 characters. Words that look like links or contact details are refused (`www`, `http`, `@`, `.com`). Parents set the nickname; children cannot edit it.

## Consent

- The consent text is versioned (`2026-12-v1`). Registration and each child profile require acceptance of the current version.
- When the text changes, the version changes. Existing parents must re-consent before adding children.

## Content and AI

- Every quest carries a safety classification. Only `SAFE` loads; anything else fails validation.
- Lumi has no generative model. All hints and explanations are written in the content pack.
- Stages that touch health, personal situations or distress are routed to "ask a trusted adult" (`POST /child/help`).

## Limits and controls

- Daily play limit: 10–120 minutes, default 30. Enforced by the API.
- Maximum 3 active quests per child.
- Sign-in attempts are rate limited.
- No purchases, ads, loot boxes or randomised rewards.

## Not yet built

- Parent-set quiet hours
- Parent approval for creating new child profiles beyond the consent step
- A reporting and moderation workflow (needed before any shared or user-generated content)
- Multi-factor authentication for parents
- Translations (Kannada and Hindi) and their review by native-speaking educators

## Open items before any child uses the service

1. Legal review for India (Digital Personal Data Protection Act 2023, verifiable parental consent) and each other target market.
2. Security review of the auth flow and token handling, including moving the parent token out of browser storage.
3. Educational and cultural review of all content.
4. Accessibility review (contrast, text size, motor access).
5. Data-retention schedule and backup deletion policy.

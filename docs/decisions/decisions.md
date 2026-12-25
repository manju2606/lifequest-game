# Decisions log

Append new decisions. Do not rewrite old ones; mark them superseded.

## G-01 — Web app first, Android second

The brief asks for a web app before Android. The first slice runs in any modern browser on phones and desktops, so testing is faster and every screen can be checked before an app store build exists.

## G-02 — Ages 5–15

The earlier LADO audit assumed ages 6–12 with a 4–5 preschool track. The Founder chose **5–15**. Content bands are 5–7, 8–11 and 12–15 in practice; quests set their own range. The earlier audit documents in the LADO repository are superseded on this point.

## G-03 — Server-authoritative quests

Outcomes, rewards and mastery are computed by the API. Reasons: trustworthy progress records, anti-tampering, and a single rules implementation for future clients (web, Android).

## G-04 — Separate adventure and mastery records

Adventure rewards (XP, stars, badges) and learning mastery (accuracy per skill) use different tables with different writers. Cosmetic purchases, if ever added, cannot change mastery.

## G-05 — Parent-issued child sessions

Children do not have passwords. A parent starts a session and receives a short-lived child token. Reason: children cannot manage credentials, and the parent stays in control of who plays and for how long.

## G-06 — Curated Lumi

Lumi uses fixed hints and explanations from the content pack. No language model is used for children in this slice. Reason: unrestricted generation is hard to make safe for ages 5–15 (see the catalogue's MVP exclusions).

## G-07 — Three.js for the web 3D city

Three.js renders the city in the browser. Reason: no Unity editor is installed on the build machine, and a browser build needs no store approval to test. Unity remains a candidate for the native Android client (see roadmap).

## G-08 — Android via a native wrapper of the web app (adopted, Capacitor 9)

The plan is to wrap the web build with a native shell (Capacitor) for Android. Reason: one codebase, fastest route to a device build. The wrapper decision is revisited if the device performance targets fail on representative hardware. If they do, the Android client moves to Unity (see roadmap, decision criteria).

## G-09 — Postgres in Compose, SQLite locally

Same as LADO: portable models and Alembic migrations. Verified on both.

## G-10 — No Redis yet

Only one API instance is planned and sign-in limiting is in-process. Redis is added when multiple instances or real-time features need it.

## G-11 — Age band as a data field, not a code branch

Visibility comes from each quest's and world's age range. Adding a band means editing content, not code.

## G-12 — Android development loads the dev server over the LAN, not 10.0.2.2

The Android app's WebView timed out connecting to the emulator's `10.0.2.2` alias, although the device's Chrome reached the same server. The LAN address works from the WebView. Development therefore loads the Vite dev server by a LAN address set in the environment, and `/api` goes through Vite's proxy. Release builds call the HTTPS API directly. Reason: the difference is not explained yet, and the LAN route is verified.

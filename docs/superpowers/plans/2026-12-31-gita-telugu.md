# Gita in Telugu Implementation Plan

**Goal:** Chapter 1 of the listening app, complete and tested.
**Architecture:** static files in `gita-app/`, no framework. `core.js` holds pure daily-progress logic; `app.js` drives the screen and one audio element; `sw.js` gives offline use.
**Spec:** `docs/superpowers/specs/2026-12-31-gita-telugu-design.md`

## Review Focus
- Damaged or missing saved progress: start fresh, never a blank screen.
- Day changes while the app stays open: today's set moves on, nothing skipped.
- Audio fails to load: say so and offer retry.
- Offline seeking on iPhone: the service worker must answer Range requests with 206.
- Fast repeated taps on play/next: only one thing plays.

## Tasks
- [x] 1. Content: `tools/build.py` makes `data/ch01.json` and `audio/01/NN{s,t}.mp3`; `tests/content.test.js` checks all 47; speech recognition checks each recitation is the right sloka.
- [x] 2. `core.js`: `load(raw,total)`, `rollDay(state,today,total)`, `today(state,total)`, `finish(state,i,total)`, `more(state,total)`, `setPerDay(state,n,total)`, `localDay(date)`; `tests/core.test.js`.
- [x] 3. Screen, player, offline support; `tests/e2e.js` in Chromium and phone sizes.

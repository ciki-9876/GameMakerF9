---
name: gameforge-ux
description: Game UX for gameforge projects — HUD information hierarchy, consistent signifiers, onboarding and the first five minutes, feedback for every input, menu flow and restart cost, undo for irreversible actions, input-device parity, and an accessibility baseline (screen shake/flash off, not colour-only, text size, hold/toggle, game speed). Use when designing or reviewing HUD, menus, tutorials, settings or accessibility, or when playtesters don't understand the screen.
---

# UX and accessibility (gameforge-ux)

Cards: lenses L-UX-01…08, P-ONBOARD, T-LEARNING, T-DIFFICULTY; sources include Nielsen's usability heuristics, Celia
Hodent's *The Gamer's Brain* and the Game Accessibility Guidelines.

## In SYS-UI (type system)

1. **HUD hierarchy**: list the three things the player needs mid-action; they get the strongest contrast and the
   steadiest screen position. Everything else is quieter or appears on demand.
2. **Signifier table**: colour / icon / sound for damage, pickup, danger, rarity — one meaning each (L-UX-02).
3. **First five minutes** (P-ONBOARD): second-by-second table — first input within 30 s, one new thing per step, hints
   only after the player is stuck (~20 s).
4. **Input map**: every action on keyboard+mouse and gamepad (web core has gamepad; Godot core is keyboard/mouse only for
   now — note it), prompts switch with the device.
5. **Accessibility baseline** (QA's design review looks for it): screen shake and flashes can be turned off (settings
   already have shake), key info not by colour alone, text size, hold-to-toggle, slower game speed or assist where
   failure is frequent.
6. **Restart cost**: presses from death to playing again (target ≤ 2) and from title to playing.

## Implementation notes

UI text always via DATA-STRINGS + `tr()` (QA fails on hard-coded CJK); UI art via `ui_render` (skill
gameforge-pixel-assets). Take screenshots (`web_screenshot` / `godot_screenshot`) of each screen and check them against
the HUD hierarchy before calling it done. For a formal audit, the design:accessibility-review skill covers WCAG-style
checks for menus.

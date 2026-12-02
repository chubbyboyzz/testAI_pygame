# Task 6 Playable Demo Design

## Intent

Complete Task 6 so MINI WAR can be launched as a playable desktop game, with the
specified async loop, match states, player controls, enemy waves, UI, and scenario
events. This provides a complete demo before the separate Task 7 documentation
and browser-verification work.

## Goals

- Implement `GameSession` and the MENU, PLAYING, and GAME_OVER flow.
- Render the battlefield, bases, units, projectiles, HUD, banners, effects, and
  result screens using the existing assets and configured palette.
- Implement player spawning, passive gold, enemy waves, kill rewards, victory
  and defeat, restart/menu navigation, and the Space ultimate.
- Preserve the exact Vietnamese UI copy and timings in `SCENARIO.md`.
- Run SDL-dummy smoke checks after each coherent implementation slice, then
  launch the desktop game and exercise the primary controls and match flow.

## Non-goals

- Do not implement Task 7's README or pygbag/browser verification in this task.
- Do not add a new rendering or UI framework, replace licensed sprites, or
  require the user-provided `assets/bgm.ogg` to be present.
- Do not add unit tests for visual copy, glyph coverage, or sprite frame counts;
  inspect those during runtime smoke checks as already agreed.

## Constraints

- Keep the planned `main.py` integration and existing separation between config,
  entities, and systems.
- Use pygame-ce, 1000x500 logical dimensions, 60 FPS, async yielding, and clamp
  simulation `dt` to 0.1 seconds.
- Keep missing BGM non-fatal and start audio only after a user gesture.
- Continue to refresh Graphify after each completed implementation slice.

## Approaches

- **A — Complete the planned `main.py` integration (chosen):** implement the
  session, loop, input, and presentation in the existing entry point, in
  runnable slices. This matches the approved architecture and minimizes
  unnecessary files.
- **B — Split session, renderer, and UI into new modules:** improves separation
  for future expansion, but changes the agreed file map and increases the
  integration surface before a first demo.
- **C — Build only a minimal battle prototype:** produces a quick visual demo,
  but leaves most Task 6 behavior unfinished and does not meet the request to
  complete its necessary nodes.

## Implementation calls

- Keep game rules and state mutation in `GameSession`; keep drawing and input
  presentation helpers in `main.py`.
- Work in three checkpoints: session/gameplay integration; menu, battlefield,
  HUD, and game-over presentation; then scenario banners, events, ultimate
  presentation, and audio.
- At each checkpoint, run the focused unittest suite and a bounded SDL-dummy
  runtime smoke check; at the end, launch the desktop game for interactive
  verification.
- Update the implementation plan only after each corresponding checkpoint is
  implemented and verified.

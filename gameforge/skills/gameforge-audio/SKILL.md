---
name: gameforge-audio
description: Synthesize retro game sound effects (hit, slash, roll, pickup, coin, chest, death, explosion, laser, jump, powerup, UI clicks, hurt…) with random variants, and chiptune music loops — layered stems that fade in and out with the game state, and a theme motif shared across songs — as WAV files for Godot or the web build, with clipping, loop-seam and loudness checks (loudness_check, read by QA). Use when the game needs SFX or background music, a sound needs to change, music should react to combat, or sounds are too loud or uneven.
---

# Audio (gameforge)

`forge.sh sfx_render project=<p>` → `projects/<p>/assets/sfx/*.wav` + `music_crypt.wav` + `sfx.json` + `sfx_check.txt`.

- SFX are sfxr-style: a preset is a dict of wave (square/saw/sine/noise), base freq, slide, duty, attack/sustain/decay, vibrato,
  arpeggio, lowpass. Presets live in forge/sfx.py PRESETS; copy one and change a few numbers for a new sound.
- Music: `music_loop(bpm, bars, key, minor, prog)` writes a 4-channel chiptune loop (lead, bass, arp, noise drums) with 5 ms
  end fades so it loops without a click. Godot's Audio autoload plays it with LOOP_FORWARD.
- Checks: no clipping, peak ≥ −12 dBFS, length ≤ 2 s for SFX, no leading silence > 20 ms.
- In game: `Audio.play("<name>")`, `Audio.play_music("<name>")`. After rendering run `godot_import`.

## Layered music, theme reuse, variants, loudness (C4)

- **Layered (adaptive) music**: add `"layers": true` to a song spec (specs/music/<name>.json). `music_render` / `project_build`
  then also write `<name>_base.wav` (bass, kick, hats), `<name>_melody.wav` (lead, echo) and `<name>_drive.wav` (arpeggio,
  snare, extra percussion from `"layer_drums"`, default drive) — same length, same start, so they loop together. music.json
  lists the stems and three states: calm = base, explore = base + melody, combat = all. In the web build `Audio.music(name)`
  starts every stem on the same sample and `Audio.intensity("calm" | "explore" | "combat")` fades layers over 0.6 s; the
  platformer pack switches to combat when a live enemy is within 6 tiles and to calm when the level is cleared. Other packs:
  call `Audio.intensity` where the game's tension changes. `Audio.info()` says what is playing (for tests).
  Checks: stems equal length, each stem audible, no click at the loop point, all stems together don't clip, each state is
  at least 0.8 dB louder than the one before.
- **Theme reuse**: `"motif_from": "music_title"` opens the song with the title theme's one-bar motif (rhythm and contour),
  re-fitted to this song's key and chords, so the level music sounds like the same game. Sources are rendered first;
  music.json keeps every song's motif. Check: the motif really came from the source.
- **SFX variants**: in specs/sfx.json write `{"name": "jump", "preset": "jump", "variants": 3}` (optional `pitch_jitter`
  in semitones, default 1.5) → jump_v1..v3.wav with a different pitch, length and noise seed. sfx.json records the counts
  and the web `Audio.play("jump")` picks the base or a variant at random. Use variants for sounds heard many times
  (steps, jumps, hits, coins); not for UI or one-off stingers.
- **Loudness**: every render is normalized to a target (music −16, UI −16, effects −12 dB; land / roll / swings quieter,
  death / fanfare / explosion louder; per-sound `"loudness": -14` overrides) with peaks under −1 dBFS. `loudness_check`
  (run by sfx_render, music_render, project_build and the QA 资产 gate) writes assets/sfx/loudness_check.txt: each sound
  inside its role's range (music −19…−13, UI −20…−12, effects −16…−8), music tracks within 3 dB of each other, variants
  within 2 dB of their base, layered songs not clipping with every stem on. Loudness here is the RMS of 400 ms windows above
  −50 dBFS — close to LUFS for these sounds, not a broadcast meter. An old project whose sounds were rendered before this
  fails the check until `project_build` (or `sfx_render` + `music_render`) renders them again.

Quality gap (known): SFX are on par with sfxr-era jam games; music is far below Celeste / Shovel Knight. For shipped quality
use a composer or a music service (interface stub, pending discussion).

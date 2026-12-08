---
name: gameforge-audio
description: Synthesize retro game sound effects (hit, slash, roll, pickup, coin, chest, death, explosion, laser, jump, powerup, UI clicks, hurt…) and a looping chiptune music track as WAV files ready for Godot, with clipping/length/silence checks. Use when the game needs SFX or background music, or a sound needs to change.
---

# Audio (gameforge)

`forge.sh sfx_render project=<p>` → `projects/<p>/assets/sfx/*.wav` + `music_crypt.wav` + `sfx.json` + `sfx_check.txt`.

- SFX are sfxr-style: a preset is a dict of wave (square/saw/sine/noise), base freq, slide, duty, attack/sustain/decay, vibrato,
  arpeggio, lowpass. Presets live in forge/sfx.py PRESETS; copy one and change a few numbers for a new sound.
- Music: `music_loop(bpm, bars, key, minor, prog)` writes a 4-channel chiptune loop (lead, bass, arp, noise drums) with 5 ms
  end fades so it loops without a click. Godot's Audio autoload plays it with LOOP_FORWARD.
- Checks: no clipping, peak ≥ −12 dBFS, length ≤ 2 s for SFX, no leading silence > 20 ms.
- In game: `Audio.play("<name>")`, `Audio.play_music("<name>")`. After rendering run `godot_import`.

Quality gap (known): SFX are on par with sfxr-era jam games; music is far below Celeste / Shovel Knight. For shipped quality
use a composer or a music service (interface stub, pending discussion).

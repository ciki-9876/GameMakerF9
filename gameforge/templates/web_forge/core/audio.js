// Sound: Audio.play("jump") plays assets/sfx/jump.wav (or one of its variants jump_v1..vn at random, from sfx.json);
// Audio.music("music_trail") loops a track — a layered track (music.json "layers") starts all its stems in sync, and
// Audio.intensity("calm" | "explore" | "combat") fades layers in and out on the next beat. WebAudio, unlocked on the
// first key press (browsers block sound before that). Volumes come from settings (0..1).
import { Data } from "./data.js";

let ctx = null, sfxGain = null, musGain = null, current = null, currentName = "";
let layers = null, state = "explore";   // {stem: {src, gain}} of the layered song that is playing
let meta = null;                        // {sfx: sfx.json, music: music.json}
const FADE = 0.6;
const buffers = {};
const pending = {};

function ac() {
  if (ctx || !globalThis.AudioContext) return ctx;
  ctx = new AudioContext();
  sfxGain = ctx.createGain(); musGain = ctx.createGain();
  sfxGain.connect(ctx.destination); musGain.connect(ctx.destination);
  Audio.volumes();
  return ctx;
}
async function buffer(name) {
  if (buffers[name]) return buffers[name];
  if (!pending[name]) pending[name] = fetch(`assets/sfx/${name}.wav`).then((r) => (r.ok ? r.arrayBuffer() : null))
    .then((b) => (b ? ac().decodeAudioData(b) : null)).catch(() => null).then((b) => (buffers[name] = b));
  return pending[name];
}

async function loadMeta() {
  if (meta) return meta;
  const get = (f) => fetch(`assets/sfx/${f}`).then((r) => (r.ok ? r.json() : {})).catch(() => ({}));
  const [s, m] = await Promise.all([get("sfx.json"), get("music.json")]);
  meta = { sfx: s || {}, music: m || {} };
  return meta;
}
function song(name) { return (meta?.music?.songs || []).find((s) => s.name === name); }
function stopMusic() {
  if (current) { try { current.stop(); } catch (e) { /* already stopped */ } current = null; }
  if (layers) { for (const l of Object.values(layers)) { try { l.src.stop(); } catch (e) { /* stopped */ } } layers = null; }
}

export const Audio = {
  muted: false,
  volumes() {
    const s = Data.settings();
    if (sfxGain) sfxGain.gain.value = s.sfx ?? 0.8;
    if (musGain) musGain.gain.value = s.music ?? 0.6;
  },
  unlock() { if (this.muted) return; ac()?.resume?.(); loadMeta(); if (currentName && !current && !layers) this.music(currentName); },
  async play(name, vol = 1) {
    if (this.muted || !ac() || ctx.state !== "running") return;
    const n = (await loadMeta()).sfx.variants?.[name] || 0;
    const pick = n ? Math.floor(Math.random() * (n + 1)) : 0;          // the base sound or one of its variants
    const b = (pick && (await buffer(`${name}_v${pick}`))) || (await buffer(name));
    if (!b) return;
    const s = ctx.createBufferSource(), g = ctx.createGain();
    s.buffer = b; g.gain.value = vol; s.connect(g); g.connect(sfxGain); s.start();
  },
  async music(name) {
    if (name === currentName && (current || layers)) return;
    currentName = name;
    stopMusic();
    if (this.muted || !name || !ac() || ctx.state !== "running") return;
    const s = song(name) || ((await loadMeta()) && song(name));
    if (s?.layers) {                       // layered: every stem starts on the same sample and loops together
      const stems = Object.entries(s.layers);
      const bufs = await Promise.all(stems.map(([, f]) => buffer(f)));
      if (name !== currentName) return;     // another track was asked for while these loaded
      if (bufs.every(Boolean)) {
        const t0 = ctx.currentTime + 0.05, on = new Set((s.states?.[state] || Object.values(s.layers)));
        layers = {};
        stems.forEach(([k, f], i) => {
          const src = ctx.createBufferSource(), g = ctx.createGain();
          src.buffer = bufs[i]; src.loop = true; g.gain.value = on.has(f) ? 1 : 0;
          src.connect(g); g.connect(musGain); src.start(t0);
          layers[f] = { src, gain: g };
        });
        return;
      }                                    // a missing stem: fall back to the full mix below
    }
    const b = await buffer(name);
    if (!b || name !== currentName) return;
    current = ctx.createBufferSource();
    current.buffer = b; current.loop = true; current.connect(musGain); current.start();
  },
  /** Layered music: "calm" (base), "explore" (+ melody), "combat" (+ drive). Ignored for plain tracks. */
  intensity(next) {
    if (next === state) return;
    state = next;
    const s = song(currentName);
    if (!layers || !s?.states?.[next]) return;
    const on = new Set(s.states[next]), t = ctx.currentTime;
    for (const [f, l] of Object.entries(layers)) {
      l.gain.gain.cancelScheduledValues(t);
      l.gain.gain.setValueAtTime(l.gain.gain.value, t);
      l.gain.gain.linearRampToValueAtTime(on.has(f) ? 1 : 0, t + FADE);
    }
  },
  state() { return state; },
  /** What is playing: {name, state, layers: {stem: gain} | null} (tests and the debug overlay read it). */
  info() {
    return { name: currentName, state, layers: layers ? Object.fromEntries(Object.entries(layers).map(([k, l]) => [k, +l.gain.gain.value.toFixed(2)])) : null };
  },
};
if (globalThis.addEventListener) {
  const un = () => Audio.unlock();
  addEventListener("keydown", un); addEventListener("pointerdown", un);
}

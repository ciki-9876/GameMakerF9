// Sound: Audio.play("jump") plays assets/sfx/jump.wav; Audio.music("music_trail") loops a track. WebAudio, unlocked on
// the first key press (browsers block sound before that). Volumes come from settings (0..1).
import { Data } from "./data.js";

let ctx = null, sfxGain = null, musGain = null, current = null, currentName = "";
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

export const Audio = {
  muted: false,
  volumes() {
    const s = Data.settings();
    if (sfxGain) sfxGain.gain.value = s.sfx ?? 0.8;
    if (musGain) musGain.gain.value = s.music ?? 0.6;
  },
  unlock() { if (this.muted) return; ac()?.resume?.(); if (currentName && !current) this.music(currentName); },
  async play(name, vol = 1) {
    if (this.muted || !ac() || ctx.state !== "running") return;
    const b = await buffer(name);
    if (!b) return;
    const s = ctx.createBufferSource(), g = ctx.createGain();
    s.buffer = b; g.gain.value = vol; s.connect(g); g.connect(sfxGain); s.start();
  },
  async music(name) {
    if (name === currentName && current) return;
    currentName = name;
    if (current) { try { current.stop(); } catch (e) { /* already stopped */ } current = null; }
    if (this.muted || !name || !ac() || ctx.state !== "running") return;
    const b = await buffer(name);
    if (!b || name !== currentName) return;
    current = ctx.createBufferSource();
    current.buffer = b; current.loop = true; current.connect(musGain); current.start();
  },
};
if (globalThis.addEventListener) {
  const un = () => Audio.unlock();
  addEventListener("keydown", un); addEventListener("pointerdown", un);
}

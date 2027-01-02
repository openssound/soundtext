// SoundText Mobile: bilancia i volumi (core.auto_balance nel motore). Ogni traccia si suona da sola col calcolo fuori tempo
// dell'esportazione (export-worker.js: lo stesso FluidSynth e gli stessi SoundFont del lettore, con trasposizione e invii),
// se ne misura il volume dove suona e il motore porta il volume di ogni traccia (blocchi «Mixer» del testo) al livello del
// suo ruolo rispetto alla melodia. Col bottone del Lettore per i brani scritti a mano; da solo dopo un brano in 60 secondi.
// Gli script di app/ sono caricati in ordine da index.html e condividono le variabili globali (vedi app/base.js).
"use strict";

const BALANCE_RATE = 11025;              // per misurare il volume basta: il calcolo e' quattro volte piu' veloce che a 44,1 kHz
const BALANCE_MAX_SECONDS = 120;         // un brano piu' lungo si misura sui primi due minuti
const BALANCE_KEEP = 4;                  // punti di volume (circa 1,5 dB) sotto cui il bilanciamento automatico lascia stare
const balancer = { busy: false, before: null, after: null };

// La pesatura K (ITU-R BS.1770), come core.auto_balance.ear_filters: l'orecchio sente piu' forti gli acuti e meno i bassi
function earFilters(rate) {
  let k = Math.tan(Math.PI * 1681.974450955533 / rate), q = 0.7071752369554196, d = 1 + k / q + k * k;
  const high = Math.pow(10, 3.999843853973347 / 20), band = Math.pow(high, 0.4996667741545416);
  const shelf = [(high + band * k / q + k * k) / d, 2 * (k * k - high) / d, (high - band * k / q + k * k) / d, 2 * (k * k - 1) / d, (1 - k / q + k * k) / d];
  k = Math.tan(Math.PI * 38.13547087602444 / rate); q = 0.5003270373238773; d = 1 + k / q + k * k;
  return [shelf, [1, -2, 1, 2 * (k * k - 1) / d, (1 - k / q + k * k) / d]];
}

// Il suono in mono pesato come lo sente l'orecchio
function asHeard(left, right, rate) {
  const x = new Float32Array(left.length);
  for (let i = 0; i < x.length; i++) x[i] = 0.5 * (left[i] + right[i]);
  for (const [b0, b1, b2, a1, a2] of earFilters(rate)) {
    let s1 = 0, s2 = 0;
    for (let i = 0; i < x.length; i++) {
      const v = x[i], y = b0 * v + s1;
      s1 = b1 * v - a1 * y + s2; s2 = b2 * v - a2 * y;
      x[i] = y;
    }
  }
  return x;
}

// Il volume (dB, come si sente) dove la traccia suona: finestre di un decimo di secondo sopra -60 dB (come core.auto_balance.level_db)
function balanceLevelDb(left, right, rate) {
  const heard = asHeard(left, right, rate);
  const win = Math.max(1, Math.round(rate * 0.1));
  const n = Math.floor(left.length / win);
  const floor = Math.pow(10, -60 / 20);
  let sum = 0, count = 0;
  for (let i = 0; i < n; i++) {
    let s = 0;
    for (let j = i * win; j < (i + 1) * win; j++) {
      s += heard[j] * heard[j];
    }
    const rms = Math.sqrt(s / win + 1e-12);
    if (rms > floor) { sum += rms * rms; count++; }
  }
  return count ? 20 * Math.log10(Math.sqrt(sum / count)) : null;
}

async function balanceVolumes({ automatic = false } = {}) {
  if (balancer.busy || !state.doc) return null;
  balancer.busy = true;
  $("balance").disabled = true;
  const t0 = performance.now();
  const doc = state.doc;
  const text = doc.text;
  const stale = () => state.doc !== doc || doc.text !== text;       // il brano e' cambiato nel frattempo: si lascia stare
  try {
    await analyze();
    if (stale() || !state.song) return null;
    const roles = (await call("balance_roles", { args: [text] })).result.roles;
    const names = Object.keys(roles);
    const all = state.song.info.tracks.map((tr) => tr.name);
    const levels = {};
    for (let i = 0; i < names.length; i++) {
      setStatus(t("Bilancio i volumi… {n} di {total}", { n: i + 1, total: names.length }));
      const r = await call("render", { key: "bilancia-" + i + "-" + Date.now(), semitones: state.semitones,
                                       muted: all.filter((name) => name !== names[i]), metronome: false,
                                       banks: fontBanks(), sends: fxSends() });
      if (stale()) return null;
      const out = await renderOffline(r.midi, { fromBeat: 0, toBeat: null, seconds: BALANCE_MAX_SECONDS, tail: 0.5,
                                                rate: BALANCE_RATE });
      levels[names[i]] = balanceLevelDb(out.left, out.right, out.rate);
      if (stale()) return null;
    }
    const res = (await call("balance_apply", { args: [text, levels] })).result;
    if (stale()) return null;
    let changed = Object.keys(res.changes);
    // dopo un brano generato i volumi di partenza sono gia' stimati: per un ritocco che non si sente non si ferma il lettore
    if (automatic && changed.every((name) => Math.abs(res.changes[name][0] - res.changes[name][1]) <= BALANCE_KEEP)) changed = [];
    Metrics.record("bilancia", { automatic, tracks: names.length, changed: changed.length, ms: ms(t0) });
    if (!changed.length) {
      setStatus(t("I volumi erano già bilanciati."));
      return res;
    }
    const playing = state.playing && !state.previewing;
    const tick = playing ? await playerTick() : null;
    await replaceDocText(res.text);
    balancer.before = text;
    balancer.after = res.text;
    $("balanceUndo").hidden = false;
    if (playing) {                                        // si sente subito: il lettore riparte dallo stesso punto
      await analyze();
      state.synth.midiAllSoundsOff();
      await startPlayer(tick);
    }
    setStatus(t("Volumi bilanciati: {tracks}.", {
      tracks: changed.map((name) => `${name.replace(/_/g, " ")} ${res.changes[name][0]}→${res.changes[name][1]}`).join(", "),
    }));
    return res;
  } catch (e) {
    console.error(e);
    if (!automatic) setStatus(t("Non riesco a bilanciare i volumi ({message}).", { message: e.message || String(e) }), true);
    return null;
  } finally {
    balancer.busy = false;
    $("balance").disabled = false;
  }
}

// Annulla il bilanciamento: il testo di prima, se nel frattempo non e' cambiato altro
async function undoBalance() {
  $("balanceUndo").hidden = true;
  if (!state.doc || state.doc.text !== balancer.after || balancer.before == null) return;
  await replaceDocText(balancer.before);
  balancer.before = balancer.after = null;
  setStatus(t("Volumi come prima."));
}

function setupBalance() {
  // la spiegazione compare quando serve: dopo averlo toccato
  $("balance").onclick = () => { $("balanceHelp").hidden = false; balanceVolumes().catch(showError); };
  $("balanceUndo").onclick = () => undoBalance().catch(showError);
}

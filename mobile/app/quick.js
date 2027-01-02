// SoundText Mobile: «Un brano in 60 secondi». Gli script di app/ sono caricati in ordine da
// index.html e condividono le variabili globali (vedi app/base.js).
"use strict";

// ------------------------------------------------------------ un brano in 60 secondi
//
// Genere, atmosfera e durata: il motore (engine.quick_song, quicksong.py) scrive un brano completo con i suoi
// generatori, un box per sezione e traccia; l'app lo salva fra i brani e lo fa suonare. Si vedono
// l'atmosfera, la durata e sei generi (gli ultimi usati, poi i piu' comuni), con «Tutti i generi…» per gli altri; il resto
// (tonalita', tempo, forma, finale...) sta in «Altre regolazioni», che dice quante ne sono cambiate. I pulsanti stanno
// fissi in basso. Cio' che si sceglie a mano prevale sulla ricetta del genere, anche a pannello chiuso; il resto lo decide
// la ricetta (campo vuoto). Il brano fatto prende il posto delle scelte; «Cambia le scelte» le riapre. Dopo la prima volta il brano e' sempre lo stesso: «Un'altra», «Sorprendimi» e le
// parti lo aggiornano senza riempire la lista dei brani.

const QUICK_STYLES_KEY = "stmobile.userstyles";
const quick = {
  choices: null, busy: false, open: false, choosing: true, allGenres: false, opts: {}, parts: {}, last: null, songId: null, lastName: "", preview: new Map(),
  previewing: null, resumed: null,
};
const QUICK_KEY = "stmobile.quick";
// le scelte di «Altre regolazioni»: si salvano solo quelle diverse dalla ricetta
const QUICK_DETAILS = ["key", "bpm", "meter", "ensemble", "melody", "chords", "density", "human", "swing", "form", "ending", "energy",
                       "modulation", "second_voice", "seconds", "bars", "loop", "seed", "compact"];
const QUICK_GENRES_KEY = "stmobile.quickgenres";                          // gli ultimi generi con cui si e' fatto un brano
const QUICK_COMMON = ["pop", "rock", "ballata", "jazz", "blues", "bossa"];
const QUICK_SHOWN = 6;

// 64 s -> «1:04»
function formatClock(seconds) {
  const s = Math.max(0, Math.round(seconds));
  return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;
}

function quickSave() {
  try { localStorage.setItem(QUICK_KEY, JSON.stringify({ version: 3, open: quick.open, opts: quick.opts })); } catch (e) {}
}

function quickLoad() {
  let saved = {};
  try { saved = JSON.parse(localStorage.getItem(QUICK_KEY) || "{}"); } catch (e) {}
  // la versione 1 salvava le scelte senza «opts»
  quick.open = !!saved.open;
  quick.opts = saved.opts || (saved.genre ? saved : {});
  if (!saved.version) {
    // fino alla versione 2 i dettagli valevano solo nel modo dettagliato, e finale e ricchezza c'erano sempre anche senza sceglierli
    if (saved.simple !== false) for (const f of QUICK_DETAILS) delete quick.opts[f];
    if (quick.opts.ending === "cadenza") delete quick.opts.ending;
    if (quick.opts.density === 0.5) delete quick.opts.density;
  }
  quick.opts.genre = quick.opts.genre || "pop";
  quick.opts.mood = quick.opts.mood || "allegra";
  quick.opts.duration = quick.opts.duration || 60;
}

const genreData = (id) => quick.choices.genres.find((g) => g.value === id);

// ---- i controlli

function quickFill(select, items, value, blank) {
  select.innerHTML = "";
  if (blank !== undefined) select.add(new Option(blank, ""));
  for (const item of items) select.add(new Option(item.label === undefined ? String(item) : item.label, String(item.value === undefined ? item : item.value)));
  select.value = value === undefined || value === null ? "" : String(value);
  if (select.value !== (value === undefined || value === null ? "" : String(value))) select.value = blank !== undefined ? "" : select.options[0].value;
}

function quickBuildGenres() {
  const box = $("quickGenres");
  box.innerHTML = "";
  const all = quick.allGenres;
  $("quickGenreSearch").hidden = !all;
  if (!all) $("quickGenreSearch").value = "";
  $("quickAllGenres").textContent = all ? t("Meno generi") : t("Tutti i generi…");
  $("quickAllGenres").setAttribute("aria-expanded", String(all));
  for (const g of all ? quick.choices.genres : quickShownGenres(quick.choices.genres, quickRecentGenres(), quick.opts.genre)) {
    const card = document.createElement("div");
    card.className = "quick-card";
    const pick = document.createElement("button");
    pick.className = "quick-genre";
    pick.dataset.genre = g.value;
    pick.setAttribute("aria-pressed", String(g.value === quick.opts.genre));
    pick.textContent = g.label;
    pick.onclick = () => quickPickGenre(g.value);
    const play = document.createElement("button");
    play.className = "quick-preview";
    play.setAttribute("aria-label", t("Anteprima di {name}", { name: g.label }));
    play.textContent = "▶";
    play.onclick = () => quickPreview(g.value).catch(showError);
    card.append(pick, play);
    box.append(card);
  }
  quickFilterGenres();
}

function quickRecentGenres() {
  try { return JSON.parse(localStorage.getItem(QUICK_GENRES_KEY) || "[]").filter((g) => typeof g === "string"); } catch (e) { return []; }
}

function quickRememberGenre(genre) {
  const list = [genre, ...quickRecentGenres().filter((g) => g !== genre)].slice(0, QUICK_SHOWN);
  try { localStorage.setItem(QUICK_GENRES_KEY, JSON.stringify(list)); } catch (e) {}
}

// I sei generi in vista: gli ultimi usati, poi i piu' comuni; quello scelto c'e' sempre
function quickShownGenres(genres, recent, chosen) {
  const known = new Map(genres.map((g) => [g.value, g]));
  const ids = [...new Set([...recent, ...QUICK_COMMON, ...known.keys()])].filter((id) => known.has(id)).slice(0, QUICK_SHOWN);
  if (known.has(chosen) && !ids.includes(chosen)) ids[ids.length - 1] = chosen;
  return ids.map((id) => known.get(id));
}

function quickFilterGenres() {
  const q = foldText($("quickGenreSearch").value);
  let found = 0;
  for (const card of document.querySelectorAll("#quickGenres .quick-card")) {
    card.hidden = !!q && !foldText(card.querySelector(".quick-genre").textContent).includes(q);
    if (!card.hidden) found += 1;
  }
  $("quickNoGenre").hidden = found > 0;
}

// letto subito a chi non vede: genere, atmosfera e durata scelti
function quickAnnounceChoice() {
  const genre = quick.choices.genres.find((g) => g.value === quick.opts.genre);
  const mood = quick.choices.moods.find((m) => m.value === quick.opts.mood);
  const dur = quick.choices.durations.find((d) => String(d.value) === String(quick.opts.duration));
  if (genre) $("quickAnnounce").textContent = t("Scelto: {genre}, atmosfera {mood}, durata {duration}.",
    { genre: genre.label, mood: mood ? mood.label : "", duration: dur ? dur.label : "" });
}

// Le atmosfere del genere scelto, e solo quelle (ogni genere ha le sue, vedi core/quicksong.py): se quella scelta non e' fra
// loro, si passa alla prima del genere
function quickFillMoods() {
  const g = genreData(quick.opts.genre);
  const items = g ? quick.choices.moods.filter((m) => g.moods.includes(m.value)) : quick.choices.moods;
  if (!items.some((m) => m.value === quick.opts.mood) && items.length) quick.opts.mood = items[0].value;
  quickFill($("quickMood"), items, quick.opts.mood);
}

// Le scelte che dipendono dalla ricetta del genere (organico, melodia, forma, metrica, tempo, stili delle parti) non passano a un
// altro genere: un punk non deve ereditare il flauto e il clarinetto dell'orchestra scelta per il brano di prima. Un organico
// diverso dalla ricetta si sceglie nei dettagli, per il brano che si sta facendo.
const QUICK_RECIPE_FIELDS = ["ensemble", "melody", "form", "meter", "bpm"];

function quickPickGenre(id) {
  if (quick.opts.genre !== id) {
    for (const f of QUICK_RECIPE_FIELDS) delete quick.opts[f];
    quick.parts = {};
    quickSyncRecipeFields();
  }
  quick.opts.genre = id;
  quickFillMoods();
  for (const b of document.querySelectorAll("#quickGenres .quick-genre")) b.setAttribute("aria-pressed", String(b.dataset.genre === id));
  quickDefaults();
  quickSave();
  quickAnnounceChoice();
}

// i campi dei dettagli tornano a «della ricetta» quando il genere cambia
function quickSyncRecipeFields() {
  for (const [id, name] of [["quickKey", "key"], ["quickMeter", "meter"], ["quickForm", "form"], ["quickEnsemble", "ensemble"], ["quickMelodyStyle", "melody"]]) {
    const el = $(id);
    if (el && !(name in quick.opts)) el.value = "";
  }
  if ($("quickBpm") && !("bpm" in quick.opts)) $("quickBpm").value = "";
}

// i valori che sceglie la ricetta, quando un campo e' vuoto
function quickDefaults() {
  const g = genreData(quick.opts.genre);
  if (!g) return;
  const hint = (id, text) => { $(id).setAttribute("placeholder", text); };
  hint("quickBpm", t("{n} (della ricetta)", { n: g.bpm }));
  for (const [id, blank] of [["quickKey", ""], ["quickMeter", g.meter], ["quickForm", g.form], ["quickEnsemble", g.ensemble], ["quickMelodyStyle", g.melody]]) {
    const first = $(id).options[0];
    if (first && first.value === "") first.textContent = blank ? t("{value} (della ricetta)", { value: quickLabelOf(id, blank) }) : t("della ricetta");
  }
}

function quickLabelOf(id, value) {
  const map = { quickMeter: null, quickForm: quick.choices.forms, quickEnsemble: quick.choices.ensembles, quickMelodyStyle: quick.choices.melodies };
  const list = map[id];
  if (!list) return String(value);
  const item = list.find((x) => x.value === value);
  return item ? item.label : String(value);
}

// ---- la formazione: gli strumenti scelti uno per uno (core/quick_formation.py); senza, vale l'organico della ricetta

async function quickFormationOpen() {
  if (!quick.formationCatalog) quick.formationCatalog = (await call("quick_formation_catalog", { args: [] })).result;
  const chosen = new Set(quick.opts.formation || []);
  const list = $("qfList");
  list.innerHTML = "";
  for (const group of quick.formationCatalog) {
    const box = document.createElement("details");
    box.open = group.instruments.some((i) => chosen.has(i.value)) || group.instruments.length <= 1;
    const head = document.createElement("summary");
    head.textContent = group.label;
    box.append(head);
    for (const item of group.instruments) {
      const label = document.createElement("label");
      label.className = "check";
      const input = document.createElement("input");
      input.type = "checkbox";
      input.value = item.value;
      input.checked = chosen.has(item.value);
      const text = document.createElement("span");
      text.textContent = item.label;
      label.append(input, " ", text);
      box.append(label);
    }
    list.append(box);
  }
  $("quickFormation").showModal();
}

function quickFormationApply(names) {
  if (names.length) quick.opts.formation = names; else delete quick.opts.formation;
  quickSave();
  quickFormationShow().catch(() => {});
}

async function quickFormationShow() {
  const names = quick.opts.formation || [];
  $("quickEnsemble").disabled = names.length > 0;
  $("quickFormationOpen").textContent = names.length ? t("Cambia gli strumenti…") : t("Scegli gli strumenti…");
  if (!names.length) { $("quickFormationText").textContent = t("della ricetta"); return; }
  const r = (await call("quick_formation_describe", { args: [names] })).result;
  $("quickFormationText").textContent = r.error ? "✗ " + r.error
    : r.text + (r.left_out.length ? " — " + t("rimasti fuori: {names}", { names: r.left_out.join(", ").replace(/_/g, " ") }) : "");
}

function quickBuildDetail() {
  const c = quick.choices, o = quick.opts;
  quickFill($("quickKey"), c.keys, o.key, t("della ricetta"));
  quickFill($("quickMeter"), c.meters, o.meter, t("della ricetta"));
  quickFill($("quickForm"), c.forms, o.form, t("della ricetta"));
  quickFill($("quickEnsemble"), c.ensembles, o.ensemble, t("della ricetta"));
  quickFill($("quickMelodyStyle"), c.melodies, o.melody, t("della ricetta"));
  quickFill($("quickEnding"), c.endings, o.ending, t("della ricetta"));
  quickFill($("quickEnergy"), c.energies, o.energy, t("della ricetta"));
  $("quickBpm").value = o.bpm || "";
  $("quickModulation").checked = !!o.modulation;
  $("quickDensity").value = o.density === undefined ? 0.5 : o.density;
  $("quickHuman").value = o.human === undefined ? 1 : o.human;
  $("quickSwing").value = o.swing === undefined || o.swing === "" ? 49 : o.swing;
  $("quickChords").value = o.chords || "";
  $("quickSeed").value = o.seed === undefined || o.seed === null ? "" : o.seed;
  $("quickSeconds").value = o.seconds || "";
  quickFill($("quickBars"), [8, 16, 32, 64].map((n) => ({ value: n, label: t("{n} battute", { n }) })), o.bars, t("a tempo"));
  $("quickLoop").checked = !!o.loop;
  $("quickCompact").checked = o.compact !== false;
  $("quickSecondVoice").checked = !!o.second_voice;
}

// Il campo del seme: vuoto, un seme da solo, o il codice intero, «12345-2-0-3-1-4» (core.varianti)
const quickSeedOk = () => /^(\d+(-\d+){0,5})?$/.test($("quickSeed").value.trim());

// Le scelte a mano dai campi (vuoto = la ricetta)
function quickReadFields() {
  const o = quick.opts;
  const set = (name, value) => { if (value === "" || value === undefined || value === null || value === false) delete o[name]; else o[name] = value; };
  set("key", $("quickKey").value);
  set("meter", $("quickMeter").value);
  set("form", $("quickForm").value);
  set("ensemble", $("quickEnsemble").value);
  set("melody", $("quickMelodyStyle").value);
  set("energy", $("quickEnergy").value);
  set("ending", $("quickEnding").value);
  const bpm = Math.round(Number($("quickBpm").value));
  set("bpm", bpm ? Math.min(240, Math.max(40, bpm)) : "");
  set("modulation", $("quickModulation").checked);
  set("human", Number($("quickHuman").value) === 1 ? "" : Number($("quickHuman").value));
  set("swing", Number($("quickSwing").value) >= 50 ? Number($("quickSwing").value) : "");
  set("chords", $("quickChords").value.trim());
  const seed = $("quickSeed").value.trim();
  set("seed", !quickSeedOk() || seed === "" ? "" : seed.includes("-") ? seed : Number(seed));
  const seconds = Math.round(Number($("quickSeconds").value));
  set("seconds", seconds > 0 ? Math.min(600, Math.max(5, seconds)) : "");
  set("bars", Number($("quickBars").value) || "");
  set("loop", $("quickLoop").checked);
  set("compact", $("quickCompact").checked ? "" : false);
  set("second_voice", $("quickSecondVoice").checked);
  o.duration = Number($("quickDuration").value) || o.duration || 60;
  o.mood = $("quickMood").value || o.mood;
}

const quickChanged = () => QUICK_DETAILS.filter((f) => f in quick.opts && quick.opts[f] !== undefined && quick.opts[f] !== null && quick.opts[f] !== "" &&
  !(f === "modulation" && !quick.opts[f]) && !(f === "loop" && !quick.opts[f]));

// Che cosa si vede: le scelte o il brano fatto, e le altre regolazioni aperte o chiuse
function quickShowMode() {
  const done = !!quick.last, n = quickChanged().length;
  $("quickPick").hidden = done && !quick.choosing;
  $("quickFootPick").hidden = done && !quick.choosing;
  $("quickFootDone").hidden = !done || quick.choosing;
  $("quickDetail").hidden = !quick.open;
  $("quickMore").setAttribute("aria-expanded", String(quick.open));
  $("quickMoreText").textContent = n ? t("Altre regolazioni (cambiate: {n})", { n }) : t("Altre regolazioni");
  $("quickReset").hidden = !n;
  $("quickPartsBox").hidden = !done;
}

function quickResetDetails() {
  for (const f of QUICK_DETAILS) delete quick.opts[f];
  quickSyncControls();
  quickShowMode();
  quickSave();
  $("quickMore").focus();                           // il pulsante appena toccato sparisce
}

// ---- l'anteprima di un genere: quindici secondi, sempre gli stessi

async function quickPreview(genre) {
  const resumed = unlockInGesture();               // il tocco
  if (quick.previewing === genre) { quickStopPreview(); return; }
  quickStopPreview();
  const req = quick.previewReq;                    // se nel frattempo si ferma o si parte con altro, questa anteprima non parte
  const g = genreData(genre);
  quick.opts.genre = genre;
  quickPickGenre(genre);
  const mood = g.moods.includes($("quickMood").value) ? $("quickMood").value : g.moods[0];
  const key = `${genre}/${mood}`;
  setQuickStatus(t("Preparo l'anteprima…"));
  if (!quick.preview.has(key)) {
    const made = (await call("quick_song", { args: [{ genre, mood, duration: 15, seed: 1 }] })).result;
    quick.preview.set(key, (await call("preview", { text: made.text })).midi);
  }
  await resumed;
  if (!state.audioReady) state.audioReady = initAudio();
  await state.audioReady;
  if (req !== quick.previewReq) return;
  if (state.playing) await pause();
  stopPreview();
  const synth = state.synth, midi = quick.preview.get(key);
  await synth.resetPlayer();
  await synth.addSMFDataToPlayer(midi.slice().buffer);
  await synth.playPlayer();
  quick.previewing = genre;
  setQuickStatus(t("Anteprima: {name}", { name: g.label }));
  synth.waitForPlayerStopped().then(() => { if (quick.previewing === genre) { quick.previewing = null; setQuickStatus(""); } });
}

function quickStopPreview() {
  quick.previewReq = (quick.previewReq || 0) + 1;
  if (quick.previewing && state.synth) { state.synth.stopPlayer(); state.synth.midiAllSoundsOff(); }
  quick.previewing = null;
}

function setQuickStatus(text, error = false) {
  $("quickStatus").textContent = text;
  $("quickStatus").classList.toggle("error", error);
}

// «Crea e ascolta» mostra che sta lavorando: un cerchio che gira e, nel pulsante, cosa sta facendo (lo legge anche lo screen reader).
function setQuickBusy(on, label = "") {
  for (const id of ["quickMake", "quickAgain"]) {
    const button = $(id), text = button.querySelector("[data-i18n]");
    button.classList.toggle("busy", on);
    button.setAttribute("aria-busy", on ? "true" : "false");
    text.textContent = on ? label : t(text.dataset.i18n);
  }
}

// ---- le parti (modo dettagliato)

function quickRenderParts() {
  const list = $("quickParts");
  list.innerHTML = "";
  const last = quick.last;
  if (!last) return;
  const labels = Object.fromEntries(quick.choices.parts.map((p) => [p.value, p.label]));
  const styleLists = { drums: quick.choices.styles.drums, bass: quick.choices.styles.bass, comp: quick.choices.styles.comp, comp2: quick.choices.styles.comp,
                       horn: quick.choices.styles.comp, pad: quick.choices.styles.comp, progression: quick.choices.styles.progression };
  for (const part of ["progression", ...last.parts]) {
    const li = document.createElement("li");
    const name = document.createElement("span");
    name.className = "tname";
    name.textContent = labels[part];
    if (last.choices.instruments[part]) {
      const small = document.createElement("small");
      small.textContent = last.choices.instruments[part].replace(/_/g, " ");
      name.append(small);
    }
    li.append(name);
    const lists = styleLists[part];
    if (lists) {
      const select = document.createElement("select");
      select.setAttribute("aria-label", t("Stile di {name}", { name: labels[part] }));
      const chosen = (quick.parts[part] && quick.parts[part].style) || "";
      select.add(new Option(t("della ricetta"), ""));
      for (const item of lists) select.add(new Option(item.label, item.value));
      select.value = chosen;
      select.onchange = () => { (quick.parts[part] = quick.parts[part] || {}).style = select.value || undefined; quickRegenerate("part", part).catch(showError); };
      li.append(select);
    }
    const lock = document.createElement("label");
    lock.className = "quick-lock";
    const box = document.createElement("input");
    box.type = "checkbox";
    box.checked = !!(quick.parts[part] && quick.parts[part].locked);
    box.setAttribute("aria-label", t("Blocca {name}", { name: labels[part] }));
    box.onchange = () => { (quick.parts[part] = quick.parts[part] || {}).locked = box.checked; };
    lock.append(box, document.createTextNode("🔒"));
    li.append(lock);
    const again = document.createElement("button");
    again.textContent = t("Un'altra");
    again.setAttribute("aria-label", t("Un'altra {name}", { name: labels[part] }));
    again.onclick = () => quickRegenerate("part", part).catch(showError);
    li.append(again);
    const crea = document.createElement("button");
    crea.textContent = t("Apri in Crea");
    crea.setAttribute("aria-label", t("Apri {name} in Crea", { name: labels[part] }));
    crea.onclick = () => quickOpenPartInCrea(part).catch(showError);
    if (CREA_KIND[part]) li.append(crea);
    list.append(li);
  }
}

// ---- «Apri in Crea»: una parte del brano generato, con stile, strumento e seme, per lavorarci a fondo

const CREA_KIND = { progression: "progression", drums: "drums", bass: "bass", comp: "comping", comp2: "comping", horn: "comping", pad: "comping" };

async function quickOpenPartInCrea(part) {
  const kind = CREA_KIND[part], made = quick.last;
  if (!kind || !made) return;
  await loadGenChoices();
  const style = (quick.parts[part] && quick.parts[part].style) || (made.choices && made.choices.styles && made.choices.styles[part]) || "";
  const instrument = made.choices && made.choices.instruments && made.choices.instruments[part];
  const values = { ...genDefaults(kind), bars: made.bars };
  if (style) values.style = style;
  if (instrument && kind !== "drums" && kind !== "progression") values.instrument = instrument;
  if (kind === "progression") values.key = made.key;
  gen.values[kind] = values;
  const seed = made.seeds && made.seeds[part];
  if (seed != null) gen.seeds[kind] = seed;
  quickClose();
  setView("crea");
  $("genFollow").checked = false;                  // la parte com'e' nel brano, non spezzata per sezioni
  await setGenKind(kind);
  const message = t("{name} aperta in Crea: stile, strumento e seme sono quelli del brano.", { name: (quick.choices.parts.find((p) => p.value === part) || {}).label || part });
  $("genStatus").textContent = message;
  announce(message);
}

// ---- stili personali del computer

async function quickInstallStyles(json) {
  const names = (await call("install_user_styles", { args: [json || ""] })).result;
  const total = Object.values(names).reduce((n, l) => n + l.length, 0);
  $("quickStylesInfo").textContent = total ? t("Stili personali: {n}.", { n: total }) + " " + Object.entries(names).filter(([, l]) => l.length).map(([k, l]) => `${k}: ${l.join(", ")}`).join(" · ") : "";
  $("quickStylesClear").hidden = !total;
  return total;
}

async function quickStylesFromStorage() {
  let json = "";
  try { json = localStorage.getItem(QUICK_STYLES_KEY) || ""; } catch (e) {}
  if (!json) return;
  try { await quickInstallStyles(json); } catch (e) { /* un file rovinato: si ignora */ }
}

async function quickImportStyles(file) {
  try {
    const json = await file.text();
    const total = await quickInstallStyles(json);
    try { localStorage.setItem(QUICK_STYLES_KEY, json); } catch (e) {}
    quick.choices = (await call("quick_choices")).result;                   // gli stili nuovi nelle liste
    quickSyncControls();
    setQuickStatus(total ? t("Stili personali importati: {n}.", { n: total }) : t("Nel file non ci sono stili."));
  } catch (e) {
    setQuickStatus(shortError(e), true);
  }
}

async function quickClearStyles() {
  try { localStorage.removeItem(QUICK_STYLES_KEY); } catch (e) {}
  await quickInstallStyles("");
  quick.choices = (await call("quick_choices")).result;
  quickSyncControls();
  setQuickStatus(t("Stili personali tolti."));
}

// ---- le tracce da cui partire con una melodia

function quickFillIdeaTracks() {
  const select = $("quickIdeaTrack");
  select.replaceChildren();
  const tracks = state.song ? state.song.info.tracks.filter((tr) => !tr.percussion) : [];
  for (const tr of tracks) select.add(new Option(tr.name, tr.name));
  $("quickIdea").disabled = !tracks.length;
  if (!tracks.length) select.add(new Option(t("nessuna: apri un brano con una melodia"), ""));
}

// ---- generare

// I cinque numeri di un brano nuovo: a caso (null), tranne quelli delle parti bloccate, che restano come sono
function quickNewVariants() {
  const locked = (...parts) => parts.some((p) => quick.parts[p] && quick.parts[p].locked);
  const last = (quick.last && quick.last.variants) || [0, 0, 0, 0, 0];
  const keep = [false, locked("comp", "comp2", "bass"), locked("drums"), locked("progression", "comp", "comp2", "bass", "melody", "horn", "pad", "harm"), locked("melody")];
  return keep.map((kept, i) => kept ? last[i] || 0 : null);
}

// Le opzioni per il motore: le scelte a mano, la durata e i semi (le parti bloccate tengono il loro)
function quickEngineOptions(seedFor) {
  const o = { ...quick.opts };
  const duration = o.seconds || o.duration;
  delete o.seconds;
  o.duration = o.bars || o.loop ? undefined : duration;
  const parts = {};
  for (const [part, spec] of Object.entries(quick.parts)) {
    if (spec.style) parts[part] = { ...(parts[part] || {}), style: spec.style };
    if (spec.locked && spec.seed !== undefined) parts[part] = { ...(parts[part] || {}), seed: spec.seed };
  }
  Object.assign(o, seedFor(parts));
  o.parts = parts;
  return o;
}

// mode: "new" (un brano nuovo), "again" (un'altra: nuovi semi tranne le parti bloccate), "part" (cambia una parte sola),
// "surprise" (una combinazione a caso fra quelle ammesse)
async function quickRegenerate(mode, part) {
  if (quick.busy) return;
  if ((mode === "new" || mode === "idea") && !quickSeedOk()) {       // un codice scritto male: lo dice, invece di fare un brano a caso
    setQuickStatus(t("Il seme è un numero, da solo o seguito dai cinque numeri delle varianti: 12345-2-0-3-1-4."), true);
    return;
  }
  quick.busy = true;
  const resumed = unlockInGesture();               // il tocco: niente await prima (iOS)
  const tap = performance.now();
  quickStopPreview();
  quickReadFields();
  setQuickStatus(t("Compongo…"));
  for (const b of document.querySelectorAll("#quickDialog button")) b.disabled = true;
  setQuickBusy(true, t("Compongo…"));
  try {
    if (mode === "surprise") {
      const pick = (await call("quick_surprise")).result;
      const recipe = genreData(pick.genre);
      for (const f of QUICK_RECIPE_FIELDS) delete quick.opts[f];
      Object.assign(quick.opts, { genre: pick.genre, mood: pick.mood, duration: pick.duration });
      // forma e organico insoliti solo a chi ha aperto le altre regolazioni, dove si vedono
      if (quick.open && recipe) for (const f of ["form", "ensemble"]) if (pick[f] !== recipe[f]) quick.opts[f] = pick[f];
      quick.parts = {};
      quickSyncControls();
    }
    // «Un'altra» e «Sorprendimi» vogliono sempre un brano diverso: un seme rimasto nel campo (o salvato da un brano aperto) non vale.
    // Solo «Crea» e «Parti da questa melodia» usano il seme scritto a mano, per rifare lo stesso brano.
    if (mode === "again" || mode === "surprise") { delete quick.opts.seed; $("quickSeed").value = ""; }
    const fresh = mode === "new" || mode === "again" || mode === "surprise" || mode === "idea";
    const options = quickEngineOptions((parts) => {
      if (mode === "part" && quick.last) {
        // una parte sola: tutte le altre tengono il seme di prima, e questa ne prende uno nuovo
        for (const p of ["progression", ...quick.last.parts]) {
          parts[p] = { ...(parts[p] || {}), seed: p === part ? Math.floor(Math.random() * 2 ** 31) : quick.last.seeds[p] };
        }
        return { seed: quick.last.seed, variants: quick.last.variants };
      }
      return fresh && quick.opts.seed === undefined ? { seed: Math.floor(Math.random() * 2 ** 31), variants: quickNewVariants() } : {};
    });
    // una melodia come punto di partenza: «Parti da questa melodia» (idea) e, dopo, «Un'altra» e le parti la tengono
    if (mode === "idea") quick.ideaSource = { text: state.doc.text, track: $("quickIdeaTrack").value };
    else if (mode === "new" || mode === "surprise") quick.ideaSource = null;
    const made = quick.ideaSource
      ? (await call("quick_from_melody", { args: [quick.ideaSource.text, quick.ideaSource.track, options] })).result
      : (await call("quick_song", { args: [options] })).result;
    await resumed;
    quick.last = made;
    for (const p of Object.keys(made.seeds)) (quick.parts[p] = quick.parts[p] || {}).seed = made.seeds[p];
    const composed = performance.now();
    await quickSaveSong(made);
    quickRememberGenre(made.genre);
    quick.choosing = false;
    quickShowResult(made);
    $("quickBody").scrollTop = 0;
    setQuickStatus(t("Preparo il suono…"));
    setQuickBusy(true, t("Preparo il suono…"));
    await play();
    setQuickStatus("");
    balanceVolumes({ automatic: true });          // i volumi col suono vero, mentre suona (si annulla dal Lettore)
    Metrics.record("brano_veloce", { genre: made.genre, mood: made.mood, mode, seed: made.seed, bars: made.bars, seconds: made.seconds,
                                     composed_ms: Math.round(composed - tap), to_sound_ms: Math.round(performance.now() - tap) });
  } catch (e) {
    setQuickStatus(shortError(e), true);
  } finally {
    for (const b of document.querySelectorAll("#quickDialog button")) b.disabled = false;
    setQuickBusy(false);
    quick.busy = false;
  }
}

// Il brano si salva la prima volta e poi si aggiorna: «Un'altra» non riempie la lista
async function quickSaveSong(made) {
  let song = quick.songId ? await Songs.get(quick.songId) : null;
  const source = "brano in 60 secondi, seme " + made.code;
  if (!song) {
    song = await Songs.create({ name: await Songs.freeName(made.name), text: made.text, source });
    quick.songId = song.id;
  } else {
    song.text = made.text;
    song.source = source;
    if (song.name === quick.lastName) song.name = await Songs.freeName(made.name);   // il nome che gli avevo dato io, non quello dell'utente
    await Songs.put(song);
  }
  quick.lastName = song.name;
  await openSong(song.id, false);
  if (made.loop) {                                   // un loop suona senza fine
    state.loop = { a: 0, b: state.timeline.length, on: true };
    renderLoop();
  }
}

function quickShowResult(made) {
  const parts = [made.name, formatClock(made.seconds), made.key.replace(/m$/, " " + t("minore")), t("{n} BPM", { n: made.bpm }),
                 made.meter, t("{n} battute", { n: made.sections.reduce((n, s) => n + s.bars, 0) })];
  if (made.formation && made.formation.length) parts.push(made.formation.map((n) => n.replace(/_/g, " ")).join(", "));
  parts.push(t("Seme: {seed}", { seed: made.code }));
  $("quickSummary").textContent = parts.join(" · ");
  $("quickFallback").textContent = made.fallback || "";
  $("quickFallback").hidden = !made.fallback;
  $("quickResult").hidden = false;
  showPosition(state.pausedTick / TICKS_PER_BEAT);
  if (typeof renderPackHint === "function") renderPackHint();           // «Suoni: ...» sotto il riepilogo e il pacchetto adatto, se manca
  quickShowMode();
  quickRenderParts();
  setQuickStatus(made.fallback ? "" : t("Pronto: {name}", { name: made.name }));
  $("quickDuration").value = String(quick.opts.duration);
  quickAnnounce(made);
}

// A che punto e' l'ascolto, nella finestra stessa (il mini lettore sta sotto): tempo, sezione e battuta. La barra e' quella del
// lettore, ripetuta: trascinandola si salta all'inizio della battuta.
function quickPositionText(beat) {
  const tl = state.timeline, made = quick.last;
  if (!(tl.length > 0)) return "";
  const at = Math.max(0, Math.min(beat, tl.length));
  const parts = [positionText(at)];
  if (made && state.doc && state.doc.kind === "song" && state.doc.id === quick.songId) {
    const bar = barIndex(at);
    const section = [...made.sections].reverse().find((s) => s.start_bar <= bar);
    if (section) parts.unshift(section.name);
    parts.unshift(formatClock(Math.floor(made.seconds * at / tl.length)) + " / " + formatClock(made.seconds));
  }
  return parts.join(" · ");
}

function quickShowPosition(beat) {
  const bar = $("quickSeek"), length = state.timeline.length;
  if ($("quickResult").hidden) return;
  bar.max = String(length);
  bar.disabled = !(length > 0);
  if (state.seeking) return;
  bar.value = String(Math.max(0, Math.min(beat, length)));
  const text = quickPositionText(beat);
  if ($("quickPos").textContent !== text) {
    $("quickPos").textContent = text;
    bar.setAttribute("aria-valuetext", text);
  }
}

// letto da chi non vede: genere e atmosfera scelti, durata vera, brano pronto
function quickAnnounce(made) {
  $("quickAnnounce").textContent = t("{name}, durata {clock}. Il brano è pronto.", { name: made.name, clock: formatClock(made.seconds) });
}

function quickSyncControls() {
  quickFillMoods();
  quickFill($("quickDuration"), quick.choices.durations, quick.opts.duration);
  quickBuildGenres();
  quickBuildDetail();
  quickDefaults();
  quickFormationShow().catch(() => {});
}

// «Parti da questo brano»: le scelte salvate nel brano aperto tornano nella finestra
async function quickFromDoc() {
  if (!state.doc) return;
  const saved = (await call("quick_read", { args: [state.doc.text] })).result;
  if (!saved) { setQuickStatus(t("Questo brano non è stato fatto da «Un brano in 60 secondi»."), true); return; }
  quick.opts = { genre: saved.genre, mood: saved.mood, duration: quick.opts.duration || 60, key: saved.key, bpm: saved.bpm, meter: saved.meter,
                 form: saved.form, ensemble: saved.ensemble, formation: saved.formation, melody: saved.melody, ending: saved.ending, modulation: saved.modulation,
                 density: saved.density, chords: saved.chords || "", bars: saved.bars, loop: saved.loop,
                 seed: saved.variants ? [saved.seed, ...saved.variants].join("-") : saved.seed };
  quick.parts = {};
  for (const [p, seed] of Object.entries(saved.seeds || {})) {
    // solo gli stili scelti a mano: con quelli della ricetta il gruppo del genere tacerebbe e uscirebbe un altro brano
    quick.parts[p] = { seed, style: ((saved.picked || {})[p] || {}).style, locked: false };
  }
  quick.songId = null;
  for (const f of QUICK_DETAILS) if (quick.opts[f] === null || quick.opts[f] === "" || quick.opts[f] === undefined || quick.opts[f] === false) delete quick.opts[f];
  quick.open = true;
  quickSyncControls();
  quickShowMode();
  quickSave();
  setQuickStatus(t("Le scelte del brano sono qui: cambiale e crea."));
}

// ---- la finestra

async function openQuick() {
  const dialog = $("quickDialog");
  setQuickStatus("");
  dialog.showModal();
  const waitingEngine = !state.engineReady;
  if (waitingEngine) {                       // il motore si sta ancora avviando: si vede, invece di un pulsante che non fa nulla
    setQuickStatus(t("Avvio del motore… ancora qualche secondo, poi si può creare."));
    $("quickMake").disabled = true;
    setQuickBusy(true, t("Avvio del motore…"));
  }
  try {
    await state.booted;
  } catch (e) {
    setQuickBusy(false);
    setQuickStatus(shortError(e), true);       // il motore non parte: lo dice, invece di restare su «Avvio del motore…»
    throw e;
  }
  if (!quick.choices) {
    quick.choices = (await call("quick_choices")).result;
    quickLoad();
  }
  quick.songId = null;
  quick.last = null;
  quick.parts = {};
  quick.ideaSource = null;
  quick.choosing = true;
  quick.allGenres = false;
  quickFillIdeaTracks();
  $("quickResult").hidden = true;
  quickSyncControls();
  quickShowMode();
  $("quickBody").scrollTop = 0;
  if (waitingEngine) { setQuickStatus(""); setQuickBusy(false); }
  $("quickMake").disabled = false;
}

// Il brano del giorno: genere, atmosfera e seme dipendono solo dalla data (core.quicksong.quick_daily), uguali per tutti. Si apre la
// finestra con quelle scelte: «Crea e ascolta» lo suona (il tocco serve a sbloccare l'audio), «Un'altra» e il resto lo rifanno a modo tuo.
async function openQuickDaily() {
  await openQuick();
  const daily = (await call("quick_daily")).result;
  quick.opts = { genre: daily.genre, mood: daily.mood, duration: daily.duration, seed: daily.seed };
  quick.parts = {};
  quickSyncControls();
  $("quickSeed").value = String(daily.seed);
  quickShowMode();
  quickSave();
  const genre = quick.choices.genres.find((g) => g.value === daily.genre);
  const mood = quick.choices.moods.find((m) => m.value === daily.mood);
  setQuickStatus(t("Brano del giorno ({day}): {genre}, atmosfera {mood}. Tocca «Crea e ascolta»: è lo stesso per tutti.",
                   { day: daily.day, genre: genre ? genre.label : daily.genre, mood: mood ? mood.label : daily.mood }));
}

function quickClose() {
  quickStopPreview();
  quickReadFields();
  quickSave();
  $("quickDialog").close();
}

function setupQuick() {
  $("quickSong").onclick = () => openQuick().catch(showError);
  $("quickDaily").onclick = () => openQuickDaily().catch(showError);
  $("quickMake").onclick = () => quickRegenerate("new");
  $("quickAgain").onclick = () => quickRegenerate("again");
  $("quickSurprise").onclick = () => quickRegenerate("surprise");
  $("quickClose").onclick = quickClose;
  $("quickFormationOpen").onclick = () => quickFormationOpen().catch(showError);
  $("qfOk").onclick = () => {
    quickFormationApply([...document.querySelectorAll("#qfList input:checked")].map((i) => i.value));
    $("quickFormation").close();
  };
  $("qfClear").onclick = () => { quickFormationApply([]); $("quickFormation").close(); };
  $("quickPlay").onclick = () => play();
  const bar = $("quickSeek");
  bar.oninput = () => {
    state.seeking = true;
    $("quickPos").textContent = quickPositionText(Number(bar.value));
  };
  bar.onchange = () => { state.seeking = false; seekTo(Number(bar.value)); };
  $("quickOpenCrea").onclick = () => { quickClose(); setView("crea"); };
  $("quickFromDoc").onclick = () => quickFromDoc().catch(showError);
  $("quickIdea").onclick = () => quickRegenerate("idea");
  $("quickStylesFile").onchange = (ev) => { const f = ev.target.files[0]; ev.target.value = ""; if (f) quickImportStyles(f); };
  $("quickStylesClear").onclick = () => quickClearStyles().catch(showError);
  state.booted && state.booted.then(() => quickStylesFromStorage()).catch(() => {});
  $("quickMore").onclick = () => { quickReadFields(); quick.open = !quick.open; quickShowMode(); quickSave(); };
  $("quickReset").onclick = quickResetDetails;
  $("quickAllGenres").onclick = () => { quick.allGenres = !quick.allGenres; quickBuildGenres(); };
  $("quickGenreSearch").addEventListener("input", quickFilterGenres);
  $("quickChange").onclick = () => { quick.choosing = true; quickShowMode(); $("quickPick").scrollIntoView({ block: "start" }); $("quickMood").focus({ preventScroll: true }); };
  $("quickDensity").addEventListener("input", () => { quick.opts.density = Number($("quickDensity").value); });
  $("quickMood").onchange = () => { quick.opts.mood = $("quickMood").value; quickSave(); quickAnnounceChoice(); };
  $("quickDuration").onchange = () => { quick.opts.duration = Number($("quickDuration").value); quickSave(); quickAnnounceChoice(); };
  for (const id of ["quickKey", "quickMeter", "quickForm", "quickEnsemble", "quickMelodyStyle", "quickEnding", "quickEnergy", "quickBpm", "quickModulation",
                    "quickDensity", "quickHuman", "quickSwing", "quickChords", "quickSeed", "quickSeconds", "quickBars", "quickLoop", "quickCompact", "quickSecondVoice"]) {
    $(id).addEventListener("change", () => { quickReadFields(); quickShowMode(); quickSave(); });
  }
}

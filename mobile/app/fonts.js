// SoundText Mobile: i SoundFont scelti dall'utente. Gli script di app/ sono caricati in ordine da
// index.html e condividono le variabili globali (vedi app/base.js).
"use strict";

// ------------------------------------------------------------ SoundFont dell'utente
//
// Un file .sf2 dal telefono si tiene in IndexedDB (soundfonts.js) e si puo' usare come SoundFont
// predefinito (al posto della «Base di suoni», che resta caricata sotto) e, traccia per traccia,
// dal mixer. FluidSynth tiene piu' SoundFont insieme: ogni SoundFont oltre al predefinito ha un suo
// scostamento di banco, e le note di una traccia scelgono il banco giusto con un Bank Select scritto nel
// MIDI dal motore (engine.midi_bytes con banks). Le percussioni suonano sempre dal predefinito (e se il pacchetto
// predefinito ha un kit di batteria, banco 128, come il pacchetto elettronico, suona quello).
// I file .sf3 (campioni in Ogg Vorbis) si leggono come gli .sf2: la FluidSynth e' quella con libsndfile.

const fonts = { list: [], defaultId: "", loaded: new Map(), busy: null, autoSounds: true, autoDownload: true };
const FONT_DEFAULT_KEY = "stmobile.soundfont";
const FONT_AUTO_KEY = "stmobile.autosounds";           // «Scegli da solo il pacchetto adatto al brano» (di partenza: si)
const FONT_AUTODL_KEY = "stmobile.autodownload";       // «Scarica da solo i pacchetti consigliati» (solo con il Wi-Fi; di partenza: si)
const FONT_NOBASE_KEY = "stmobile.nobase";             // l'utente ha eliminato la base: non si riscarica da sola
const FONT_BIG_BYTES = 80 * 1048576;

const fontMegabytes = (bytes) => (bytes / 1048576).toLocaleString(I18n.locale, { maximumFractionDigits: 1 });

async function loadFontList() {
  fonts.list = await SoundFonts.list().catch(() => []);
  let saved = "";
  try { saved = localStorage.getItem(FONT_DEFAULT_KEY) || ""; } catch (e) {}
  fonts.defaultId = fonts.list.some((f) => f.id === saved) ? saved : "";
  try {
    fonts.autoSounds = localStorage.getItem(FONT_AUTO_KEY) !== "no";
    fonts.autoDownload = localStorage.getItem(FONT_AUTODL_KEY) !== "no";
  } catch (e) {}
}

// La «base»: un SoundFont che sta sotto tutto (sopra TimGM6mb, sotto i pacchetti) e copre quasi tutti gli strumenti con un suono migliore
const isBaseFont = (font) => !!font && font.name === "soundtext-base.sf3";
const allInOneInstalled = () => fonts.list.some((f) => f.name === "soundtext-completo.sf3");
// (con «Tutti gli strumenti» la base non serve: ha dentro anche la sua batteria e i suoi strumenti, e due file grandi pesano troppo)
const baseFont = () => allInOneInstalled() ? null : (fonts.list.find(isBaseFont) || null);

// La base e' il suono di partenza dell'app: se manca si scarica al primo Play. TimGM6mb resta solo come riserva, per quando la
// base non c'e' (senza rete, col risparmio dati, eliminata dall'utente) e per gli strumenti rari che non contiene.
function baseWanted() {
  if (allInOneInstalled() || fonts.list.some(isBaseFont)) return false;
  if (navigator.connection && navigator.connection.saveData || packHintDismissed.has("base")) return false;      // o il download non e' riuscito
  try { return localStorage.getItem(FONT_NOBASE_KEY) !== "si"; } catch (e) { return true; }
}

async function ensureBaseSounds() {
  if (!baseWanted()) return;
  const base = PACKS.find((p) => p.underlay);
  showSoundsLoading(base.title());
  try {
    await fonts.packInfo;
    if (packBusy) await packBusy;                          // la sta gia' scaricando il Wi-Fi
    else if (base.info) await downloadPack(base, { auto: true });
  } finally { hideSoundsLoading(); }
}

const fontByName = (name) => fonts.list.find((f) => f.name === name) || null;
// il banco di un SoundFont che non e' il predefinito: 1, 2, 3... nell'ordine dell'elenco
const fontBank = (id) => fonts.list.findIndex((f) => f.id === id) + 1;

// ------------------------------------------------------------ la scelta automatica dei suoni (docs, sezione 10)
//
// Per ogni strumento (programma General MIDI) vale il primo SoundFont che lo contiene: quello scelto a mano per la traccia, il
// predefinito dell'utente, poi i pacchetti scaricati, poi la base, poi TimGM6mb. Se l'utente non ha scelto un predefinito, il pacchetto piu'
// adatto al brano diventa il suo predefinito e gli strumenti che quel pacchetto non ha vanno al pacchetto che li ha: si
// caricano solo i pacchetti che il brano usa davvero.

function installedPacks() {
  return PACKS.filter((pack) => !pack.underlay).map((pack) => ({ pack, font: fonts.list.find((f) => f.name === pack.file) })).filter((x) => x.font);
}

// il genere di un brano fatto da «Un brano in 60 secondi» (nel commento «// quick: {...}»), o ""
function songGenre(doc = state.doc) {
  try {
    const m = /^\/\/ quick: (\{.*\})\s*$/m.exec(doc && doc.text || "");
    return m ? JSON.parse(m[1]).genre || "" : "";
  } catch (e) { return ""; }
}

// se un pacchetto ha il suono della traccia: il programma General MIDI o, per il mandolino, la variante (banco/programma)
const packHas = (pack, tr) => tr.bank ? (pack.variants || []).includes(`${tr.bank}/${tr.program}`) : pack.programs.includes(tr.program);

// {defaultId, tracks: {traccia: id del SoundFont}, recommend: il pacchetto da proporre (non scaricato) o null}
function soundPlan(doc = state.doc) {
  const plan = { defaultId: "", tracks: {}, recommend: null };
  if (!fonts.autoSounds || fonts.defaultId || !doc || !state.song || !state.song.info) return plan;
  const tracks = state.song.info.tracks.filter((tr) => !tr.percussion && tr.program !== undefined);
  if (!tracks.length) return plan;
  const genrePack = PACK_FOR_GENRE[songGenre(doc)];
  const covered = (pack) => tracks.filter((tr) => packHas(pack, tr)).length;
  const score = (pack) => covered(pack) + (pack.id === genrePack ? 0.5 : 0);
  const have = installedPacks();
  const all = have.find((x) => x.pack.id === "completo");
  if (all) { plan.defaultId = all.font.id; return plan; }         // un file solo: copre tutto
  const ranked = have.slice().sort((a, b) => score(b.pack) - score(a.pack));
  if (ranked.length && covered(ranked[0].pack)) {
    plan.defaultId = ranked[0].font.id;
    for (const tr of tracks) {
      if (packHas(ranked[0].pack, tr)) continue;
      const other = ranked.find((x) => packHas(x.pack, tr));
      if (other) plan.tracks[tr.name] = other.font.id;
    }
  }
  // il pacchetto consigliato: quello che copre di piu' fra tutti, se copre almeno meta' del brano e non c'e' ancora
  const singles = PACKS.filter((p) => p.id !== "completo" && !p.underlay);
  const best = singles.slice().sort((a, b) => score(b) - score(a))[0];
  const bestInstalled = best && have.some((x) => x.pack.id === best.id);
  if (best && covered(best) * 2 >= tracks.length && !bestInstalled && !(plan.defaultId && covered(best) <= covered(ranked[0].pack))) plan.recommend = best;
  return plan;
}

// Il predefinito in uso: quello dell'utente o, in automatico, il pacchetto adatto al brano
function effectiveDefaultId() {
  return fonts.defaultId || soundPlan().defaultId;
}

// Le scelte del brano aperto: { traccia: SoundFont }, a mano e (se manca) automatiche, solo per i SoundFont che si hanno ancora
function docFonts(doc = state.doc) {
  const chosen = {};
  const plan = soundPlan(doc);
  for (const [track, id] of Object.entries(plan.tracks)) {
    const font = fonts.list.find((f) => f.id === id);
    if (font) chosen[track] = font;
  }
  if (!doc || !doc.fonts) return chosen;
  for (const [track, name] of Object.entries(doc.fonts)) {
    const font = fontByName(name);
    if (font) chosen[track] = font;
  }
  return chosen;
}

// I banchi da scrivere nel MIDI: { traccia: banco } per le tracce con un SoundFont diverso dal predefinito
function fontBanks(doc = state.doc) {
  const banks = {};
  const base = effectiveDefaultId();
  for (const [track, font] of Object.entries(docFonts(doc))) {
    if (font.id !== base) banks[track] = fontBank(font.id);
  }
  return banks;
}

// Cio' che serve al sintetizzatore ora: il predefinito dell'utente e i SoundFont delle tracce.
// Quelli che non servono piu' si scaricano dalla memoria.
async function syncFonts(synth) {
  const needed = new Map();                       // id -> banco (0 = predefinito)
  const underlay = baseFont();
  if (underlay) needed.set(underlay.id, 0);                // per prima: sta sotto il predefinito e i pacchetti
  const base = effectiveDefaultId();
  if (base) needed.set(base, 0);
  for (const font of Object.values(docFonts())) if (!needed.has(font.id)) needed.set(font.id, fontBank(font.id));
  for (const [id, sfid] of [...fonts.loaded]) {
    if (!needed.has(id)) { synth.unloadSFont(sfid); fonts.loaded.delete(id); }
  }
  for (const [id, bank] of needed) {
    if (fonts.loaded.has(id)) continue;
    const meta = fonts.list.find((f) => f.id === id);
    showSoundsLoading(meta ? (meta.title || meta.name) : "");
    try {
      const bytes = await SoundFonts.get(id);
      if (!bytes) throw new Error("vuoto");
      const sfid = await synth.loadSFont(bytes.slice(0));
      if (bank) synth.setSFontBankOffset(sfid, bank);
      fonts.loaded.set(id, sfid);
    } catch (e) {
      console.error(e);
      setStatus(t("Il SoundFont «{name}» non si carica: suona il predefinito.", { name: meta ? meta.name : id }), true);
    } finally {
      hideSoundsLoading();
    }
  }
}

// L'attesa mentre i suoni si caricano (un SF3 si decomprime tutto all'apertura: da uno a diversi secondi): una striscia in
// cima alla pagina con il cerchio che gira, il Play fermo e l'annuncio per lo screen reader. Si puo' annidare.
const soundsLoading = { depth: 0, playWasDisabled: false };

function showSoundsLoading(name) {
  if (soundsLoading.depth++ === 0) {
    soundsLoading.playWasDisabled = $("play").disabled;
    $("play").disabled = true;
    $("play").setAttribute("aria-busy", "true");
    document.body.classList.add("loading-sounds");
  }
  $("soundsLoadingTitle").textContent = t("Carico i suoni…");
  $("soundsLoadingText").textContent = name
    ? t("«{name}»: aspetta qualche secondo, poi si suona.", { name })
    : t("Aspetta qualche secondo, poi si suona.");
  $("soundsLoading").hidden = false;
}

function hideSoundsLoading() {
  if (--soundsLoading.depth > 0) return;
  soundsLoading.depth = 0;
  $("soundsLoading").hidden = true;
  $("play").disabled = soundsLoading.playWasDisabled;
  $("play").removeAttribute("aria-busy");
  document.body.classList.remove("loading-sounds");
}

// ------------------------------------------------------------ il pacchetto consigliato per il brano

const packHintDismissed = new Set();               // i pacchetti che l'utente ha chiuso, fino al prossimo avvio

function onWifi() {
  const c = navigator.connection;
  return !!c && c.type === "wifi";
}

// Il nome con cui si mostra un SoundFont: quello del pacchetto di SoundText o il nome del file
function fontLabel(font) {
  const pack = PACKS.find((p) => p.file === font.name);
  return pack ? pack.title() : (font.title || font.name);
}

// «Suoni: ...» sotto il nome del brano: il SoundFont in uso (predefinito, scelto da te o dal pacchetto adatto al brano) e quelli
// assegnati a singole tracce
function renderSoundsInUse() {
  const line = $("nowSounds");
  if (!line) return;
  if (!state.doc) { line.hidden = true; if ($("quickSounds")) $("quickSounds").hidden = true; return; }
  const names = [];
  const base = effectiveDefaultId();
  const chosen = base && fonts.list.find((f) => f.id === base);
  if (chosen) names.push(fontLabel(chosen));
  for (const font of Object.values(docFonts())) {
    const label = fontLabel(font);
    if (!names.includes(label)) names.push(label);
  }
  const underlay = baseFont();
  const bottom = underlay || (baseWanted() && !state.synth) ? PACKS.find((p) => p.underlay).title() : t("TimGM6mb (riserva)");
  if (!names.includes(bottom) && !(allInOneInstalled() && names.length)) names.push(bottom);
  line.textContent = t("Suoni: {names}", { names: names.join(" + ") });
  line.title = line.textContent;
  line.setAttribute("aria-label", `${line.textContent}. ${t("Apri le impostazioni dei suoni")}`);
  line.hidden = false;
  const inDialog = $("quickSounds");                  // la stessa riga nel dialogo «Un brano in 60 secondi», sotto il riepilogo
  if (inDialog) { inDialog.textContent = line.textContent; inDialog.hidden = $("quickResult").hidden; }
}

function renderPackHint() {
  renderSoundsInUse();
  const box = $("packHint");
  if (!box) return;
  const plan = soundPlan();
  let pack = plan.recommend && PACKS.find((p) => p.id === plan.recommend.id);
  const baseP = PACKS.find((p) => p.underlay);
  // prima di tutto un pacchetto che il brano usa ed e' stato rifatto: chi ha quello vecchio lo aggiorna da qui
  const stale = packToUpdate(plan);
  if (stale) pack = stale;
  // la base, se manca: col Wi-Fi si scarica subito, altrimenti ci pensa il primo Play
  if (!stale && baseWanted() && fonts.autoDownload && onWifi()) pack = baseP;
  box.hidden = true;
  const quickGet = $("quickSoundsGet");                  // lo stesso suggerimento nel dialogo «Un brano in 60 secondi», dove l'avviso in alto non si vede
  if (quickGet) quickGet.hidden = true;
  if (!pack || !pack.info || packHintDismissed.has(pack.id) || packBusy) return;
  if (fonts.autoDownload && onWifi()) { downloadPack(pack, { auto: true }).catch(showError); return; }
  const size = fontMegabytes(pack.info.bytes);
  if (quickGet) {
    quickGet.textContent = stale ? t("Aggiorna «{title}» ({size} MB)", { title: pack.title(), size })
      : t("Scarica «{title}» ({size} MB) per questo brano", { title: pack.title(), size });
    quickGet.onclick = () => { quickGet.hidden = true; downloadPack(pack).catch(showError); };
    quickGet.hidden = pack.underlay || $("quickResult").hidden;      // per la base basta l'avviso in alto: nel dialogo solo i pacchetti del brano
  }
  $("packHintText").textContent = stale
    ? t("C'è una versione nuova del pacchetto che hai sul telefono: {size} MB. Prende il suo posto.", { size })
    : t("Questo brano suona meglio con «{title}» ({size} MB).", { title: pack.title(), size });
  $("packHintGet").textContent = stale ? t("Aggiorna «{title}» ({size} MB)", { title: pack.title(), size }) : t("Scarica");
  $("packHintGet").onclick = () => { box.hidden = true; downloadPack(pack).catch(showError); };
  $("packHintClose").onclick = () => { packHintDismissed.add(pack.id); box.hidden = true; };
  box.hidden = false;
}

// Dopo aver cambiato il SoundFont predefinito: il sintetizzatore si rifa' al prossimo Play
function resetSynth() {
  if (state.playing) pause();
  if (state.synthNode) { try { state.synthNode.disconnect(); } catch (e) {} }
  if (state.fxChain) { state.fxChain.dispose(); state.fxChain = null; }
  // Un sintetizzatore nuovo vuole anche un contesto audio nuovo: il FluidSynth in WebAssembly vive nello spazio del
  // contesto, e ricrearlo nello stesso si rompe («null function» al caricamento del SoundFont). Il prossimo tocco
  // (unlockInGesture) ne crea uno.
  // Chiudere il contesto basta a liberare il sintetizzatore: synth.close() lo fa andare in crash
  // («memory access out of bounds» in _delete_fluid_player) mentre l'AudioWorklet lavora ancora.
  if (state.ctx) { try { state.ctx.close(); } catch (e) {} }
  state.ctx = null;
  state.synth = null;
  state.synthNode = null;
  state.audioReady = null;
  fonts.loaded.clear();
}

// ---- la schermata

function renderFonts() {
  renderSoundsInUse();
  const ul = $("sfList");
  ul.innerHTML = "";
  const row = (id, title, detail, extra) => {
    const li = document.createElement("li");
    const label = document.createElement("label");
    const radio = document.createElement("input");
    radio.type = "radio"; radio.name = "sfDefault"; radio.checked = fonts.defaultId === id;
    radio.onchange = () => setDefaultFont(id).catch(showError);
    const text = document.createElement("span");
    text.textContent = title;
    const small = document.createElement("small");
    small.textContent = detail;
    text.append(small);
    label.append(radio, text);
    li.append(label);
    if (extra) li.append(extra);
    ul.append(li);
  };
  // il predefinito dell'app e' la base, scaricata o no; TimGM6mb si nomina solo quando suona davvero lui
  const baseP = PACKS.find((p) => p.underlay), mine = fonts.list.find(isBaseFont);
  const size = fontMegabytes(mine ? mine.size : baseP.info ? baseP.info.bytes : 22764856);
  const first = !mine && !baseWanted() && !allInOneInstalled() ? [t("TimGM6mb (riserva)"), t("{size} MB · suona finché manca la «Base di suoni»", { size: fontMegabytes(5969788) })]
    : [baseP.title(), mine ? t("{size} MB · predefinito dell'app", { size }) : t("{size} MB · predefinito dell'app, si scarica al primo Play", { size })];
  const drop = mine && document.createElement("button");
  if (drop) {
    drop.textContent = t("Elimina");
    drop.className = "danger";
    drop.setAttribute("aria-label", t("Elimina il SoundFont {name}", { name: mine.name }));
    drop.onclick = () => removeFont(mine.id).catch(showError);
  }
  row("", first[0], first[1], drop);
  for (const f of fonts.list) {
    if (isBaseFont(f)) continue;
    const del = document.createElement("button");
    del.textContent = t("Elimina");
    del.className = "danger";
    del.setAttribute("aria-label", t("Elimina il SoundFont {name}", { name: f.name }));
    del.onclick = () => removeFont(f.id).catch(showError);
    row(f.id, f.title && f.title !== f.name ? f.title : f.name, `${f.name} · ${t("{size} MB", { size: fontMegabytes(f.size) })}` +
        (f.size > FONT_BIG_BYTES ? " · " + t("grande: su un telefono con poca memoria può non caricarsi") : ""), del);
  }
  $("sfHint").hidden = fonts.list.some((f) => !isBaseFont(f));
  if (typeof renderPack === "function") renderPack();
}

function fontSay(text, error = false) {
  $("sfStatus").textContent = text;
  $("sfStatus").classList.toggle("error", error);
}

async function setDefaultFont(id) {
  fonts.defaultId = id;
  try { localStorage.setItem(FONT_DEFAULT_KEY, id); } catch (e) {}
  resetSynth();
  renderFonts();
  renderMixer();
  fontSay(id ? t("SoundFont predefinito cambiato: lo senti dal prossimo Play.") : t("Di nuovo il SoundFont incluso."));
}

async function addFont(file, sha256 = "") {
  fontSay(t("Salvo «{name}»…", { name: file.name }));
  try {
    const meta = await SoundFonts.add(file, sha256);
    await loadFontList();
    // stesso file ricaricato: se era in uso, si ricarica anche nel sintetizzatore
    if (state.synth && fonts.loaded.has(meta.id)) resetSynth();
    renderFonts();
    renderMixer();
    fontSay(t("«{name}» è tra i tuoi SoundFont ({size} MB). Scegli «{title}» come predefinito o assegnalo a una traccia dal mixer.",
              { name: meta.name, size: fontMegabytes(meta.size), title: meta.title || meta.name }));
    return meta;
  } catch (e) {
    if (e instanceof SoundFontError) {
      fontSay(t("«{name}» non è un SoundFont .sf2 o .sf3.", { name: file.name }), true);
    } else {
      fontSay(t("Non riesco a salvare «{name}»: {message}", { name: file.name, message: e.message }), true);
    }
    return null;
  }
}

async function removeFont(id) {
  const font = fonts.list.find((f) => f.id === id);
  if (!font || !confirm(t("Eliminare il SoundFont «{name}» dal telefono?", { name: font.name }))) return;
  await SoundFonts.remove(id);
  if (isBaseFont(font)) { try { localStorage.setItem(FONT_NOBASE_KEY, "si"); } catch (e) {} }
  const wasDefault = fonts.defaultId === id;
  await loadFontList();
  if (wasDefault) { try { localStorage.setItem(FONT_DEFAULT_KEY, ""); } catch (e) {} }
  if (state.synth && (wasDefault || fonts.loaded.has(id))) resetSynth();
  renderFonts();
  renderMixer();
  renderMidi().catch(showError);
}

// Il SoundFont di una traccia: "" il predefinito, altrimenti il nome di uno di quelli dell'utente. Si sceglie dal menu «⋯» del
// mixer; quello scelto si vede accanto al nome della traccia.
const fontChoices = () => fonts.list.filter((f) => !isBaseFont(f));

function trackFont(name) {
  const chosen = (state.doc && state.doc.fonts && state.doc.fonts[name]) || "";
  return fontChoices().some((f) => f.name === chosen) ? chosen : "";
}

function setTrackFont(name, font) {
  const doc = state.doc;
  if (!doc) return;
  doc.fonts = doc.fonts || {};
  if (font) doc.fonts[name] = font; else delete doc.fonts[name];
  saveDoc().catch(() => {});
  renderMixer();
  renderSoundsInUse();
  renderMidi().catch(showError);
}

function chooseTrackFont(name) {
  const now = trackFont(name);
  const item = (label, value) => [(value === now ? "✓ " : "") + label, () => setTrackFont(name, value)];
  sheet(t("SoundFont di {name}", { name }), [item(t("SoundFont: predefinito"), ""), ...fontChoices().map((f) => item(fontLabel(f), f.name))]);
}

// ------------------------------------------------------------ i pacchetti di strumenti
//
// Un SoundFont .sf3 (compresso) leggero per famiglia di strumenti, costruito da mobile/tools/costruisci_sf3.py dalle librerie
// libere (CC0 e CC BY): l'orchestra (archi, legni, ottoni, arpa, timpani), l'elettrico (piani elettrici, chitarre, bassi)... Si
// scaricano a richiesta, mai al primo avvio, e dopo si usano come ogni altro SoundFont: predefinito sopra la base, che resta
// per gli altri strumenti, o assegnati a una traccia dal mixer. Ogni file sta sullo stesso sito (vendor/soundfont/), con il suo
// SHA-256 e l'elenco degli strumenti in un .json accanto.

const PACKS = [
  { id: "base", underlay: true, programs: [], replaces: [],
    title: () => t("Base di suoni"),
    what: () => t("Un suono migliore per quasi tutti gli strumenti: pianoforte, chitarre, bassi, archi, ottoni, sax, flauti, sintetizzatori e più kit di batteria."),
    license: () => t("licenza MIT (MuseScore General)") },
  { id: "completo", programs: [0,1,4,5,6,7,9,11,12,13,14,15,16,17,18,19,21,22,24,25,26,27,28,29,30,32,33,34,35,36,38,39,40,41,42,43,44,45,46,47,48,49,50,52,53,56,57,58,59,60,61,64,65,66,67,68,70,71,72,73,75,77,79,80,81,88,89,90,95,104,105,107,108,110,111,114], variants: ["16/25"], replaces: ["soundtext-orchestra.sf2", "soundtext-orchestra.sf3", "soundtext-acustico.sf3", "soundtext-elettrico.sf3", "soundtext-elettronico.sf3"],
    title: () => t("Tutti gli strumenti"),
    what: () => t("Orchestra, acustico, elettrico, elettronico e batteria in un solo file: ogni strumento ha il suo suono, senza scegliere un pacchetto."),
    license: () => t("licenze CC0, pubblico dominio, CC BY 3.0 (Greg Sullivan, Wurlitzer) e MIT (MuseScore General)") },
  { id: "orchestra", programs: [6,9,11,12,13,14,40,41,42,43,44,45,46,47,48,49,56,57,58,59,60,61,68,70,71,72,73], replaces: ["soundtext-orchestra.sf2"],       // la prima versione (46 MB): chi l'ha scaricata riceve quella compressa
    title: () => t("Pacchetto orchestra"),
    what: () => t("Archi, legni, ottoni, arpa, timpani e altri strumenti d'orchestra, più vicini al suono del computer."),
    license: () => t("licenza CC0 (VSCO 2 CE e VCSL)") },
  { id: "acustico", programs: [0,1,21,24,25,26,32,40,56,65,66,71],
    title: () => t("Pacchetto acustico"),
    what: () => t("Pianoforti, chitarre acustiche, contrabbasso, fisarmonica, sax, tromba, violino e clarinetto: per jazz, swing, bossa, country, ballata e valzer."),
    license: () => t("licenze CC0 e pubblico dominio") },
  { id: "elettrico", programs: [4,5,16,17,18,27,28,29,30,33,34,35,36],
    title: () => t("Pacchetto elettrico"),
    what: () => t("Piani elettrici, organi, chitarre pulite, stoppate e distorte e bassi: per rock, blues, funk, soul e pop elettrico."),
    license: () => t("licenze CC0 (FreePats) e CC BY 3.0 (Greg Sullivan, Wurlitzer)") },
  { id: "elettronico", programs: [38,39,80,81,88,89,90,95],
    title: () => t("Pacchetto elettronico"),
    what: () => t("Bassi, lead e pad sintetizzati e una batteria elettronica: per elettronica, lo-fi, disco e pop."),
    license: () => t("suoni generati, senza licenze di terzi") },
];
for (const p of PACKS) { p.file = `soundtext-${p.id}.sf3`; p.url = `vendor/soundfont/${p.file}`; p.infoUrl = `vendor/soundfont/soundtext-${p.id}.json`; p.info = null; }
let packBusy = null;                                       // il download in corso (una promessa), o null

// Il pacchetto che ogni genere di «Un brano in 60 secondi» preferisce, quando piu' di uno copre gli strumenti (core/quicksong.py)
const PACK_FOR_GENRE = {
  rock: "elettrico", punk: "elettrico", metal: "elettrico", funk: "elettrico", soul: "elettrico", disco: "elettrico",
  blues: "elettrico", reggae: "elettrico", rocknroll: "elettrico",
  jazz: "acustico", swing: "acustico", bossa: "acustico", samba: "acustico", chacha: "acustico", country: "acustico",
  pop: "acustico", ballata: "acustico", valzer: "acustico", ballata68: "acustico", afro68: "acustico", balcanico78: "acustico",
  elettronica: "elettronico", lofi: "elettronico", orchestrale: "orchestra", marcia: "orchestra",
  ska: "elettrico", grunge: "elettrico", hiphop: "elettronico", polka: "acustico", mazurka: "acustico", tarantella: "acustico",
  pianosolo: "acustico", chitarrasola: "acustico", minuetto: "orchestra", preludio: "acustico", corale: "orchestra",
  bigband: "acustico", fusion: "elettrico", newwave: "elettronico", psichedelico: "elettrico",
  modale: "acustico", bluesacustico: "acustico", rurale: "acustico", folk: "acustico", sinfonica: "orchestra",
  quartetto: "orchestra", concerto: "orchestra", notturno: "acustico", reel: "acustico", tango: "acustico", napoletana: "acustico",
  ragtime: "acustico", klezmer: "acustico", gospel: "acustico", flamenco: "acustico", rumba: "acustico", salsa: "acustico",
};

const hex = (buf) => [...new Uint8Array(buf)].map((b) => b.toString(16).padStart(2, "0")).join("");

function buildPackBoxes() {
  const host = $("sfPacks");
  host.replaceChildren();
  for (const p of PACKS) {
    const box = document.createElement("div");
    box.className = "sf-pack";
    box.hidden = true;
    const title = document.createElement("strong");
    p.infoEl = document.createElement("p");
    p.infoEl.className = "hint";
    const label = document.createElement("label");
    label.className = "check";
    p.defaultEl = document.createElement("input");
    p.defaultEl.type = "checkbox";
    p.defaultEl.checked = false;                     // di partenza no: il pacchetto adatto lo sceglie il brano
    const span = document.createElement("span");
    span.textContent = t("Usalo come SoundFont predefinito dopo il download");
    label.append(p.defaultEl, document.createTextNode(" "), span);
    label.hidden = !!p.underlay;                     // la base non diventa il predefinito: sta sempre sotto
    p.getEl = document.createElement("button");
    p.getEl.onclick = () => downloadPack(p).catch(showError);
    p.barEl = document.createElement("progress");
    p.barEl.max = 1;
    p.barEl.value = 0;
    p.barEl.hidden = true;
    p.barEl.setAttribute("aria-label", t("Avanzamento del download"));
    p.titleEl = title;
    p.boxEl = box;
    box.append(title, p.infoEl, label, p.getEl, p.barEl);
    host.append(box);
  }
}

async function loadPackInfo() {
  await Promise.all(PACKS.map(async (p) => {
    try {
      const r = await fetch(p.infoUrl, { cache: "no-cache" });
      p.info = r.ok ? await r.json() : null;
    } catch (e) {
      p.info = null;                        // senza rete e mai scaricato: il pacchetto non si offre
    }
  }));
  await hashPacks();
  renderPack();
}

// L'impronta dei pacchetti salvati senza (scaricati da una versione di prima, o aggiunti come file): si calcola una volta sola e
// resta. Serve solo se la dimensione e' quella pubblicata: se e' un'altra, il pacchetto e' gia' vecchio cosi'
async function hashPacks() {
  for (const p of PACKS) {
    const mine = fonts.list.find((f) => f.name === p.file);
    if (!mine || mine.sha256 || !p.info || mine.size !== p.info.bytes) continue;
    try {
      const data = await SoundFonts.get(mine.id);
      if (!data) continue;
      const sha256 = hex(await crypto.subtle.digest("SHA-256", data));
      await SoundFonts.setHash(mine.id, sha256);
      mine.sha256 = sha256;
    } catch (e) {
      console.warn(e);                      // si riprova al prossimo avvio
    }
  }
}

// Il pacchetto c'e' ma non e' quello pubblicato ora: si propone di aggiornarlo. Un pacchetto rifatto puo' avere la stessa
// dimensione (un'intonazione corretta), quindi conta anche l'impronta, quando c'e'
function packOutdated(p, list = fonts.list) {
  const mine = list.find((f) => f.name === p.file);
  return !!(mine && p.info && (mine.size !== p.info.bytes || (mine.sha256 && p.info.sha256 && mine.sha256 !== p.info.sha256)));
}

// Il pacchetto da aggiornare fra quelli che suonano nel brano aperto (il predefinito, quelli delle tracce, la base), o null
function packToUpdate(plan) {
  const used = new Set([fonts.defaultId || plan.defaultId, ...Object.values(docFonts()).map((f) => f.id)]);
  const base = baseFont();
  if (base) used.add(base.id);
  return PACKS.find((p) => packOutdated(p, fonts.list.filter((f) => used.has(f.id))) && !packHintDismissed.has(p.id)) || null;
}

function renderPack() {
  for (const p of PACKS) {
    if (!p.boxEl) continue;                          // i riquadri si costruiscono in setupFonts
    const installed = fonts.list.some((f) => f.name === p.file);
    const legacy = (p.replaces || []).some((n) => fonts.list.some((f) => f.name === n));
    const allInOne = PACKS.find((x) => x.id === "completo");
    const coveredByAll = p.id !== "completo" && !p.underlay && allInOne && fonts.list.some((f) => f.name === allInOne.file);
    const outdated = packOutdated(p);
    p.boxEl.hidden = !p.info || (installed && !outdated) || coveredByAll;
    if (!p.info) continue;
    const size = fontMegabytes(p.info.bytes);
    p.titleEl.textContent = p.title();
    p.defaultEl.parentElement.hidden = !!p.underlay || outdated;      // un aggiornamento non cambia il predefinito
    p.infoEl.textContent = outdated
      ? t("C'è una versione nuova del pacchetto che hai sul telefono: {size} MB. Prende il suo posto.", { size })
      : legacy && p.id === "orchestra"
      ? t("Una versione più leggera del pacchetto orchestra: stesso suono, {size} MB invece di 46. Sostituisce quella che hai sul telefono.", { size })
      : legacy
        ? `${p.what()} ${t("{size} MB, {license}. Sostituisce i pacchetti che hai sul telefono.", { size, license: p.license() })}`
        : `${p.what()} ${t("{size} MB, {license}. Si scarica una volta sola e resta sul telefono.", { size, license: p.license() })}`;
    p.getEl.textContent = outdated ? t("Aggiorna «{title}» ({size} MB)", { title: p.title(), size })
      : t("Scarica «{title}» ({size} MB)", { title: p.title(), size });
    p.getEl.disabled = !!packBusy;
  }
}

async function downloadPack(p, opts = {}) {
  if (packBusy || !p.info) return;
  if (!opts.auto && !confirm(t("Scarico «{title}»: {size} MB. Meglio con il Wi-Fi. Continuo?", { title: p.title(), size: fontMegabytes(p.info.bytes) }))) return;
  const updating = packOutdated(p);
  let finished;
  packBusy = new Promise((resolve) => { finished = resolve; });
  renderPack();
  const bar = p.barEl;
  bar.hidden = false;
  bar.value = 0;
  try {
    const resp = await fetch(p.url);
    if (!resp.ok) throw new Error(t("Pacchetto non trovato ({status})", { status: resp.status }));
    const chunks = [];
    let got = 0;
    const reader = resp.body && resp.body.getReader ? resp.body.getReader() : null;
    if (reader) {
      for (;;) {
        const { done, value } = await reader.read();
        if (done) break;
        chunks.push(value);
        got += value.length;
        bar.value = got / p.info.bytes;
        const said = t("Scarico «{title}»… {done} di {size} MB", { title: p.title(), done: fontMegabytes(got), size: fontMegabytes(p.info.bytes) });
        fontSay(said);
        if (soundsLoading.depth && p.underlay) $("soundsLoadingText").textContent = said;
      }
    } else {
      chunks.push(new Uint8Array(await resp.arrayBuffer()));
    }
    const blob = new Blob(chunks);
    if (blob.size !== p.info.bytes) throw new Error(t("Il file scaricato è incompleto: riprova."));
    fontSay(t("Controllo il file…"));
    if (hex(await crypto.subtle.digest("SHA-256", await blob.arrayBuffer())) !== p.info.sha256) {
      throw new Error(t("Il file scaricato non è quello atteso (controllo SHA-256): riprova."));
    }
    const replaced = fonts.list.filter((f) => (p.replaces || []).includes(f.name));
    const legacyWasDefault = replaced.some((f) => fonts.defaultId === f.id);
    const saved = await addFont(new File([blob], p.file), p.info.sha256);
    const added = saved && fonts.list.find((f) => f.name === p.file);
    if (!saved) packHintDismissed.add(p.id);       // non salvato (spazio finito): il perche' l'ha detto addFont, e da solo non si riscarica
    if (p.underlay) { try { localStorage.removeItem(FONT_NOBASE_KEY); } catch (e) {} }
    if (p.underlay && state.synth) resetSynth();                // la base va caricata sotto tutto: il sintetizzatore si rifa'
    if (replaced.length && added) {                // il nuovo file prende il posto dei vecchi: si libera lo spazio
      for (const f of replaced) await SoundFonts.remove(f.id);
      await loadFontList();
      if (state.synth) resetSynth();
    }
    if (!saved) {
      renderFonts();
    } else if (updating) {
      fontSay(t("«{title}» aggiornato. Lo senti dal prossimo Play.", { title: p.title() }));
    } else if (p.underlay) {
      fontSay(t("«{title}» pronta: suona sotto tutti i pacchetti. La senti dal prossimo Play.", { title: p.title() }));
    } else if (added && (legacyWasDefault || (!opts.auto && p.defaultEl.checked))) {
      await setDefaultFont(added.id);
      fontSay(t("«{title}» pronto: è il SoundFont predefinito. Lo senti dal prossimo Play.", { title: p.title() }));
    } else {
      fontSay(t("«{title}» pronto. Sceglilo come predefinito dall'elenco, o assegnalo a una traccia dal mixer.", { title: p.title() }));
    }
  } catch (e) {
    console.error(e);
    if (opts.auto) packHintDismissed.add(p.id);      // da solo si prova una volta: il riquadro del pacchetto resta
    renderFonts();
    fontSay(t("Non riesco a scaricare il pacchetto: {message}", { message: e.message || String(e) }), true);
  }
  packBusy = null;
  finished();
  bar.hidden = true;
  renderPack();
  renderMidi().catch(showError);                // i banchi del MIDI seguono il pacchetto adatto al brano
  renderPackHint();
}

async function setupFonts() {
  buildPackBoxes();
  await loadFontList();
  renderFonts();
  $("sfAuto").checked = fonts.autoSounds;
  $("sfAutoDl").checked = fonts.autoDownload;
  $("sfAuto").onchange = () => {
    fonts.autoSounds = $("sfAuto").checked;
    try { localStorage.setItem(FONT_AUTO_KEY, fonts.autoSounds ? "si" : "no"); } catch (e) {}
    if (state.synth) resetSynth();
    renderMidi().catch(showError);
    renderPackHint();
  };
  $("sfAutoDl").onchange = () => {
    fonts.autoDownload = $("sfAutoDl").checked;
    try { localStorage.setItem(FONT_AUTODL_KEY, fonts.autoDownload ? "si" : "no"); } catch (e) {}
    renderPackHint();
  };
  fonts.packInfo = loadPackInfo();
  fonts.packInfo.then(() => { renderFonts(); renderPackHint(); });
  $("sfFile").onchange = (ev) => {
    const f = ev.target.files[0];
    ev.target.value = "";
    if (f) addFont(f);
  };
}

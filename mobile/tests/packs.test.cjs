// Un pacchetto di strumenti rifatto arriva anche a chi ha quello vecchio (mobile/sw.js, mobile/app/fonts.js).
"use strict";

const test = require("node:test");
const assert = require("node:assert");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

const read = (name) => fs.readFileSync(path.join(__dirname, "..", name), "utf8");
const BASE = "https://esempio.test/app/";

// il service worker con una rete e delle cache finte
function worker(network) {
  const stores = new Map(), handlers = {};
  const cache = (name) => {
    if (!stores.has(name)) stores.set(name, new Map());
    const m = stores.get(name);
    const key = (r) => (typeof r === "string" ? r : r.url);
    return { match: async (r) => m.get(key(r)), put: async (r, v) => { m.set(key(r), v); }, keys: async () => [...m.keys()].map((url) => ({ url })),
             delete: async (r) => m.delete(key(r)) };
  };
  const self = { addEventListener: (n, f) => { handlers[n] = f; }, location: { origin: "https://esempio.test" }, registration: { scope: BASE },
                 clients: { claim: async () => {} } };
  const caches = { open: async (n) => cache(n), keys: async () => [...stores.keys()], delete: async (n) => stores.delete(n) };
  const fetch = async (r) => { if (!network.up) throw new TypeError("rete"); const body = network.files[r.url]; return { ok: true, body, clone() { return this; } }; };
  vm.runInNewContext(read("sw.js"), { self, caches, fetch, URL, Headers, Response, Request });
  const get = async (p) => { let out; handlers.fetch({ request: { method: "GET", url: BASE + p, mode: "cors", destination: "" }, respondWith: (x) => { out = x; } }); return (await out).body; };
  const activate = async () => { let out; handlers.activate({ waitUntil: (x) => { out = x; } }); await out; };
  return { get, activate, caches };
}

test("la scheda di un pacchetto viene dalla rete, e senza rete resta l'ultima letta", async () => {
  const info = "vendor/soundfont/soundtext-orchestra.json", lib = "vendor/pyodide/pyodide.js";
  const network = { up: true, files: { [BASE + info]: "vecchia", [BASE + lib]: "uno" } };
  const sw = worker(network);
  assert.strictEqual(await sw.get(info), "vecchia");
  assert.strictEqual(await sw.get(lib), "uno");
  network.files = { [BASE + info]: "nuova", [BASE + lib]: "due" };
  assert.strictEqual(await sw.get(info), "nuova");
  assert.strictEqual(await sw.get(lib), "uno");                    // il resto di vendor/ resta com'era
  network.up = false;
  assert.strictEqual(await sw.get(info), "nuova");
});

test("le schede tenute dalle versioni di prima si tolgono, il resto no", async () => {
  const sw = worker({ up: true, files: {} });
  const vendor = await sw.caches.open("stmobile-vendor-v1");
  for (const f of ["soundfont/soundtext-orchestra.json", "soundfont/TimGM6mb.sf2"]) await vendor.put(`${BASE}vendor/${f}`, "x");
  await sw.activate();
  assert.deepStrictEqual((await vendor.keys()).map((r) => r.url), [`${BASE}vendor/soundfont/TimGM6mb.sf2`]);
});

test("un pacchetto installato si propone di nuovo solo se quello pubblicato e' cambiato", () => {
  const body = read("app/fonts.js").match(/function packOutdated[\s\S]*?\n}\n/)[0];
  const packOutdated = vm.runInNewContext(`const fonts = { list: [] }; (${body})`);
  const p = { file: "soundtext-orchestra.sf3", info: { bytes: 200 } };
  assert.strictEqual(packOutdated(p, []), false);
  assert.strictEqual(packOutdated(p, [{ name: p.file, size: 200 }]), false);
  assert.strictEqual(packOutdated(p, [{ name: p.file, size: 100 }]), true);
  assert.strictEqual(packOutdated({ ...p, info: null }, [{ name: p.file, size: 100 }]), false);       // senza rete
  const q = { file: p.file, info: { bytes: 200, sha256: "nuova" } };                                 // rifatto con la stessa dimensione
  assert.strictEqual(packOutdated(q, [{ name: p.file, size: 200, sha256: "vecchia" }]), true);
  assert.strictEqual(packOutdated(q, [{ name: p.file, size: 200, sha256: "nuova" }]), false);
  assert.strictEqual(packOutdated(q, [{ name: p.file, size: 200 }]), false);                          // impronta non ancora calcolata
});

test("l'impronta di un pacchetto salvato senza si calcola una volta, solo se la dimensione e' quella pubblicata", async () => {
  const src = read("app/fonts.js");
  const body = src.match(/async function hashPacks[\s\S]*?\n}\n/)[0], hex = src.match(/const hex = .*\n/)[0];
  const outdated = src.match(/function packOutdated[\s\S]*?\n}\n/)[0];
  const old = new Uint8Array([1, 2, 3]), sha = (b) => require("node:crypto").createHash("sha256").update(b).digest("hex");
  const reads = [], written = {};
  const PACKS = ["a", "b", "c", "d"].map((id) => ({ file: `${id}.sf3`, info: { bytes: 3, sha256: sha(new Uint8Array([1, 2, 4])) } }));
  PACKS[3].info = null;                                                                               // senza rete
  const list = [{ id: "1", name: "a.sf3", size: 3 }, { id: "2", name: "b.sf3", size: 9 }, { id: "3", name: "c.sf3", size: 3, sha256: "x" },
    { id: "4", name: "d.sf3", size: 3 }, { id: "5", name: "mio.sf2", size: 3 }];
  const SoundFonts = { get: async (id) => { reads.push(id); return old.buffer; }, setHash: async (id, h) => { written[id] = h; } };
  const ctx = vm.createContext({ PACKS, fonts: { list }, SoundFonts, crypto: require("node:crypto").webcrypto, console, Uint8Array });
  vm.runInContext(`${hex} ${body} ${outdated}`, ctx);
  await vm.runInContext("hashPacks()", ctx);
  await vm.runInContext("hashPacks()", ctx);
  assert.deepStrictEqual(reads, ["1"]);
  assert.deepStrictEqual(written, { 1: sha(old) });
  assert.strictEqual(vm.runInContext("packOutdated(PACKS[0])", ctx), true);
});

test("il pacchetto vecchio che il brano usa si propone di aggiornarlo, gli altri no", () => {
  const src = read("app/fonts.js");
  const take = (name) => src.match(new RegExp(`function ${name}[\\s\\S]*?\\n}\\n`))[0];
  const run = ({ list, defaultId = "", plan = "", tracks = {}, base = null, dismissed = [] }) => vm.runInNewContext(`
    const PACKS = [{ id: "acustico", file: "a.sf3", info: { bytes: 200 } }, { id: "orchestra", file: "o.sf3", info: { bytes: 300 } }, { id: "base", file: "b.sf3", underlay: true, info: { bytes: 400 } }];
    const packHintDismissed = new Set(dismissed), fonts = { list, defaultId };
    const baseFont = () => base, docFonts = () => tracks;
    ${take("packOutdated")} ${take("packToUpdate")}
    (packToUpdate({ defaultId: plan }) || {}).id`, { list, defaultId, plan, tracks, base, dismissed });
  const old = { id: "1", name: "a.sf3", size: 100 }, fresh = { id: "1", name: "a.sf3", size: 200 }, other = { id: "2", name: "o.sf3", size: 100 };
  const oldBase = { id: "3", name: "b.sf3", size: 100 };
  assert.strictEqual(run({ list: [old], plan: "1" }), "acustico");                    // scelto dal brano
  assert.strictEqual(run({ list: [old], defaultId: "1" }), "acustico");               // scelto dall'utente
  assert.strictEqual(run({ list: [fresh], plan: "1" }), undefined);                   // gia' nuovo
  assert.strictEqual(run({ list: [fresh, other], plan: "1" }), undefined);            // vecchio, ma il brano non lo usa
  assert.strictEqual(run({ list: [fresh, other], plan: "1", tracks: { Clarinet: other } }), "orchestra");
  assert.strictEqual(run({ list: [old], plan: "1", dismissed: ["acustico"] }), undefined);
  assert.strictEqual(run({ list: [oldBase], base: oldBase }), "base");
});

// ensureBaseSounds con un telefono finto: quante volte scarica la base
async function firstPlay({ list = [], saveData = false, removed = false, info = { bytes: 5 }, busy = false, fails = false, plays = 1 }) {
  const src = read("app/fonts.js");
  const take = (name) => src.match(new RegExp(`(async )?function ${name}[\\s\\S]*?\\n}\\n`))[0];
  const box = { list, info, fails, plays, busy, Promise, navigator: { connection: { saveData } }, localStorage: { getItem: () => (removed ? "si" : null) } };
  return vm.runInNewContext(`(async () => {
    const PACKS = [{ id: "base", underlay: true, title: () => "Base", info }], packHintDismissed = new Set(), FONT_NOBASE_KEY = "k";
    const fonts = { list, packInfo: Promise.resolve() }, isBaseFont = (f) => f.name === "soundtext-base.sf3";
    const allInOneInstalled = () => list.some((f) => f.name === "soundtext-completo.sf3");
    let depth = 0, downloads = 0, packBusy = busy ? Promise.resolve().then(() => { list.push({ name: "soundtext-base.sf3" }); }) : null;
    const showSoundsLoading = () => { depth++; }, hideSoundsLoading = () => { depth--; };
    const downloadPack = async (p) => { downloads++; if (fails) packHintDismissed.add(p.id); else list.push({ name: "soundtext-base.sf3" }); };
    ${take("baseWanted")} ${take("ensureBaseSounds")}
    for (let i = 0; i < plays; i++) await ensureBaseSounds();
    return [downloads, depth];
  })()`, box);
}

test("al primo Play si scarica la base di suoni, una volta sola", async () => {
  const count = async (o) => { const [n, depth] = await firstPlay(o); assert.strictEqual(depth, 0); return n; };
  assert.strictEqual(await count({ plays: 3 }), 1);
  assert.strictEqual(await count({ fails: true, plays: 3 }), 1);                       // non riuscito: suona la riserva, senza riprovare a ogni Play
  assert.strictEqual(await count({ busy: true }), 0);                                  // la sta gia' scaricando
  assert.strictEqual(await count({ list: [{ name: "soundtext-base.sf3" }] }), 0);
  assert.strictEqual(await count({ list: [{ name: "soundtext-completo.sf3" }] }), 0);
  assert.strictEqual(await count({ saveData: true }), 0);
  assert.strictEqual(await count({ removed: true }), 0);                               // eliminata dall'utente
  assert.strictEqual(await count({ info: null }), 0);                                  // senza rete
});

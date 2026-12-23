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
});

// La pagina e il codice vanno d'accordo: ogni $("id") di app/ esiste in index.html (o lo crea il codice), nessun id e' doppio,
// e cio' che vale per tutta l'app sta nelle Impostazioni.
"use strict";
const test = require("node:test");
const assert = require("node:assert");
const fs = require("node:fs");
const path = require("node:path");

const root = path.join(__dirname, "..");
const page = fs.readFileSync(path.join(root, "index.html"), "utf8");
const code = fs.readdirSync(path.join(root, "app")).filter((f) => f.endsWith(".js"))
  .map((f) => fs.readFileSync(path.join(root, "app", f), "utf8")).join("\n");
const ids = [...page.matchAll(/\sid="([^"]+)"/g)].map((m) => m[1]);

test("nessun id doppio nella pagina", () => {
  assert.deepStrictEqual(ids.filter((id, i) => ids.indexOf(id) !== i), []);
});

test("ogni elemento usato dal codice esiste", () => {
  const made = new Set([...code.matchAll(/\.id = "([^"]+)"/g)].map((m) => m[1]));
  const used = new Set([...code.matchAll(/\$\("([\w-]+)"\)/g)].map((m) => m[1]));
  for (const id of ["speed", "trans"]) for (const part of ["Less", "More", "Out"]) used.add(id + part);
  assert.deepStrictEqual([...used].filter((id) => !ids.includes(id) && !made.has(id)), []);
});

test("lingua, suoni, copia di sicurezza e avanzate stanno nelle Impostazioni", () => {
  const start = page.indexOf('<dialog id="settingsDialog"');
  const settings = page.slice(start, page.indexOf("</dialog>", start));
  for (const id of ["language", "sfBox", "sfFile", "speakVoice", "vibrate", "backupExport", "backupRemind", "buildInfo", "unlockAudio"]) {
    assert.ok(settings.includes(`id="${id}"`), id);
  }
});

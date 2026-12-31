// Solo gli strumenti che servono (mobile/synth-lazy.js), con un modulo FluidSynth finto: l'opzione, i file, gli strumenti fissati.
"use strict";

const test = require("node:test");
const assert = require("node:assert");
const fs = require("node:fs");
const path = require("node:path");
const { SynthLazy } = require("../synth-lazy.js");

function fake() {
  const log = [], files = new Set(), fonts = [];           // fonts: [{id, name, offset}]
  const channels = {};
  const M = {
    FS: { unlink: (n) => { if (!files.delete(n)) throw new Error("ENOENT"); } },
    cwrap: () => (...a) => log.push(["setint", ...a.slice(1)]),
    UTF8ToString: (p) => p,
    _new_fluid_synth: () => 7,
    _delete_fluid_synth: () => { fonts.length = 0; },
    _fluid_synth_sfcount: () => fonts.length,
    _fluid_synth_get_sfont: (s, i) => fonts[i],
    _fluid_synth_get_sfont_by_id: (s, id) => fonts.find((f) => f.id === id) || 0,
    _fluid_synth_sfunload: (s, id) => { fonts.splice(fonts.findIndex((f) => f.id === id), 1); return 0; },
    _fluid_sfont_get_name: (f) => f.name,
    _fluid_sfont_get_id: (f) => f.id,
    _fluid_synth_cc: (s, ch, cc, v) => { (channels[ch] = channels[ch] || {}).bank = v; },
    _fluid_synth_program_change: (s, ch, p) => { (channels[ch] = channels[ch] || {}).program = p; },
    _fluid_synth_get_channel_preset: (s, ch) => ({ font: fonts[0], ...channels[ch] }),
    _fluid_preset_get_sfont: (p) => p.font,
    _fluid_preset_get_banknum: (p) => (p.bank || 0) - p.font.offset,
    _fluid_preset_get_num: (p) => p.program,
    _fluid_synth_get_bank_offset: (s, id) => fonts.find((f) => f.id === id).offset,
    _fluid_synth_pin_preset: (s, ...pin) => { log.push(["pin", ...pin]); return 0; },
    _fluid_synth_unpin_preset: (s, ...pin) => { log.push(["unpin", ...pin]); return 0; },
  };
  // come Emscripten: alla prima chiamata la funzione si riscrive nel modulo
  M._new_fluid_settings = () => { M._new_fluid_settings = () => 3; return 3; };
  const load = (id, name, offset = 0) => { files.add(name); fonts.unshift({ id, name, offset }); M.FS.unlink(name); };
  return { M, log, files, fonts, load };
}

test("l'opzione si accende su ogni sintetizzatore, anche dopo che Emscripten riscrive la funzione", () => {
  const { M, log } = fake();
  SynthLazy.install(M);
  M._new_fluid_settings(); M._new_fluid_settings();
  assert.deepStrictEqual(log, [["setint", "synth.dynamic-sample-loading", 1], ["setint", "synth.dynamic-sample-loading", 1]]);
});

test("il file del SoundFont resta finche' serve, poi si cancella", () => {
  const { M, files, load } = fake();
  SynthLazy.install(M);
  M._new_fluid_synth(3);
  load(1, "/a.sf2"); load(2, "/b.sf2");
  files.add("/rotto.sf2");
  M.FS.unlink("/rotto.sf2");                                // non si e' caricato: via subito
  assert.deepStrictEqual([...files], ["/a.sf2", "/b.sf2"]);
  M._fluid_synth_sfunload(7, 1, 1);
  assert.deepStrictEqual([...files], ["/b.sf2"]);
  M._delete_fluid_synth(7);
  assert.strictEqual(files.size, 0);
});

test("gli strumenti del brano si fissano una volta e quelli del brano prima si lasciano", () => {
  const { M, log, load } = fake();
  const lazy = SynthLazy.install(M);
  M._new_fluid_synth(3);
  load(1, "/a.sf2");
  lazy.pinPresets(7, [{ channel: 0, bank: null, program: 5 }, { channel: 1, bank: 0, program: 5 }, { channel: 2, bank: 0, program: 9 }]);
  assert.deepStrictEqual(log, [["pin", 1, 0, 5], ["pin", 1, 0, 9]]);
  log.length = 0;
  lazy.pinPresets(7, [{ channel: 0, bank: null, program: 9 }, { channel: 1, bank: 0, program: 11 }]);
  assert.deepStrictEqual(log, [["pin", 1, 0, 11], ["unpin", 1, 0, 5]]);
  log.length = 0;
  M._fluid_synth_sfunload(7, 1, 1);                         // via il SoundFont, via i suoi strumenti
  assert.deepStrictEqual(log, [["unpin", 1, 0, 9], ["unpin", 1, 0, 11]]);
});

test("il lettore e l'esportazione la caricano fra la libreria e js-synthesizer, e sta nell'app offline", () => {
  const read = (f) => fs.readFileSync(path.join(__dirname, "..", f), "utf8");
  for (const f of ["app/base.js", "export-worker.js"]) assert.match(read(f), /libsndfile\.js", "synth-lazy\.js", "vendor\/js-synthesizer\/js-synthesizer/);
  assert.match(read("sw.js"), /"synth-lazy\.js"/);
});

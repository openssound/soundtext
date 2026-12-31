// SoundText Mobile: FluidSynth carica solo gli strumenti che servono.
// Un pacchetto .sf3 ha centinaia di strumenti compressi, e all'apertura FluidSynth li decomprimeva tutti: secondi di
// attesa (sul telefono molti) e centinaia di MB per suonarne una decina. Con «synth.dynamic-sample-loading» i campioni
// di uno strumento si leggono quando un canale lo sceglie. js-synthesizer non ha questa opzione e cancella il file del
// SoundFont appena aperto, quindi qui, fra la libreria WebAssembly e js-synthesizer:
// - l'opzione si accende su ogni sintetizzatore nuovo;
// - il file resta finche' il suo SoundFont e' caricato (i campioni si leggono da li'), poi si cancella;
// - soundtextPinPresets tiene caricati gli strumenti del brano, letti prima che cominci: niente attese a meta'.
// Gira nel thread audio (worklet) e in export-worker.js. Si prova da Node con mobile/tests/synth-lazy.test.cjs.
"use strict";

const SynthLazy = (() => {
  // Le funzioni esportate da Emscripten alla prima chiamata si riscrivono da sole dentro il modulo (cancellerebbero la
  // nostra versione): la loro scrittura aggiorna l'originale, chi legge trova sempre la nostra.
  function wrap(module, name, make) {
    let original = module[name];
    const ours = make((...args) => original(...args));
    Object.defineProperty(module, name, { configurable: true, enumerable: true, get: () => ours, set: (f) => { original = f; } });
  }

  function install(M) {
    if (!M || !M.FS || !M._new_fluid_settings || M.soundtextLazy) return null;
    const synths = new Set();
    const pins = new Map();                          // sintetizzatore -> Map("font/banco/programma" -> [font, banco, programma])
    const str = (p) => (p ? M.UTF8ToString(p) : "");
    const unlink = M.FS.unlink.bind(M.FS);
    const remove = (name) => { try { unlink(name); } catch (e) {} };

    function fontFiles(synth) {
      const names = [];
      const n = M._fluid_synth_sfcount(synth);
      for (let i = 0; i < n; i++) names.push(str(M._fluid_sfont_get_name(M._fluid_synth_get_sfont(synth, i))));
      return names;
    }

    let setInt = null;
    wrap(M, "_new_fluid_settings", (original) => () => {
      const settings = original();
      setInt = setInt || M.cwrap("fluid_settings_setint", "number", ["number", "string", "number"]);
      setInt(settings, "synth.dynamic-sample-loading", 1);
      return settings;
    });
    wrap(M, "_new_fluid_synth", (original) => (settings) => {
      const synth = original(settings);
      if (synth) synths.add(synth);
      return synth;
    });
    M.FS.unlink = (name) => {
      for (const synth of synths) if (fontFiles(synth).includes(name)) return;     // serve ancora
      unlink(name);
    };
    wrap(M, "_fluid_synth_sfunload", (original) => (synth, id, reset) => {
      const font = M._fluid_synth_get_sfont_by_id(synth, id);
      const name = font ? str(M._fluid_sfont_get_name(font)) : "";
      const kept = pins.get(synth);
      for (const [key, pin] of kept || []) {
        if (pin[0] === id) { M._fluid_synth_unpin_preset(synth, ...pin); kept.delete(key); }
      }
      const result = original(synth, id, reset);
      if (name) remove(name);
      return result;
    });
    wrap(M, "_delete_fluid_synth", (original) => (synth) => {
      const names = synths.has(synth) ? fontFiles(synth) : [];
      synths.delete(synth);
      pins.delete(synth);
      const result = original(synth);
      names.forEach(remove);
      return result;
    });

    // 'programs': [{channel, bank, program}] (MidiCut.programs). Li sceglie sui canali come fara' il brano, cosi' e'
    // FluidSynth a dire quale strumento di quale SoundFont suona (anche quando ne sostituisce uno che manca), e li fissa.
    function pinPresets(synth, programs) {
      const old = pins.get(synth) || new Map(), now = new Map();
      for (const { channel, bank, program } of programs) {
        if (bank != null) M._fluid_synth_cc(synth, channel, 0, bank);
        M._fluid_synth_program_change(synth, channel, program);
        const preset = M._fluid_synth_get_channel_preset(synth, channel);
        if (!preset) continue;
        const id = M._fluid_sfont_get_id(M._fluid_preset_get_sfont(preset));
        const pin = [id, M._fluid_preset_get_banknum(preset) + M._fluid_synth_get_bank_offset(synth, id), M._fluid_preset_get_num(preset)];
        const key = pin.join("/");
        if (now.has(key)) continue;
        if (old.has(key) || M._fluid_synth_pin_preset(synth, ...pin) === 0) now.set(key, pin);
      }
      for (const [key, pin] of old) if (!now.has(key)) M._fluid_synth_unpin_preset(synth, ...pin);
      pins.set(synth, now);
      return [...now.keys()];
    }

    M.soundtextLazy = { pinPresets };
    return M.soundtextLazy;
  }

  return { install };
})();

if (typeof module !== "undefined" && typeof require !== "undefined") {
  module.exports = { SynthLazy };
} else {
  // il modulo di FluidSynth: nel worklet lo pubblica la libreria, nel worker e' la variabile globale Module
  const lazy = SynthLazy.install(typeof AudioWorkletGlobalScope !== "undefined" ? AudioWorkletGlobalScope.wasmModule : Module);
  // chiamata dalla pagina con synth.callFunction("soundtextPinPresets", programmi)
  globalThis.soundtextPinPresets = (synth, programs) => { if (lazy) lazy.pinPresets(synth._synth, programs); };
}

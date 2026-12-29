// Il volume come lo sente l'orecchio (mobile/app/balance.js): la stessa pesatura K di core.auto_balance.
"use strict";

const test = require("node:test");
const assert = require("node:assert");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

const ctx = vm.createContext({ console });
vm.runInContext(fs.readFileSync(path.join(__dirname, "..", "app", "balance.js"), "utf8"), ctx);
const level = (hz, rate) => {
  const x = Float32Array.from({ length: rate * 2 }, (_, i) => 0.1 * Math.sin(2 * Math.PI * hz * i / rate));
  return ctx.balanceLevelDb(x, x, rate);
};

test("a pari energia un suono acuto si sente piu' forte di uno grave", () => {
  for (const rate of [11025, 44100]) {
    const [low, mid, high] = [60, 1000, 3000].map((hz) => level(hz, rate));
    assert.ok(Math.abs(mid - (-22.3)) < 0.3, `${rate}: ${mid}`);
    assert.ok(high - mid > 2.5 && high - mid < 3.8 && mid - low > 1 && mid - low < 4, `${rate}: ${low} ${mid} ${high}`);
  }
});

test("il silenzio non ha un volume", () => {
  assert.strictEqual(ctx.balanceLevelDb(new Float32Array(11025), new Float32Array(11025), 11025), null);
});

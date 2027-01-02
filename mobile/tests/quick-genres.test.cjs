// I sei generi in vista in «Un brano in 60 secondi» e le ricerche senza accenti (app/quick.js, app/base.js)
"use strict";
const test = require("node:test");
const assert = require("node:assert");
const fs = require("node:fs");
const path = require("node:path");

const read = (name) => fs.readFileSync(path.join(__dirname, "..", "app", name), "utf8");
const pick = (source, start, end) => { const i = source.indexOf(start); assert.ok(i >= 0, start); return source.slice(i, source.indexOf(end, i) + end.length); };
const quick = read("quick.js");
const shown = new Function(pick(quick, "const QUICK_COMMON", ";\n") + pick(quick, "const QUICK_SHOWN", ";\n") +
  pick(quick, "function quickShownGenres", "\n}\n") + "return quickShownGenres;")();
const fold = new Function(pick(read("base.js"), "const foldText", ";\n") + "return foldText;")();
const genres = ["pop", "rock", "ballata", "bossa", "jazz", "swing", "funk", "blues", "valzer"].map((value) => ({ value }));
const ids = (recent, chosen) => shown(genres, recent, chosen).map((g) => g.value);

test("la prima volta: i piu' comuni", () => assert.deepStrictEqual(ids([], "pop"), ["pop", "rock", "ballata", "jazz", "blues", "bossa"]));
test("poi gli ultimi usati, senza doppioni", () => assert.deepStrictEqual(ids(["valzer", "jazz"], "valzer"), ["valzer", "jazz", "pop", "rock", "ballata", "blues"]));
test("quello scelto c'e' sempre", () => assert.ok(ids([], "swing").includes("swing") && ids([], "swing").length === 6));
test("un genere che non c'e' piu' si salta", () => assert.ok(!ids(["polka99"], "pop").includes("polka99")));
test("le ricerche ignorano maiuscole e accenti", () => assert.strictEqual(fold(" Tonalità È "), "tonalita e"));

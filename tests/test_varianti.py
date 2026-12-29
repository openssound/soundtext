"""Il codice dei brani rapidi (core.varianti): il seme e i cinque numeri di forma, accompagnamento, batteria, suoni, tema."""
import json
import os
import re
import zlib

import pytest

from core import quicksong as q
from core import varianti as V
from core import varianti_dati as D
from tests.test_quicksong import _valid

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_BEATS = {"4/4": 4, "3/4": 3, "6/8": 3, "7/8": 3.5}


def _song(genre, variants=None, seed=41, duration=60, **more):
    o = {"genre": genre, "mood": q.GENRES_DATA[genre]["moods"][0], "seed": seed, "duration": duration, **more}
    return q.quick_song(o if variants is None else {**o, "variants": variants})


def _boxes(song):
    patterns = dict(re.findall(r"^Pattern (%\w+):\n((?:  .*\n?)+)", song["text"], re.M))       # i nomi possono cambiare, le note no
    out = {}
    for m in re.finditer(r'^Box (\S+) "([^"]*)" \|([\d.]+):\n((?:  .*\n?)+)', song["text"], re.M):
        out.setdefault(m.group(1), []).append((m.group(3), re.sub(r"%\w+", lambda r: patterns.get(r.group(0), r.group(0)), m.group(4))))
    return out


def test_the_code_is_read_and_written():
    assert V.read_code("12345") == (12345, (0, 0, 0, 0, 0)) and V.read_code(" 12345-2-0-3-1 ") == (12345, (2, 0, 3, 1, 0))
    assert V.read_code("12345-2-0-3-1-4") == (12345, (2, 0, 3, 1, 4))
    assert V.read_code("7-2") == (7, (2, 0, 0, 0, 0))
    assert all(V.read_code(bad) is None for bad in ("", "ciao", "1-2-3-4-5-6-7", "-3", "1--2"))
    assert V.write_code(12345, (2, 0, 3, 1, 0)) == "12345-2-0-3-1" and V.write_code(9, (0, 0, 0, 0, 0)) == "9"        # i codici gia' usciti
    assert V.write_code(12345, (0, 0, 0, 0, 4)) == "12345-0-0-0-0-4"


def test_the_five_numbers_are_chosen_only_when_asked():
    assert V.choose("pop", None, 5) == (0, 0, 0, 0, 0) and V.choose("pop", (1, 2, 3, 1), 5) == (1, 2, 3, 1, 0)
    assert V.choose("pop", (99, -1, "x", 1), 5) == (0, 0, 0, 1, 0)                  # un numero che il genere non ha vale zero
    assert V.choose("pop", "new", 5) == V.choose("pop", "new", 5)
    drawn = {V.choose("pop", "new", s) for s in range(200)}
    assert len(drawn) > 80 and all(0 <= n <= top for v in drawn for n, top in zip(v, V.counts("pop")))
    assert {V.choose("pop", (None, 2, 0, None), s)[1:3] for s in range(20)} == {(2, 0)}


@pytest.mark.parametrize("genre", q.GENRES)
def test_a_seed_alone_is_the_song_of_always_and_the_code_remakes_a_new_one(genre):
    plain = _song(genre)
    assert plain["code"] == "41" and '"variants"' not in plain["text"]
    assert _song(genre, (0, 0, 0, 0))["text"] == plain["text"]
    new = _song(genre, "new", seed=43)
    again = _song(genre, seed=new["code"])
    assert again["text"] == new["text"] and again["variants"] == new["variants"]
    assert q.quick_song({**q.quick_read(new["text"]), "duration": 60})["text"] == new["text"]          # le scelte salvate rifanno il brano
    assert f"seme {new['code']}." in new["text"].split("\n")[0]


def test_the_songs_of_always_have_not_changed():
    """L'impronta di qualche brano senza numeri: aggiungere varianti non deve toccarla. Se cambia perche' un genere e' stato
    corretto, si aggiorna qui."""
    known = json.load(open(os.path.join(ROOT, "tests", "data", "impronte_brani.json"), encoding="utf-8"))
    now = {genre: zlib.crc32(_song(genre, seed=7)["text"].encode()) for genre in known}
    assert {g for g in known if known[g] != now[g]} == set()


def test_the_codes_already_out_have_not_changed():
    """Come sopra, per qualche codice coi numeri: le varianti nuove si aggiungono in fondo, quelle che ci sono restano."""
    with open(os.path.join(ROOT, "tests", "data", "impronte_codici.json"), encoding="utf-8") as f:
        known = json.load(f)
    now = {f"{genre} {code}": zlib.crc32(_song(genre, seed=code)["text"].encode()) for genre, code in (k.split() for k in known)}
    assert {k for k in known if known[k] != now[k]} == set()


@pytest.mark.parametrize("genre", ["corale", "preludio"])
def test_the_chorale_and_the_prelude_change_their_rhythm_and_keep_their_notes(genre):
    plain = _song(genre, duration=120)
    heard = {plain["text"]}
    for n in range(1, V.counts(genre)[1] + 1):
        song = _song(genre, (0, n, 0, 0), duration=120)
        heard.add(song["text"])
        assert song["bars"] == plain["bars"]
    assert len(heard) == V.counts(genre)[1] + 1


def test_the_retouch_keeps_the_notes():
    text = "8: 80@ 4c*5 4c*5 | 80@ 4e*5 4g*5 | 80@ 8c*5"
    span = __import__("types").SimpleNamespace(root_pc=0, third=4, fifth=7, seventh=None, has_fifth=True, start_beat=0.0, duration_beats=12.0)
    notes = lambda how, tail=0: [(t, d, n) for t, d, n, _v in V._notes_of(V.retouch(text, "Piano", how, [span], 12.0, 4.0, tail), "Piano")]
    assert notes("legate") == [(0, 4, [72]), (4, 2, [76]), (6, 2, [79]), (8, 4, [72])]
    assert [n[1] for n in notes("ribattute")] == [1.0] * 12 and [n[1] for n in notes("ribattute", 1)][-1] == 4
    assert notes("passaggio") == [(0, 2, [72]), (2, 2, [72]), (4, 2, [76]), (6, 2, [79]), (8, 4, [72])]      # un accordo solo non dice qual e' la nota di mezzo


def test_a_wrong_code_says_so():
    with pytest.raises(ValueError, match="codice"):
        _song("pop", seed="12-ciao")


_ALL = [(g, a, n) for g in q.GENRES for a, top in enumerate(V.counts(g)) for n in range(1, top + 1)]


@pytest.mark.parametrize("genre", q.GENRES)
def test_every_variant_makes_a_valid_song_as_long_as_the_plain_one(genre):
    tried = [(a, n) for g, a, n in _ALL if g == genre]
    assert tried
    for k in range(max(n for _a, n in tried)):                                    # la stessa variante di ogni aspetto, tutte insieme
        numbers = [min(k + 1, top) for top in V.counts(genre)]
        plain, song = _song(genre, seed=50 + k), _song(genre, numbers, seed=50 + k)
        _valid(q, song, 60)
        same_bars = song["bars"] == plain["bars"] or genre in ("bluesacustico", "rurale")        # li' la variante porta il giro da 8 a 12 battute
        assert same_bars and song["bpm"] == plain["bpm"] and song["text"] != plain["text"], (genre, numbers)


@pytest.mark.parametrize("aspect,parts", [(1, {"comp", "comp2", "bass", "harm"}), (2, {"drums"})])
def test_accompaniment_and_drums_change_only_their_parts(aspect, parts):
    """(la seconda voce, «harm», scansa chi suona con lei: se cambia l'accompagnamento puo' cambiare anche lei)"""
    for genre in ("rock", "disco", "country", "valzer", "chacha", "balcanico78", "ballata68", "swing"):
        numbers = [0] * 4
        numbers[aspect] = 1
        plain, song = _song(genre), _song(genre, numbers)
        names = {(song["choices"].get("tracks") or {}).get(p) or song["choices"]["instruments"][p] for p in parts if p in song["choices"]["instruments"]}
        a, b = _boxes(plain), _boxes(song)
        changed = {t for t in a if a[t] != b.get(t)}
        assert changed and changed <= names, (genre, changed, names)


def test_the_form_moves_sections_and_keeps_the_bars():
    for genre in D.FORMS:
        for n in range(1, len(D.FORMS[genre]) + 1):
            for duration in (60, 120, 240):
                c = q.resolve({"genre": genre, "mood": q.GENRES_DATA[genre]["moods"][0], "seed": 3, "duration": duration})
                target = q._phrases(duration * c["bpm"] / 60 / _BEATS[c["meter"]], 4)
                plain, _ = q._song_sections({**c, "variants": (0, 0, 0, 0)}, c["form"], target, None, False, c["meter"], {})
                made, _ = q._song_sections({**c, "variants": (n, 0, 0, 0)}, c["form"], target, None, False, c["meter"], {})
                assert sorted(b for *_x, b in made) == sorted(b for *_x, b in plain), (genre, n, duration)
                assert [r for _n, r, _b in made if r in ("intro", "end")] == [r for _n, r, _b in plain if r in ("intro", "end")]
                assert all(name for name, _r, _b in made)
                if duration == 240:
                    assert made != plain, (genre, n)


def test_the_tables_are_well_made():
    from core.rhythm_generate import PROGRESSION_STYLES
    from st_language.instruments import PERCUSSION_MAP, instrument_for, is_instrument_name
    for table in (D.FORMS, D.GROOVES, D.DRUMS, D.SOUNDS):
        assert set(table) <= set(q.GENRES)
    for genre, entries in D.GROOVES.items():
        beats = _BEATS[q.GENRES_DATA[genre]["meter"]]
        for entry in entries:
            for part, figures in entry.items():
                for figure in figures if isinstance(figures, tuple) else (figures,):
                    if figure is None or figure == D.OWN:            # la suona il modulo del genere
                        continue
                    if figure in D.LED and part != "bass":
                        assert max(x + d for x, d, _w in D.LED[figure]) <= beats + 1e-6, (genre, figure)
                        continue
                    if figure in D.RETOUCH or figure in D.PRELUDE:
                        continue
                    cell = D.BASS[figure] if part == "bass" else D.CHORDS.get(figure) or D.BROKEN[figure]
                    assert max(s + d for s, d, _x in cell) <= beats + 1e-6, (genre, figure)
                    assert all(a[0] + a[1] <= b[0] + 1e-6 for a, b in zip(cell, cell[1:])), (genre, figure)
    for genre, names in D.DRUMS.items():
        for name in (bar for n in names for bar in D.DRUM_PHRASES.get(n, (n,)) if bar != D.OWN):
            lengths = {len(d) for _p, d in D.DRUM_BARS[name] if d}
            assert lengths == {{"4/4": 16, "3/4": 12, "6/8": 12, "7/8": 14}[q.GENRES_DATA[genre]["meter"]]} or name.startswith(("t_", "swing_")) and lengths == {12}, name
            assert all(p == "*" or p in PERCUSSION_MAP for p, _d in D.DRUM_BARS[name]), name
    base = json.load(open(os.path.join(ROOT, "mobile", "tools", "pacchetti", "base.json"), encoding="utf-8"))
    from tests.test_mobile_orchestra import _tool
    programs = {e["programma"] for e in _tool().completo_spec()["strumenti"]} | set(base["programmi"])
    for genre, entries in D.SOUNDS.items():
        for entry in entries:
            for names in entry.get("instruments", {}).values():
                assert all(is_instrument_name(n) and instrument_for(n).gm_program in programs for n in names), (genre, names)
            for mode, styles in entry.get("prog", {}).items():
                assert len(styles) == 3 and all(s in PROGRESSION_STYLES for s in styles), (genre, mode, styles)


def test_the_replayed_part_keeps_the_stops_and_the_ending():
    """Una battuta dove la parte da' un colpo solo e tace resta com'era, e cosi' le ultime del brano."""
    from core import song_generate as E
    from core.project_io import parse_project_text
    project = parse_project_text(E.add_track("ST: 2.6\nTempo: 120 BPM\nMetrica: 4/4\nTonalita: C\n\n", "Piano", "16C")["text"], "x")
    chords = E._chords_of(project, "Piano", None)[0]
    text = "8: 90@ [c*4 e*4 g*4] 7r 90@ 4[c*4 e*4 g*4] 4[c*4 e*4 g*4] 90@ 4[c*4 e*4 g*4] 4[c*4 e*4 g*4] 90@ 8[c*4 e*4 g*4]"
    made = V._notes_of(V.replay(text, "comp", "Piano", "levare", chords, 16.0, 4.0, tail=1), "Piano")
    assert [t for t, *_x in made if t < 4] == [0.0] and [t for t, *_x in made if 4 <= t < 12] == [4.5, 5.5, 6.5, 7.5, 8.5, 9.5, 10.5, 11.5]
    assert [(t, d) for t, d, *_x in made if t >= 12] == [(12.0, 4.0)]


def test_the_beat_keeps_fills_crashes_and_the_cymbal():
    bar = "90@ [kick ride] r 60@ ride r 90@ [snare ride] r 60@ ride r 90@ [kick ride] r 60@ ride r 90@ [snare ride] r 60@ ride r "
    text = "16: " + "100@ [kick ride crash] r 60@ ride r 90@ [snare ride] r 60@ ride r 90@ [kick ride] r 60@ ride r 90@ [snare ride] r 60@ ride r " + bar * 2 + \
        "90@ [kick ride] 7r 90@ 2tom1 2tom1 2tom2 2floor"
    made = V.beat(text, "sedicesimi", 4, 4.0)
    assert "crash" in made and made.count("crash") == 1 and made.endswith("90@ [kick ride] 7r 2tom1 2tom1 2tom2 2floor") or "2floor" in made
    assert "hihat" not in made and made != text


def test_a_drummers_phrase_changes_bar_after_bar_and_touches_the_snare():
    """Le frasi di piu' battute: la quarta non e' la prima, e i colpi sfiorati sono molto piu' piano di quelli sul due e sul quattro."""
    from core.arrange import _parse
    bar = "16: 100@ [kick hihat] r 60@ hihat r 100@ [snare hihat] r 60@ hihat r 100@ [kick hihat] r 60@ hihat r 100@ [snare hihat] r 60@ hihat r"
    made = V.beat(" ".join([bar] + [bar[4:]] * 7), "frase_funk", 8, 4.0)
    _grid, _unit, items = _parse(made)
    bars = [[(float(i.start) - 4 * k, i.body, i.velocity) for i in items if 4 * k <= i.start < 4 * (k + 1) and not i.rest] for k in range(8)]
    assert bars[0] == bars[2] == bars[4] and bars[1] == bars[5] and len({str(b) for b in bars}) == 3
    soft = [v for b in bars for _t, body, v in b if body == "snare"]
    loud = [v for b in bars for _t, body, v in b if "snare" in body and "hihat" in body]
    assert soft and loud and max(soft) <= 0.45 * min(loud)
    used = {n for names in D.DRUMS.values() for n in names}
    assert set(D.DRUM_PHRASES) <= used and all(set(p) <= set(D.DRUM_BARS) for p in D.DRUM_PHRASES.values())


@pytest.mark.parametrize("genre", ["pianosolo", "ballata"])
def test_the_hand_that_leads_moves_the_bass_near_and_ends_on_the_root(genre):
    """Contato sui pezzi antichi per pianoforte: il basso non e' sempre la fondamentale, le voci si spostano poco e la settima si sente."""
    from types import SimpleNamespace
    spans = [SimpleNamespace(root_pc=r, third=t, fifth=7, seventh=s, has_fifth=True, start_beat=4.0 * k, duration_beats=4.0)
             for k, (r, t, s) in enumerate(((0, 4, None), (7, 4, 10), (0, 4, None), (5, 4, None), (2, 3, None), (7, 4, 10), (0, 4, None)))]
    names = {f for entry in D.GROOVES[genre] for f in entry["comp"] if f in D.LED}
    assert len(names) == 4
    for name in sorted(names):
        hand, bass, before = {}, [], None
        for bar, span in enumerate(spans):
            events = V._led_bar(D.LED[name], [(4.0 * bar, 4.0, [48, 55, 64], 70)], spans, 4.0 * bar, 4.0 * bar + 4, hand, 65)
            assert events and all(4.0 * bar <= t and t + d <= 4.0 * bar + 4 + 1e-6 and 36 <= min(n) and max(n) <= 65 for t, d, n, _v in events), (name, events)
            heard = {p % 12 for _t, _d, n, _v in events for p in n}
            assert heard <= {pc % 12 for pc in (span.root_pc, span.root_pc + span.third, span.root_pc + 7, *([span.root_pc + 10] if span.seventh else []))}
            if span.seventh:
                assert (span.root_pc + 10) % 12 in heard, name
            if before:
                assert sum(abs(x - y) for x, y in zip(before, hand["grip"])) <= 10, (name, before, hand["grip"])
            bass.append(hand["bass"])
            before = hand["grip"]
        assert bass[-1] % 12 == 0 and max(abs(x - y) for x, y in zip(bass, bass[1:])) <= 7, (name, bass)
        assert any(b % 12 != s.root_pc for b, s in zip(bass, spans)), (name, bass)


def test_the_progressions_counted_on_old_music_keep_their_chords():
    """I giri «plain» non prendono sostituti di tritono ne' altri colori, a nessuna variabilita'."""
    from core.rhythm_generate import PROGRESSION_STYLES, generate_chord_progression
    plain = [name for name, spec in PROGRESSION_STYLES.items() if spec.get("plain")]
    assert len(plain) >= 29
    for name in plain:
        key = "C" if PROGRESSION_STYLES[name]["mode"] == "major" else "Am"
        first = generate_chord_progression(key, name, bars=8, variability=0.0, seed=1)
        assert all(generate_chord_progression(key, name, bars=8, variability=1.0, seed=s) == first for s in range(12)), name


@pytest.mark.parametrize("genre", ["valzer", "polka", "mazurka", "marcia", "minuetto", "country", "balcanico78", "tarantella"])
def test_the_dances_have_a_bass_that_stays_near(genre):
    """Nei balli antichi il basso resta sulla nota comune o va vicino; la frase di quattro battute si chiude sulla fondamentale."""
    from types import SimpleNamespace
    beats = _BEATS[q.GENRES_DATA[genre]["meter"]]
    spans = [SimpleNamespace(root_pc=r, third=4, fifth=7, seventh=s, has_fifth=True, start_beat=beats * k, duration_beats=beats)
             for k, (r, s) in enumerate(((0, None), (7, 10), (0, None), (7, 10), (0, None), (7, 10), (5, None), (0, None)))]
    names = {f for entry in D.GROOVES[genre] for f in entry.get("bass", ()) if isinstance(entry.get("bass"), tuple) and any(g == "vicino" for *_x, g in D.BASS[f])}
    assert names
    for name in names:
        hand, downs = {}, []
        for bar in range(8):
            made = V._bass_bar(D.BASS[name], [(beats * bar, beats, [36 + spans[bar].root_pc], 80)], spans, beats * bar, beats * (bar + 1), 28, 60, hand)
            assert made and all(28 <= n[0] <= 60 for _t, _d, n, _v in made)
            downs.append(made[0][2][0])
        assert downs[0] % 12 == 0 and downs[3] % 12 == 7 and downs[7] % 12 == 0, (name, downs)
        assert max(abs(x - y) for x, y in zip(downs, downs[1:])) <= 9, (name, downs)
        walks = any(g == "passo" for *_x, g in D.BASS[name])
        assert walks or any(d % 12 != s.root_pc for d, s in zip(downs, spans)), (name, downs)

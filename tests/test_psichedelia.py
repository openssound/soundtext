"""Il rock psichedelico: il riff sul bordone, le melodie modali, l'organo che risponde, il viaggio e la batteria che cresce."""

import re

import pytest

from core import quicksong as q
from core.arrange import _parse as _read
from core.melody_generate import _Harmony
from core.psichedelia import CELL, RIFFS, mode_of, psychedelic_notes
from core.rhythm_generate import ChordSpan

PITCH = {"c": 0, "d": 2, "e": 4, "f": 5, "g": 7, "a": 9, "b": 11}


def _parse(body):
    return _read(body.replace("|", " "))[2]


def _midi(item):
    return [PITCH[n] + (a == "#") + 12 * (int(o) + 1) for n, a, o in re.findall(r"\b([a-g])(#?)\*(\d)", item.body)]


def _song(**options):
    return q.quick_song({"genre": "psichedelico", "mood": "allegra", "bars": 56, "seed": 5, "key": "C", "compact": False, "human": 0, **options})


def _boxes(song, part):
    name = song["choices"]["instruments"][part]
    out = {}
    for label, body in re.findall(r'^Box %s "([^"]+)" \|\d+:\n(.*?)\n\n' % re.escape(name), song["text"] + "\n\n", re.S | re.M):
        out.setdefault(label, []).append(body)
    return out


def _chords(minor=False, bars=8):
    roots = ((0, 3), (10, 4), (5, 4), (0, 3)) if minor else ((0, 4), (10, 4), (5, 4), (0, 4))
    return [ChordSpan(4.0 * k, 4.0, r, True, t, None) for k, (r, t) in enumerate(roots * (bars // 4))]


def _notes(role, seed, minor=False, bars=8):
    scale = [0, 2, 3, 5, 7, 9, 10] if minor else [0, 2, 4, 5, 7, 9, 10]
    return psychedelic_notes(_Harmony, _chords(minor, bars), scale, 0, 4.0 * bars, 4.0, 48, 91, 84, role, seed)[0]


@pytest.mark.parametrize("minor", [False, True])
@pytest.mark.parametrize("role", ["verse", "chorus", "solo", "end", "bridge"])
def test_the_melody_is_modal_in_range_and_in_order(role, minor):
    mode = {0, 2, 3, 5, 7, 9, 10} if minor else {0, 2, 4, 5, 7, 9, 10}
    for seed in range(16):
        for bars in (4, 8, 16):
            notes = _notes(role, seed, minor, bars)
            assert all(48 <= n[2] <= 84 for n in notes) and {n[2] % 12 for n in notes} <= mode
            assert all(a[0] + a[1] <= b[0] + 1e-6 for a, b in zip(notes, notes[1:])) and notes[-1][0] + notes[-1][1] <= 4 * bars + 1e-6


def test_the_mode_follows_the_chords():
    assert mode_of(_chords(), 0, False) == [0, 2, 4, 5, 7, 9, 10]
    assert mode_of(_chords(True), 0, True) == [0, 2, 3, 5, 7, 9, 10]
    assert mode_of([ChordSpan(0.0, 8.0, 0, True, 3, None), ChordSpan(8.0, 8.0, 1, True, 4, None)], 0, True) == [0, 1, 3, 5, 7, 8, 10]


def test_the_melody_breathes_and_the_second_verse_takes_another_road():
    for seed in range(0, 64, 8):
        first, second = _notes("verse", seed), _notes("verse", seed + 1)
        assert [n for n in first if n[0] < CELL] == [n for n in second if n[0] < CELL] and first != second
        assert max(n[1] for n in first) >= 1.0 and sum(n[1] for n in first) <= 0.8 * 32


def test_the_solo_climbs_to_its_peak_in_the_second_half():
    for seed in range(0, 128, 8):
        notes = _notes("solo", seed, bars=16)
        top = max(n[2] for n in notes)
        assert max(n[2] for n in notes if n[0] < 16) <= top - 5
        assert min(n[0] for n in notes if n[2] == top) >= 32
        assert len([n for n in notes if n[0] < 16]) < 0.5 * len([n for n in notes if 32 <= n[0] < 48])


def test_songs_do_not_share_the_same_riff_and_the_riff_stays_on_the_tonic():
    riffs = set()
    for seed in range(1, 9):
        verse = [i for i in _parse(_boxes(_song(seed=seed, bars=24), "bass")["Strofa"][0]) if not i.rest]
        bars = [[(i.start % 8, _midi(i)) for i in verse if 8 * k <= i.start < 8 * k + 8] for k in range(4)]
        assert bars[0] == bars[1] == bars[2] == bars[3]                       # gli accordi cambiano, il riff no
        assert any(m % 12 == 0 for m in bars[0][0][1]) and bars[0][0][0] == 0
        riffs.add(str(bars[0]))
    assert len(riffs) >= 4 and len(RIFFS) >= 6


def test_the_organ_holds_the_drone_from_the_start_and_answers_the_voice():
    song = _song()
    organ = _boxes(song, "comp2")
    assert "Intro" in organ and "Strofa" in organ
    for body in organ["Strofa"]:
        held = [i for i in _parse(body) if not i.rest]
        assert all(min(_midi(i)) == 48 for i in held)                         # la tonica sotto a tutto
        assert len([i for i in held if i.end - i.start <= 1 and len(_midi(i)) == 2]) >= 3
    dark = _song(mood="ipnotica", key="Am", seed=3)
    assert dark["choices"]["styles"]["comp"] == "organ_ostinato"
    plucked = [i for i in _parse(_boxes(dark, "comp2")["Strofa"][0]) if not i.rest]
    assert all(_midi(i)[0] % 12 == 9 for i in plucked if i.start % 4 == 0)    # il bordone pizzicato


@pytest.mark.parametrize("bars", [56, 80])
def test_long_songs_have_the_trip(bars):
    for seed in (1, 2, 3):
        song = _song(seed=seed, bars=bars)
        names = [s["name"] for s in song["sections"]]
        assert "Viaggio" in names and names.index("Viaggio") < len(names) - 1 - names[::-1].index("Ritornello")
        assert abs(song["bars"] - bars) <= 5
        guitar = _parse(_boxes(song, "comp")["Viaggio"][0])
        half = guitar[-1].end / 2
        quiet = [i for i in guitar if not i.rest and i.start < half]
        assert quiet and len(quiet) < 0.4 * len([i for i in guitar if not i.rest and i.start >= half])


def test_the_drums_grow_and_the_last_chorus_is_the_fullest():
    boxes = _boxes(_song(), "drums")
    hits = lambda body: [(i.start, i.body, i.velocity) for i in _parse(body) if not i.rest]
    trip = hits(boxes["Viaggio"][0])
    total = _parse(boxes["Viaggio"][0])[-1].end
    quarters = [sum(1 for s, _b, _v in trip if total * k / 4 <= s < total * (k + 1) / 4) for k in range(4)]
    assert quarters[0] < quarters[1] < quarters[2] + 1 and quarters[0] < 0.5 * quarters[3]
    first, last = hits(boxes["Ritornello"][0]), hits(boxes["Ritornello"][-1])
    crashes = lambda h: sum("crash" in b for _s, b, _v in h)
    assert crashes(last) > crashes(first)
    assert "floor" in boxes["Strofa"][0] or "tom" in boxes["Strofa"][0]


def test_verse_and_chorus_have_their_own_modal_progression():
    from core.rhythm_generate import PROGRESSION_STYLES
    for mood in ("allegra", "oscura", "ipnotica", "epica"):
        for seed in range(6):
            c = q.resolve({"genre": "psichedelico", "mood": mood, "seed": seed, "duration": 60})
            assert c["prog"][0] != c["prog"][1]
            assert not any(kind.startswith("maj") for name in c["prog"] for _r, kind, _d in PROGRESSION_STYLES[name]["chords"])


def test_the_chosen_styles_win():
    song = _song(parts={"bass": {"style": "walking"}, "drums": {"style": "bossa"}})
    plain = _song()
    for part in ("bass", "drums"):
        assert _boxes(song, part)["Strofa"] != _boxes(plain, part)["Strofa"]
    assert "rimshot" in _boxes(song, "drums")["Strofa"][0] and "rimshot" not in _boxes(plain, "drums")["Strofa"][0]

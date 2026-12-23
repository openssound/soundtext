"""La polka da liscio: giri di tonica e dominante, il trio una quarta sopra, le riprese fiorite, la chiusa «ta-ta»."""

import re

import pytest

from core import quicksong as q
from core.arrange import _parse
from core.melody_generate import _Harmony
from core.melody_polka import polka_notes
from core.polka import snap_ending
from core.rhythm_generate import ChordSpan

MAJOR = [0, 2, 4, 5, 7, 9, 11]


def _notes(role, seed):
    chords = [ChordSpan(4.0 * k, 4.0, r, True, 4, 10 if r else None) for k, r in enumerate((0, 0, 7, 7, 7, 7, 0, 0))]
    return polka_notes(_Harmony, chords, MAJOR, 0, 32.0, 4.0, 50, 91, 86, role, seed)[0]


def _boxes(song, part):
    name = song["choices"]["instruments"][part]
    out = {}
    for label, body in re.findall(r'^Box %s "([^"]+)" \|\d+:\n(.*?)\n\n' % re.escape(name), song["text"] + "\n\n", re.S | re.M):
        out.setdefault(label, []).append(body)
    return out


@pytest.mark.parametrize("role", ["verse", "chorus"])
def test_the_reprise_is_the_same_tune_with_flourishes(role):
    fuller = 0
    for seed in range(8):
        plain, again = _notes(role, seed), _notes(role + "2", seed)
        assert {(s, p) for s, _d, p, _b in plain} <= {(s, p) for s, _d, p, _b in again}       # le note del tema ci sono tutte
        assert all(a[0] + a[1] <= b[0] + 1e-6 for a, b in zip(again, again[1:]))
        assert plain[-2:] == again[-2:]                                                          # la cadenza non si tocca
        fuller += len(again) > len(plain)
    assert fuller >= 7


@pytest.mark.parametrize("seed", range(8))
def test_the_trio_sings_in_longer_notes(seed):
    length = lambda notes: sum(d for _s, d, _p, _b in notes) / len(notes)
    assert length(_notes("trio", seed)) > length(_notes("verse", seed)) + 0.15


@pytest.mark.parametrize("mood", ["allegra", "nostalgica"])
def test_the_song_has_a_trio_in_another_key_with_a_tune_and_the_accordion(mood):
    for seed in (1, 2, 3):
        song = q.quick_song({"genre": "polka", "mood": mood, "bars": 52, "seed": seed})
        key = song["choices"]["key"]
        trio = next(s for s in song["sections"] if s["role"] == "bridge")
        assert trio["key"] == (q._shift_key(key[:-1], 3) if key.endswith("m") else q._shift_key(key, 5))
        assert song["sections"][-1]["key"] == key
        melody = _boxes(song, "melody")
        assert "Trio" in melody and "Trio" in _boxes(song, "harm")
        assert melody["Strofa"][0] != melody["Strofa"][1] and melody["Ritornello"][0] != melody["Ritornello"][-1]
        assert "Accordion" in song["choices"]["instruments"].values()


def test_the_changes_are_tonic_and_dominant():
    for seed in range(1, 9):
        for mood in ("allegra", "nostalgica"):
            assert all(p.startswith("liscio") for p in q.resolve({"genre": "polka", "mood": mood, "seed": seed})["prog"])


def test_the_band_closes_together_in_tempo():
    _grid, _unit, items = _parse(snap_ending("4: c*2 r g*2 r 4c*2", "bass"))
    assert [(float(i.start), i.body) for i in items if not i.rest and i.start >= 4] == [(4.0, "c*2"), (6.0, "g*1"), (7.0, "c*2")]
    _grid, _unit, items = _parse(snap_ending("4: c*3 C c*3 C c*3 C c*3 C", "comp"))
    assert [i.body for i in items if i.start >= 4 and not i.rest] == ["c*3", "C", "C", "C"]
    assert snap_ending("4: 8c*2", "bass") == "4: 8c*2"                                          # una nota a cavallo: non si tocca
    song = q.quick_song({"genre": "polka", "mood": "allegra", "bars": 52, "seed": 1})
    assert song["choices"]["ending"] == "cadenza" and "tempo=" not in song["text"]


def test_the_figures_turn_back_at_the_edge_of_the_register_instead_of_repeating_the_last_note():
    from types import SimpleNamespace
    from core.melody_polka import _Line, _cell
    scale = [2, 4, 6, 7, 9, 11, 1]                                         # re maggiore, il registro stretto del ritornello
    chord = SimpleNamespace(root_pc=7, third=4, fifth=7, seventh=None, start_beat=0.0, duration_beats=8.0)
    line = _Line(SimpleNamespace(chord_at=lambda t: chord), scale, 70, 81)
    line._chord_pcs = lambda _c: [7, 11, 2]
    for kind in ("arp", "arp16", "volata", "volta", "papa", "lunga", "canto"):
        for direction in (1, -1):
            for prev in range(70, 82):
                pitches = [p for _d, p in _cell(kind, line, 0.0, prev, 76, direction)]
                assert all(a != b for a, b in zip(pitches, pitches[1:])), (kind, direction, prev, pitches)
                assert all(70 <= p <= 81 for p in pitches)

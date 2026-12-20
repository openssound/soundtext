"""Il balcanico in 7/8 dei brani rapidi (core.balcanico): tutti sul 3+2+2, la scala, le risposte degli ottoni, la chiusa."""

import re

import pytest

from core import quicksong as q
from core.balcanico import ACCENTS, ANSWERS, HOOKS, TUBA, balkan_notes, band
from core.bigband import _melody_notes
from core.chitarra import mode_of
from core.melody_generate import _Harmony
from core.project_io import parse_project_text
from core.rhythm_generate import ChordSpan

HIJAZ = [0, 1, 4, 5, 7, 8, 10]                                             # do reb mi fa sol lab sib
CHANGES = ((0, 4), (0, 4), (1, 4), (0, 4), (0, 4), (10, 3), (1, 4), (0, 4))            # I I bII I I bvii bII I


def _spans(bars=8):
    return [ChordSpan(3.5 * k, 3.5, CHANGES[k % 8][0], True, CHANGES[k % 8][1], None) for k in range(bars)]


def _sing(role, seed=8):
    return balkan_notes(_Harmony, _spans(), HIJAZ, 0, 28.0, 3.5, 55, 96, 90, role, seed)[0]


def _slots(body):
    """Gli attacchi di un testo, in sedicesimi dentro la battuta da quattordici."""
    project = parse_project_text(f"ST: 2.6\nTempo: 140 BPM\nMetrica: 7/8\n\nPiano:\n  {body}\n", "x")
    return [int(round(4 * e.start)) % 14 for e in project.tracks[0].parsed_events(project.patterns, meter=project.meter()) if e.kind != "rest"]


def _band(role, melody="", **extra):
    parts = ("comp", "comp2", "bass", "horn", "melody")
    c = {"mood": "allegra", "parts": {}, "melody": "vivace", "seeds": {p: 5 for p in parts},
         "instruments": dict(zip(parts, ("Accordion", "Nylon_Guitar", "Tuba", "Brass_Section", "Violin")))}
    return band(c, {"melody": melody, "comp2": "x"}, _spans(), role, HIJAZ, 0, 28.0, "normal", **extra)


def test_the_tuba_holds_the_accents_and_the_chords_fill_between_them():
    made = _band("chorus")
    assert set(ACCENTS) <= set(_slots(made["bass"]))
    assert not set(_slots(made["comp"])) & set(ACCENTS)
    assert set(ACCENTS) <= set(_slots(made["comp2"])) and set(ACCENTS) <= set(_slots(made["horn"]))
    assert all({s for s, _d, _w in figure} >= set(ACCENTS) for figure in TUBA)


def test_the_theme_is_fast_stays_in_the_scale_and_never_overlaps():
    spans = _spans()
    for role in ("verse", "chorus", "solo", "end", "intro"):
        for seed in range(8, 168, 8):
            notes = _sing(role, seed)
            assert all(a[0] + a[1] <= b[0] + 1e-6 for a, b in zip(notes, notes[1:])), (role, seed)
            assert max(n[0] + n[1] for n in notes) <= 28.0 + 1e-6
            for t, _d, p, _b in notes:
                assert p % 12 in mode_of(spans[int(t // 3.5)], HIJAZ), (role, seed, t, p)
            assert len(notes) >= 24 and all(any(abs(n[0] - 3.5 * b) < 1e-6 for n in notes) for b in (0, 2, 4)), (role, seed)


def test_the_verse_leaves_the_end_of_the_phrase_to_the_brass():
    for seed in (8, 16, 24):
        assert not [n for n in _sing("verse", seed) if 5.0 <= n[0] % 14.0 - 7.0]
    starts = [n[0] for n in _melody_notes(_band("verse")["horn"].replace("[", "").replace("]", "")) or []]
    assert starts or "[" in _band("verse")["horn"]
    assert all(slot >= 20 for figure in ANSWERS for slot, _d, _g in figure)
    assert set(_slots(_band("verse")["horn"])) <= {6, 7, 8, 9, 10, 11, 12}


def test_the_reprise_is_the_same_theme_with_flourishes():
    changed = 0
    for seed in range(8, 88, 8):
        first, again = _sing("verse", seed), _sing("verse", seed + 1)
        assert {(n[0], n[2]) for n in first} <= {(n[0], n[2]) for n in again}, seed
        changed += len(again) > len(first)
    first, again = _sing("chorus", 8), _sing("chorus", 9)
    assert changed >= 8 and first != again
    assert {(n[0], n[2]) for n in first if n[0] < 14} <= {(n[0], n[2]) for n in again}                # il gancio resta, fiorito


def test_the_solo_grows():
    density = [0, 0]
    height = [0.0, 0.0]
    for seed in range(8, 168, 8):
        solo = _sing("solo", seed)
        halves = [[n for n in solo if n[0] < 10.5], [n for n in solo if 14.0 <= n[0] < 24.5]]
        for i, half in enumerate(halves):
            density[i] += len(half)
            height[i] += sum(n[2] for n in half) / len(half)
    assert density[1] > 1.2 * density[0] and height[1] > height[0] + 20 * 3


def test_the_song_ends_with_three_hits_together():
    for mood in ("allegra", "misteriosa"):
        song = q.quick_song({"genre": "balcanico78", "mood": mood, "seed": 3, "duration": 90})
        project = parse_project_text(song["text"], "x")
        last = 3.5 * (song["bars"] - 1)
        for track in project.tracks:
            starts = sorted({round(e.start - last, 3) for e in track.parsed_events(project.patterns, meter=project.meter())
                             if e.kind != "rest" and e.duration > 0 and e.start >= last - 1e-6})
            if starts:
                assert starts == [0.0, 1.5, 2.5], (mood, track.name, starts)
        assert any(s["role"] == "solo" for s in song["sections"]) and "tempo=" not in song["text"]


@pytest.mark.parametrize("key,chords", [("E", {"E", "F", "Am", "Dm"}), ("Am", {"Am", "Dm", "E7", "G", "C"})])
def test_the_chords_belong_to_the_scale(key, chords):
    from core.quicksong_data import _BALKAN_PROGS
    from core.rhythm_generate import generate_chord_progression
    for style in _BALKAN_PROGS["major" if key == "E" else "minor"]:
        text = generate_chord_progression(key, style, bars=8, variability=0, seed=1)
        assert set(re.findall(r"[A-G][#b]?m?7?", text.split(":", 1)[1])) <= chords, (style, text)


def test_the_choices_of_the_user_stay():
    song = q.quick_song({"genre": "balcanico78", "mood": "allegra", "seed": 1, "duration": 60, "parts": {"bass": {"style": "eighths"}}})
    assert song["choices"]["styles"]["bass"] == "eighths" and len(HOOKS) >= 3
    assert "Box" in q.quick_song({"genre": "balcanico78", "mood": "allegra", "seed": 1, "duration": 60, "meter": "4/4"})["text"]
    assert "tempo=" in q.quick_song({"genre": "balcanico78", "mood": "allegra", "seed": 1, "duration": 60, "ending": "rallentando"})["text"]

"""Il reggae (core.reggae) e l'hip hop (core.hiphop) dei brani rapidi, e la seconda strofa che riprende il tema della prima."""

import re

import pytest

from core import quicksong as q
from core import hiphop, reggae
from core.project_io import parse_project_text
from core.rhythm_generate import ChordSpan

C_MAJOR, C_MINOR = [0, 2, 4, 5, 7, 9, 11], [0, 2, 3, 5, 7, 8, 10]


def _spans(changes, bars=8):
    return [ChordSpan(4.0 * k, 4.0, changes[k % len(changes)][0], True, changes[k % len(changes)][1], None) for k in range(bars)]


def _choices(genre, mood="allegra", seed=5):
    parts = ("comp", "comp2", "bass", "horn", "melody", "drums")
    return {"genre": genre, "mood": mood, "parts": {}, "seeds": {p: seed for p in parts},
            "instruments": dict(zip(parts, ("Clean_Guitar", "Drawbar_Organ", "Bass", "Brass_Section", "Trombone", "Drums")))}


def _events(project, name):
    track = next(t for t in project.tracks if t.name == name)
    return [e for e in track.parsed_events(project.patterns, meter=project.meter()) if e.kind != "rest"]


def _section(song, project, part, role, nth=0):
    """Gli eventi di una parte in una sezione: [(inizio dalla sezione, evento)]."""
    found = [s for s in song["sections"] if s["role"] == role][nth]
    a = 4.0 * found["start_bar"]
    return [(round(e.start - a, 3), e) for e in _events(project, song["choices"]["instruments"][part]) if a - 1e-6 <= e.start < a + 4.0 * found["bars"] - 1e-6]


# ------------------------------------------------------------ il reggae

def test_every_riddim_repeats_and_breathes():
    chords = _spans([(0, 4)])
    for name, figure in reggae.BASS.items():
        line = reggae.bass_line(chords, 32.0, figure, 100)
        assert [(t, n) for t, _d, n, _v in line if t < 8] == [(t - 8, n) for t, _d, n, _v in line if 8 <= t < 16], name
        assert all(a[0] + a[1] <= b[0] + 1e-6 for a, b in zip(line, line[1:])), name
        assert sum(d for _t, d, _n, _v in line) <= 0.85 * 32, name              # le pause fanno parte del giro


def test_the_guitar_is_always_off_the_beat_and_the_drop_is_on_three():
    for figure in reggae.SKANKS.values():
        assert all(slot % 4 for slot, _d in figure)
    for kind in reggae.KICKS:
        cells = reggae.drums(8, "verse", kind, 3, 0, False, False)
        for bar in range(8):
            assert "kick" in cells[16 * bar + 8][1] and "rimshot" in cells[16 * bar + 8][1]
            assert all("snare" not in cells[16 * bar + i][1] for i in range(8) if 16 * bar + i in cells)


def test_the_dub_leaves_bass_and_drums_with_fading_echoes():
    chords = _spans([(0, 4), (5, 4)])
    made = reggae.band(_choices("reggae"), {"melody": ""}, chords, "solo", C_MAJOR, 0, 32.0, "full", fill_last=False)
    bars = [bar.strip() for bar in made["comp"].split(":", 1)[1].split("|")]
    hits = [int(v) for v in re.findall(r"(\d+)@", bars[0])][:5]
    assert hits == sorted(hits, reverse=True) and hits[0] > 3 * hits[-1]
    assert made["bass"] and made["drums"]
    full = reggae.band(_choices("reggae"), {"melody": ""}, chords, "chorus", C_MAJOR, 0, 32.0, "full", fill_last=False)
    assert made["bass"] == full["bass"]                                           # il giro non cambia


def test_reggae_song_has_a_dub_few_chords_and_no_delay_on_the_bass():
    song = q.quick_song({"genre": "reggae", "mood": "allegra", "seed": 1888916088, "bars": 32})
    assert [s["name"] for s in song["sections"] if s["role"] == "solo"] == ["Dub"]
    project = parse_project_text(song["text"], "x")
    assert "delay" not in [e.kind for e in project.master_effects]
    assert song["choices"]["instruments"]["comp"] == "Clean_Guitar" and "Organ" in song["choices"]["instruments"]["comp2"]
    starts = {t % 8 for t, _e in _section(song, project, "bass", "verse")}
    assert starts == {t % 8 for t, _e in _section(song, project, "bass", "chorus")}


def test_the_variants_pick_another_riddim_and_the_drums_nod_before_the_fill():
    whole = {**reggae.BASS, **reggae.MORE_BASS}
    for figure in whole.values():
        assert sorted(s for s, _d, _n in figure if s < 16) != sorted(s - 16 for s, _d, _n in figure if s >= 16)     # due battute diverse
    assert all(len({reggae.riddim_of(seed, n) for n in range(4)}) == 4 for seed in range(20))
    cells = reggae.drums(8, "verse", "one drop", 3, 0, True, False)
    toms = lambda bar: [c for i, c in cells.items() if i // 16 == bar and re.search("tom|floor|timbale", c[1])]
    assert [bar for bar in range(8) if toms(bar)] == [3, 7]
    assert max(c[2] for c in toms(3)) < max(c[2] for c in toms(7))


def test_the_voice_has_its_accents():
    made = reggae.with_accents("8: 70@ c*4 74@ d*4 78@ e*4")
    assert [int(v) for v in re.findall(r"(\d+)@", made)] == [64, 74, 84]


# ------------------------------------------------------------ l'hip hop

def test_the_sample_loops_unchanged_and_the_bass_follows_the_kick():
    chords = _spans([(0, 3), (8, 4)])
    for figure in hiphop.LOOPS.values():
        line = hiphop.sample(chords, 32.0, figure, C_MINOR, 0, 90, 55)
        assert [(t, n) for t, _d, n, _v in line if t < 8] == [(t - 24, n) for t, _d, n, _v in line if t >= 24]
    for kicks in hiphop.KICKS:
        line = hiphop.bass_line(chords, 32.0, kicks, 4, 100)
        assert {int(4 * t) % 32 for t, _d, _n, _v in line} == set(kicks)
        assert all(a[0] + a[1] <= b[0] + 1e-6 for a, b in zip(line, line[1:]))


def test_the_beat_has_gaps_and_no_rock_toms():
    gaps = hiphop.silences("verse", 8, 1)
    cells = hiphop.drums(8, "verse", hiphop.KICKS[0], 3, 0, True, 1, gaps)
    assert len(gaps) == 2 and not any(16 * bar + i in cells for bar, start in gaps for i in range(start, 16))
    assert not any("tom" in body or "floor" in body for _d, body, _v in cells.values())
    assert hiphop.silences("chorus", 8, 0) == []


@pytest.mark.parametrize("mood", ["energica", "calma", "oscura"])
def test_hiphop_song_leaves_the_verse_to_the_voice_and_stays_slow(mood):
    for seed in range(1, 5):
        song = q.quick_song({"genre": "hiphop", "mood": mood, "seed": seed, "bars": 40})
        project = parse_project_text(song["text"], "x")
        assert 78 <= song["bpm"] <= 104
        assert not _section(song, project, "melody", "verse") and _section(song, project, "melody", "chorus")
        assert _section(song, project, "comp", "verse") and _section(song, project, "bass", "verse")
    assert q.quick_song({"genre": "hiphop", "mood": mood, "seed": 1, "bpm": 130})["bpm"] == 130          # il tempo scelto resta


def test_the_hook_comes_back_the_same():
    from core.melody_generate import _Harmony
    for seed in range(8, 168, 8):
        notes = hiphop.hook_notes(_Harmony, _spans([(0, 3), (0, 3)]), C_MINOR, 0, 32.0, 4.0, 55, 90, 84, "chorus", seed)[0]
        cell = lambda k: [(t - 8 * k, d, p) for t, d, p, _b in notes if 8 * k <= t < 8 * k + 8]
        assert cell(0) == cell(1) == cell(2) != cell(3)


# ------------------------------------------------------------ la seconda strofa

@pytest.mark.parametrize("genre,least", [("rock", 0.6), ("soul", 0.6), ("grunge", 0.6), ("reggae", 0.6), ("newwave", 0.45), ("ska", 0.4), ("fusion", 0.3), ("chacha", 0.5), ("psichedelico", 0.45)])
def test_the_second_verse_takes_up_the_theme_of_the_first(genre, least):
    """Prima la seconda strofa pescava un altro tema: le note in comune erano circa un terzo, a volte un decimo. La ripresa non e' mai identica."""
    shared = []
    for seed in (1, 2, 3):
        song = q.quick_song({"genre": genre, "mood": ("allegra", "malinconica")[seed % 2], "seed": seed, "bars": 56})
        project = parse_project_text(song["text"], "x")
        first, second = ({(t, e.letter) for t, e in _section(song, project, "melody", "verse", n)} for n in (0, 1))
        shared.append(len(first & second) / len(first))
        assert first != second
    assert min(shared) >= least, shared


def test_the_bass_style_chosen_by_the_user_stays():
    for genre in ("reggae", "hiphop"):
        song = q.quick_song({"genre": genre, "mood": "allegra", "seed": 1, "duration": 60, "parts": {"bass": {"style": "eighths"}}})
        assert song["choices"]["styles"]["bass"] == "eighths" and "Riddim" not in song["text"] and "%Basso" not in song["text"]

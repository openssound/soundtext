"""Il soul dei brani rapidi (core.soul): la voce, i fiati che rispondono, il basso che canta, il crescendo."""

import pytest

from core import quicksong as q
from core.bigband import _melody_notes
from core.melody_generate import _Harmony
from core.project_io import parse_project_text
from core.rhythm_generate import ChordSpan
from core.soul import BASS_FAST, BASS_SLOW, HORN_RIFFS, _seven, band, drums, horns, kind_of, soul_notes

F_MINOR = _seven([5, 8, 0], 5)
CHANGES = ((5, 3, 10), (10, 3, 10), (3, 4, 11), (0, 4, 10))        # i7-iv7-VIImaj7-V7


def _spans():
    return [ChordSpan(4.0 * k, 4.0, root, True, third, seventh) for k, (root, third, seventh) in enumerate(CHANGES * 2)]


def _sing(role, seed=8):
    return soul_notes(_Harmony, _spans(), F_MINOR, 5, 32.0, 4.0, 46, 80, 75, role, seed)[0]


def _band(role, mood="malinconica", melody="", **extra):
    c = {"mood": mood, "parts": {}, "seeds": {p: 5 for p in ("comp", "comp2", "bass", "drums", "horn", "pad")},
         "instruments": {"comp": "Electric_Piano_1", "comp2": "Drawbar_Organ", "bass": "Bass", "drums": "Drums", "melody": "Tenor_Sax",
                         "horn": "Brass_Section", "pad": "Strings"}}
    return band(c, {"melody": melody}, _spans(), role, F_MINOR, 5, 32.0, "normal", **extra)


def test_the_mood_picks_the_slow_or_the_fast_one():
    assert [kind_of({"mood": m}) for m in ("malinconica", "romantica", "allegra", "festosa")] == ["lento", "lento", "mosso", "mosso"]


def test_the_voice_calls_and_then_stops():
    for seed in range(8, 80, 8):
        verse = sorted(_sing("verse", seed))
        gaps = [b[0] - (a[0] + a[1]) for a, b in zip(verse, verse[1:])]
        assert sum(1 for g in gaps if g >= 1.5) >= 2, seed


def test_the_second_verse_changes_and_the_title_comes_back_the_same():
    assert _sing("verse", 8) != _sing("verse", 9)
    assert _sing("chorus", 8) == _sing("chorus", 9)


def test_the_horns_answer_only_where_the_voice_is_silent():
    for seed in range(8, 64, 8):
        for kind in ("lento", "mosso"):
            sung = [(a, d, p, 90) for a, d, p, _b in _sing("verse", seed)]
            blown = horns("verse", kind, _spans(), sung, 32.0, F_MINOR, 5, seed, 1, False, 0)
            assert blown, (seed, kind)
            for a, d, _n, _v in blown:
                assert not any(s < a + d - 1e-6 and a < s + w - 1e-6 for s, w, _p, _v2 in sung), (seed, kind)


def test_the_horn_riff_opens_the_fast_song_and_the_slow_one_saves_it_for_the_last_chorus():
    def blown(role, kind, last):
        return [round(e[0], 2) for e in horns(role, kind, _spans(), [], 32.0, F_MINOR, 5, 5, 0, last, 0)]
    assert blown("intro", "mosso", False) == blown("chorus", "mosso", False)
    assert blown("chorus", "lento", False) != blown("chorus", "lento", True)
    assert all(a + d <= 32 for riff in HORN_RIFFS for a, d, _g in riff)


def test_the_bass_moves_at_least_four_times_a_bar():
    assert all(len(f) >= 4 for f in (*BASS_FAST.values(), *BASS_SLOW.values()))
    for role in ("verse", "chorus"):
        notes = _melody_notes(_band(role)["bass"])
        assert len(notes) >= 32 and len({n[2] for n in notes}) >= 8 and all(26 <= n[2] <= 55 for n in notes)


def test_the_slow_one_starts_with_little_and_grows():
    plays = lambda parts: {p for p, text in parts.items() if text}
    assert plays(_band("intro")) == {"comp", "bass"}
    last = _band("chorus", opened=True, last_chorus=True)
    assert plays(last) == {"comp", "comp2", "bass", "drums", "horn", "pad"}
    assert not _band("chorus", opened=True)["pad"]


def test_the_backbeat_is_always_there():
    for seed in range(12):
        for kind in ("lento", "mosso"):
            cells = drums(8, "chorus", kind, seed, "pieno", 0, False, False, False)
            assert all("snare" in cells[16 * b + i][1] for b in range(8) for i in (4, 12)), (seed, kind)


@pytest.mark.parametrize("mood", ("allegra", "malinconica", "romantica"))
def test_the_song_reads_back_and_the_horns_play_in_verses_and_choruses(mood):
    import re
    for seed in (1, 2):
        song = q.quick_song({"genre": "soul", "mood": mood, "seed": seed, "bars": 56})
        boxes = re.findall(r'Box Brass_Section "([^"]*)"', song["text"])
        assert {"Strofa", "Ritornello"} <= set(boxes)
        project = parse_project_text(song["text"], "x")
        for track in project.tracks:
            track.parsed_events(project.patterns, meter=project.meter())

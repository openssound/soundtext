"""La fusion dei brani rapidi (core.fusion): il tema sincopato, il basso a incastro, gli stacchi all'unisono, l'assolo."""

import re

import pytest

from core import quicksong as q
from core.bigband import _melody_notes
from core.fusion import BASS, LICKS, THEMES, band, fusion_notes, kind_of, mode_of, voicing
from core.melody_generate import _Harmony
from core.project_io import parse_project_text
from core.rhythm_generate import ChordSpan

C_DORIAN = [0, 2, 3, 5, 7, 9, 10]
CHANGES = ((0, 3, 10), (0, 3, 10), (3, 4, 11), (5, 4, 10))             # i9-i9-bIIImaj9-IV13


def _spans(bars=8):
    return [ChordSpan(4.0 * k, 4.0, CHANGES[k % 4][0], True, *CHANGES[k % 4][1:]) for k in range(bars)]


def _sing(role, seed=8, kind="funk"):
    return fusion_notes(_Harmony, _spans(), C_DORIAN, 0, 32.0, 4.0, 40, 96, 90, f"{role}/{kind}", seed)[0]


def _band(role, mood="allegra", melody="", **extra):
    c = {"mood": mood, "parts": {}, "melody": "vivace", "seeds": {p: 5 for p in ("comp", "comp2", "bass", "drums", "horn", "pad", "melody")},
         "instruments": {"comp": "Electric_Piano_1", "comp2": "Synth_Strings_1", "bass": "Fretless_Bass", "drums": "Drums", "melody": "Lead_2_sawtooth"}}
    return band(c, {"melody": melody}, _spans(), role, C_DORIAN, 0, 32.0, "normal", **extra)


def test_the_mood_picks_the_funk_or_the_suspended_one():
    assert [kind_of({"mood": m}) for m in ("allegra", "tesa", "sognante", "ipnotica")] == ["funk", "funk", "sospeso", "sospeso"]


def test_the_theme_is_syncopated_and_never_overlaps():
    for kind in THEMES:
        for role in ("verse", "chorus", "solo", "end"):
            for seed in range(8, 72, 8):
                notes = _sing(role, seed, kind)
                assert all(a[0] + a[1] <= b[0] + 1e-6 for a, b in zip(notes, notes[1:])), (kind, role, seed)
                assert max(n[0] + n[1] for n in notes) <= 32.0 + 1e-6 and all(n[1] > 0 for n in notes)
    off = [n for seed in range(8, 72, 8) for n in _sing("verse", seed) if abs(n[0] % 0.5 - 0.25) < 1e-6]
    assert len(off) >= 40                                                  # attacchi sui sedicesimi in levare


def test_every_note_is_in_the_scale_of_its_chord():
    spans = _spans()
    for role in ("verse", "chorus", "solo"):
        for seed in range(8, 72, 8):
            for t, d, p, _b in _sing(role, seed):
                assert any(p % 12 in mode_of(s, 0, True) for s in spans if s.start_beat < t + d and t < s.start_beat + 4), (role, seed, t, p)


def test_the_second_verse_and_the_second_solo_change_and_the_solo_grows():
    assert _sing("verse", 8) != _sing("verse", 9) and _sing("solo", 8) != _sing("solo", 9)
    assert _sing("chorus", 8) == _sing("chorus", 9)
    first = last = 0
    for seed in range(8, 168, 8):
        solo = _sing("solo", seed)
        first += sum(n[0] < 8 for n in solo)
        last += sum(16 <= n[0] < 28 for n in solo) / 1.5
        assert max(n[2] for n in solo) == max(n[2] for n in solo if n[0] >= 16), seed
    assert last > first


def test_the_band_plays_the_last_bar_of_the_verse_in_unison():
    from core.bigband import _write
    sung = _sing("verse", 8)
    made = _band("verse", melody=_write([(t, d, [p], 90) for t, d, p, _b in sung], 32.0, 16))
    lead = [(t, p % 12) for t, _d, p, _b in sung if t >= 28]
    assert len(lead) >= 8
    for part in ("bass", "comp"):
        assert [(t, p % 12) for t, _d, p, _v in _melody_notes(made[part]) if t >= 28] == lead, part


def test_the_bass_is_busy_in_the_funk_and_has_ghost_notes():
    notes = _melody_notes(_band("chorus")["bass"])
    assert len(notes) >= 48 and len({n[2] for n in notes}) >= 10 and all(26 <= n[2] <= 57 for n in notes)
    assert min(n[3] for n in notes) < 70 < max(n[3] for n in notes)
    assert all(any(step == "x" for _s, _d, step in figure) for figure in BASS["funk"].values())


def test_the_chords_leave_the_root_to_the_bass():
    for span in _spans(4):
        notes = voicing(span, 0, True)
        assert len(notes) >= 3 and span.root_pc not in {n % 12 for n in notes}
        assert (span.root_pc + span.third) % 12 in {n % 12 for n in notes}


def test_every_lick_fits_in_a_bar():
    assert all(a + d <= b for lick in LICKS for (a, d, _g), (b, _d, _h) in zip(lick, lick[1:])) and all(s + d <= 16 for k in LICKS for s, d, _g in k)


@pytest.mark.parametrize("mood", ("allegra", "sognante", "tesa"))
def test_the_song_has_a_solo_that_changes_key_and_everyone_stops_together(mood):
    for seed in (1, 2):
        song = q.quick_song({"genre": "fusion", "mood": mood, "seed": seed, "bars": 56, "ending": "cadenza"})
        solos = [s for s in song["sections"] if s["role"] == "solo"]
        assert len(solos) == 2 and solos[0]["key"] != solos[1]["key"]
        assert {"Fretless_Bass", "Slap_Bass_1"} & set(re.findall(r'Box (\S+) "Break"', song["text"]))
        project = parse_project_text(song["text"], "x")
        total = 4 * sum(s["bars"] for s in song["sections"])
        for track in project.tracks:
            events = track.parsed_events(project.patterns, meter=project.meter())
            assert max(e.start + e.duration for e in events) <= total + 1e-6, track.name


@pytest.mark.parametrize("variant", (0, 1, 2, 3))
def test_the_electric_piano_never_loops_one_bar_and_the_vibraphone_stays_on_its_bars(variant):
    from st_language.midi import resolve_event_notes, sounding_events
    song = q.quick_song({"genre": "fusion", "mood": "allegra", "seed": 1155793412, "bars": 48, "variants": [2, variant, 4, 2, 5]})
    project, parts = parse_project_text(song["text"], "x"), song["choices"]["instruments"]

    def played(part):
        track = project.find_track(parts[part])
        return [(e.start, sorted(resolve_event_notes(e, track.instrument)[0])) for e in sounding_events(track.parsed_events(project.patterns, meter=project.meter()))
                if e.kind not in ("control", "sustain", "tempo_marker", "rest")]
    bars = {}
    for start, _notes in played("comp"):
        bars.setdefault(int(start // 4), []).append(round(start % 4, 2))
    shapes = [tuple(b) for b in bars.values()]
    assert len(set(shapes)) >= 6 and max(shapes.count(s) for s in shapes) <= 0.4 * len(shapes)
    assert all(b - a > 1 for _t, notes in played("comp2") for a, b in zip(notes, notes[1:]))
    if parts["melody"] == "Vibraphone":
        assert max(max(notes) for _t, notes in played("melody")) <= 89

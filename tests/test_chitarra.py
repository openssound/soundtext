"""La chitarra sola dei brani rapidi (core.chitarra): il basso che scende, le dita, il tema a note doppie, il ponte, il finale."""

import re

import pytest

from core import quicksong as q
from core.chitarra import HOOKS, THEMES, bass_line, grip, guitar_notes, kind_of, mode_of
from core.instruments import get_instrument
from core.melody_generate import _Harmony
from core.project_io import parse_project_text
from core.rhythm_generate import ChordSpan, parse_key
from st_language.midi import resolve_event_notes, sounding_events

A_MINOR = [0, 2, 4, 5, 7, 9, 11]
# Am Em F C Dm Am Bm7b5 E7: (fondamentale, terza, quinta, settima)
LAMENT = ((9, 3, True, None), (4, 3, True, None), (5, 4, True, None), (0, 4, True, None), (2, 3, True, None), (9, 3, True, None),
          (11, 3, False, 10), (4, 4, True, 10))


def _spans(bars=8):
    return [ChordSpan(4.0 * k, 4.0, r, fifth, third, seventh) for k in range(bars) for r, third, fifth, seventh in (LAMENT[k % 8],)]


def _song(seed=1, mood="nostalgica", **extra):
    return q.quick_song({"genre": "chitarrasola", "mood": mood, "seed": seed, "duration": 180, **extra})


def _tops(body):
    """La nota piu' alta di ogni attacco di un testo [8:]."""
    return [re.findall(r"[a-g]#?\*\d", group)[-1] for group in re.findall(r"\[[^\]]*\]|[a-g]#?\*\d", body)]


def _notes(song):
    """{traccia: [(inizio, durata, MIDI)]}"""
    project, nylon = parse_project_text(song["text"], "x"), get_instrument("Nylon_Guitar")
    out = {}
    for track in project.tracks:
        out[track.name] = [(e.start, e.duration, n) for e in sounding_events(track.parsed_events(project.patterns, meter=project.meter()))
                           if e.kind in ("note", "block", "chord") and e.duration > 0 for n in resolve_event_notes(e, nylon)[0]]
    return out


def test_the_bass_walks_down_on_the_low_strings():
    line = [p for _t, _d, p, _o in bass_line(_spans(), 32.0)]
    assert [p % 12 for p in line[:3]] == [9, 7, 5] and [p % 12 for p in line[4:]] == [2, 0, 11, 4]      # la-sol-fa, re-do-si e il mi
    assert all(40 <= p <= 52 for p in line)


def test_the_grip_stays_between_the_bass_and_the_theme():
    for span in _spans():
        for bass in (40, 45, 50):
            for ceiling in (58, 65):
                notes = grip(span, bass, ceiling)
                assert notes == sorted(set(notes)) and all(bass + 3 <= n <= ceiling for n in notes)
        assert len(grip(span, 45, 65)) == 3


def test_the_leading_note_replaces_the_natural_seventh_on_the_dominant():
    dominant = _spans()[7]
    assert 8 in mode_of(dominant, A_MINOR) and 7 not in mode_of(dominant, A_MINOR)
    assert mode_of(_spans()[0], A_MINOR) == A_MINOR


def test_the_theme_stays_in_the_scale_of_its_chords_and_never_overlaps():
    spans = _spans()
    for kind in THEMES:
        assert kind in HOOKS
        for role in ("verse", "chorus", "bridge", "solo", "end"):
            for seed in range(8, 72, 8):
                notes = guitar_notes(_Harmony, spans, A_MINOR, 9, 32.0, 4.0, 40, 88, None, f"{role}/{kind}", seed)[0]
                assert all(a[0] + a[1] <= b[0] + 1e-6 for a, b in zip(notes, notes[1:])), (kind, role, seed)
                assert max(n[0] + n[1] for n in notes) <= 32.0 + 1e-6
                for t, _d, p, _b in notes:
                    assert p % 12 in mode_of(spans[int(t // 4)], A_MINOR), (kind, role, seed, t, p)


@pytest.mark.parametrize("mood", ["nostalgica", "allegra", "romantica", "calma"])
def test_the_song_uses_the_whole_guitar_and_the_fingers_stay_under_the_theme(mood):
    assert kind_of({"mood": mood}) == ("danza" if mood == "allegra" else "canto")
    for seed in range(1, 5):
        tracks = _notes(_song(seed, mood))
        hand, theme = tracks["Accompagnamento"], tracks["Melodia"]
        assert min(p for *_x, p in hand) <= 43 and max(p for *_x, p in theme) >= 72
        assert all(40 <= p <= 88 for notes in tracks.values() for *_x, p in notes)
        crossed = sum(any(a < t + d - 1e-6 and t < a + b - 1e-6 and q_ >= p for a, b, q_ in hand) for t, d, p in theme)
        assert crossed <= 0.03 * len(theme), (mood, seed, crossed, len(theme))


def test_the_repeats_change_and_the_bridge_turns_to_major():
    song = _song(1, key="Am", form="ponte")
    text = song["text"]
    verses = re.findall(r'Box Melodia "Strofa" \|\d+:\n(.*?)\n\n', text, re.S)
    assert len(verses) == 2 and verses[0] != verses[1] and "[" in verses[1] and "[" not in verses[0]
    tops = [[n for n in _tops(v) if n] for v in verses]
    same = sum(x == y for x, y in zip(*tops))
    assert same >= 0.9 * len(tops[0]) and len(tops[0]) == len(tops[1])            # lo stesso tema, con una voce sotto
    choruses = re.findall(r'Box Melodia "Ritornello" \|\d+:\n(.*?)\n\n', text, re.S)
    assert choruses[0] == choruses[1] and "[" in choruses[-1]
    bridge = next(s for s in song["sections"] if s["role"] == "bridge")
    assert bridge["key"] == "A" and 'Box Melodia "Ponte"' in text
    assert next(s for s in _song(1, key="G", form="ponte")["sections"] if s["role"] == "bridge")["key"] == "G"
    assert all(s["key"] == "Am" for s in _song(1, key="Am", chords="Am Dm E Am")["sections"])


def test_the_tremolo_leaves_the_beat_to_the_thumb():
    found = 0
    for seed in range(1, 9):
        song = _song(seed, form="ponte")
        bridge = next(s for s in song["sections"] if s["role"] == "bridge")
        start, stop = 4.0 * bridge["start_bar"], 4.0 * (bridge["start_bar"] + bridge["bars"])
        notes = [n for n in _notes(song)["Melodia"] if start <= n[0] < stop]
        if len(notes) > 60:
            found += 1
            assert all(abs(t - round(t)) > 0.2 for t, _d, _p in notes)
    assert 1 <= found <= 7


def test_the_ending_slows_down_to_a_rolled_chord_and_a_harmonic():
    for seed in (1, 2, 3):
        song = _song(seed)
        text = song["text"]
        assert text.count("$arp") == 1 and text.count("$harmonic") == 1 and text.count("tempo=") == 3
        final = [n for n in _notes(song)["Accompagnamento"] if n[0] >= 4.0 * (song["bars"] - 1) - 1e-6]
        assert min(final, key=lambda n: n[2])[2] % 12 == parse_key(song["key"])[0]
    assert "$harmonic" not in _song(1, ending="sfumato")["text"]


def test_the_style_chosen_by_the_user_stays():
    text = _song(1, parts={"comp": {"style": "travis"}})["text"]
    assert "{" not in re.search(r'Box Accompagnamento "Strofa" \|\d+:\n(.*?)\n\n', text, re.S).group(1)


def test_other_meters_and_the_accompaniment_alone_still_work():
    assert "Box" in _song(1, meter="3/4")["text"]
    assert "Melodia" not in _notes(_song(1, melody="nessuna"))


def test_the_short_songs_end_well_too():
    """Un finale di due battute: il rallentando sta fra una battuta e l'altra, non dentro le voci."""
    for mood in ("calma", "intima", "giocosa"):
        for seed in range(1, 7):
            song = _song(seed, mood, duration=60)
            assert "] $arp" not in song["text"] and _notes(song)["Accompagnamento"], (mood, seed)

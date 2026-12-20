"""La melodia della bossa nova (core.melody_bossa): cellule sincopate, note di colore, la sequenza, il ritornello piu' alto."""

import re

import pytest

from core.melody_bossa import bossa_notes
from core.melody_generate import _Harmony
from core.rhythm_generate import ChordSpan

A = 9
HARMONIC_MINOR = [(A + s) % 12 for s in (0, 2, 3, 5, 7, 8, 11)]


def _section():
    """ii V i i in La minore, due volte (otto battute)."""
    out = []
    for k in range(2):
        t = k * 16.0
        out += [ChordSpan(t, 4, 11, False, 3, 10), ChordSpan(t + 4, 4, 4, True, 4, 10), ChordSpan(t + 8, 8, 9, True, 3, 10)]
    return out


def _notes(role, seed):
    return bossa_notes(_Harmony, _section(), HARMONIC_MINOR, A, 32.0, 4.0, 44, 76, 75, role, seed)[0]


def _chord_pcs(t):
    return {0: {11, 2, 5, 9}, 1: {4, 8, 11, 2}}.get(int(t % 16 // 4), {9, 0, 4, 7})


@pytest.mark.parametrize("role", ["verse", "chorus"])
@pytest.mark.parametrize("seed", range(8))
def test_the_cell_is_syncopated_and_comes_back_with_the_same_rhythm(role, seed):
    notes = _notes(role, seed)
    cells = [[(s - 8 * k, d) for s, d, _p, _b in notes if 8 * k <= s < 8 * k + 8] for k in range(2)]
    assert cells[0] == cells[1]
    assert any(s % 1 == 0.5 and d >= 1 for s, d in cells[0])                 # note tenute in levare
    assert any(s < 4 < s + d for s, d in cells[0])                           # oltre la stanghetta
    assert all(a[0] + a[1] <= b[0] + 1e-6 for a, b in zip(notes, notes[1:]))  # una voce sola
    assert all(44 <= p <= 75 for _s, _d, p, _b in notes)


@pytest.mark.parametrize("role", ["verse", "chorus"])
@pytest.mark.parametrize("seed", range(8))
def test_held_notes_do_not_rub_against_the_chord_they_land_on(role, seed):
    for s, d, p, _b in _notes(role, seed):
        if d >= 1:
            chord = _chord_pcs(s + 0.5 if s % 1 else s)
            assert p % 12 in chord or (p - 1) % 12 not in chord, (s, p)


@pytest.mark.parametrize("seed", range(8))
def test_the_chorus_sings_higher_and_closes_on_the_tonic_while_the_verse_stays_open(seed):
    verse, chorus = _notes("verse", seed), _notes("chorus", seed)
    mean = lambda notes: sum(n[2] for n in notes) / len(notes)
    assert mean(chorus) >= mean(verse) + 2
    assert max(n[2] for n in chorus) > max(n[2] for n in verse)
    assert chorus[-1][2] % 12 == A and verse[-1][2] % 12 != A
    assert verse[-1][0] + verse[-1][1] < 32                                   # il respiro prima della sezione dopo


def test_the_song_uses_it_and_the_returning_sections_keep_their_first_phrase():
    from core import quicksong as q
    song = q.quick_song({"genre": "bossa", "mood": "malinconica", "duration": 90, "seed": 3})
    name = song["choices"]["instruments"]["melody"]
    verses = re.findall(r'^Box %s "Strofa" \|\d+:\n(.*?)\n\n' % name, song["text"] + "\n\n", re.S | re.M)
    heads = {" ".join(re.sub(r"\d+@ ", "", v).split("|")[0].split()) for v in verses}
    assert len(verses) >= 2 and len(heads) == 1 and len(set(verses)) == len(verses)


def test_the_weighty_notes_rarely_rub_against_the_band():
    """Le note anticipate suonano mezzo tempo sull'accordo che finisce: si scelgono guardando tutti e due gli accordi."""
    from core import harmony_check as hc
    from core import quicksong as q
    from core.project_io import parse_project_text
    clashes = weighty = 0
    for mood in ("malinconica", "romantica", "allegra"):
        for seed in (1, 5):
            song = q.quick_song({"genre": "bossa", "mood": mood, "duration": 30, "seed": seed, "variety": 0})
            project = parse_project_text(song["text"], "Brano")
            melody = [song["choices"]["instruments"]["melody"]]
            clashes += len(hc.check_project(project, melody_tracks=melody))
            weighty += hc.weighty_notes(project, melody)
    assert clashes / weighty <= 0.1


def test_the_last_bar_is_complete():
    """Il respiro alla fine della frase e' una pausa scritta: la battuta non resta corta."""
    from core import quicksong as q
    from core.notation import parse_track_text
    song = q.quick_song({"genre": "bossa", "mood": "nostalgica", "duration": 60, "seed": 2})
    name = song["choices"]["instruments"]["melody"]
    bodies = re.findall(r"^Pattern %Melodia\w*:\n(.*?)\n\n", song["text"], re.S | re.M)
    bodies += re.findall(r'^Box %s "[^"]+" \|\d+:\n( +\d+T?:.*?)\n\n' % name, song["text"] + "\n\n", re.S | re.M)
    assert bodies
    for body in bodies:
        events = parse_track_text(body, {}, default_octave=4)
        assert sum(e.duration for e in events) % 4 == 0

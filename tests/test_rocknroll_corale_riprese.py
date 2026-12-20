"""Il gruppo del rock'n'roll e il corale (core.rocknroll_gruppo, core.corale), le riprese variate di metal e ska, il blues senza urti."""

import pytest

from core import corale, harmony_check
from core import quicksong as q
from core.project_io import parse_project_text
from core.rhythm_generate import parse_key
from st_language.midi import resolve_event_notes

GENRES = ("rocknroll", "blues", "metal", "corale", "ska")


def _song(genre, mood, seed, **options):
    song = q.quick_song({"genre": genre, "mood": mood, "seed": seed, "duration": 120, **options})
    return song, parse_project_text(song["text"], genre)


def _section(song, project, part, index, name=None):
    """Le note di una parte nella sezione numero 'index': [(inizio dalla sezione, durata, note)]."""
    found = song["sections"][index]
    name = name or song["choices"]["instruments"][part]
    start, track = 4.0 * found["start_bar"], next(t for t in project.tracks if t.name == name)
    out = []
    for e in track.parsed_events(project.patterns, meter=project.meter()):
        if e.kind != "rest" and start - 1e-6 <= e.start < start + 4.0 * found["bars"] - 1e-6:
            notes = resolve_event_notes(e, track.instrument)[0]
            if notes:
                out.append((round(e.start - start, 3), e.duration, sorted(notes)))
    return out


def _named(song, name):
    return [i for i, s in enumerate(song["sections"]) if s["name"] == name]


@pytest.mark.parametrize("genre", ["rocknroll", "blues", "ska"])
@pytest.mark.parametrize("seed", [1, 2])
def test_the_accompaniment_no_longer_rubs_against_the_melody(genre, seed):
    song, project = _song(genre, q.GENRES_DATA[genre]["moods"][seed - 1], seed)
    melody = [song["choices"]["instruments"]["melody"]]
    clashes = harmony_check.check_project(project, melody_tracks=melody)
    assert len(clashes) <= 0.08 * harmony_check.weighty_notes(project, melody)


@pytest.mark.parametrize("genre,name", [("metal", "Strofa"), ("metal", "Ritornello"), ("ska", "Ritornello"), ("rocknroll", "Ritornello")])
def test_a_section_never_comes_back_note_for_note(genre, name):
    song, project = _song(genre, q.GENRES_DATA[genre]["moods"][0], 1)
    first, second = _named(song, name)[:2]
    a, b = (_section(song, project, None, i, "Overdriven_Guitar" if genre == "metal" else song["choices"]["instruments"]["melody"]) for i in (first, second))
    assert a != b and [n[:2] for n in a if n[0] < 15] == [n[:2] for n in b if n[0] < 15]      # la prima frase resta quella


def test_the_piano_marks_the_verse_and_hammers_the_chorus():
    song, project = _song("rocknroll", "allegra", 1)
    verse, chorus = (_section(song, project, "comp", _named(song, name)[0]) for name in ("Strofa", "Ritornello"))
    assert len(verse) <= 60 and len(chorus) >= 80
    bass = _section(song, project, "bass", _named(song, "Strofa")[0])
    assert len(bass) == 48 and [n[0] % 12 for _t, _d, n in bass[:3]] == [0, 4, 7]


@pytest.mark.parametrize("mood,seed", [("solenne", 1), ("serena", 2), ("solenne", 3), ("malinconica", 4)])
def test_the_chorale_has_four_voices_without_parallels(mood, seed):
    song, project = _song("corale", mood, seed)
    names = {p: next(t.name for t in project.tracks if t.name.startswith(n)) for p, n in (("inner", "Voci"), ("bass", "Ped"), ("melody", "Sopr"))}
    wrong = moves = 0
    for index in range(len(song["sections"]) - 1):                             # l'ultima ha le ottave del pedale
        parts = {p: _section(song, project, None, index, name) for p, name in names.items()}
        at = lambda part, t: next((n for s, d, n in parts[part] if s <= t < s + d), None)
        rows = []
        for t in range(4 * song["sections"][index]["bars"]):
            bass, inner, top = at("bass", t), at("inner", t), at("melody", t)
            assert bass and len(inner) == 2 and top and bass[0] < inner[0] < inner[1] < top[-1]
            rows.append((bass[0], *inner, top[-1]))
        for a, b in zip(rows, rows[1:]):
            for i in range(4):
                for j in range(i + 1, 4):
                    if a[i] != b[i] and a[j] != b[j]:
                        moves += 1
                        wrong += (a[j] - a[i]) % 12 == (b[j] - b[i]) % 12 and (b[j] - b[i]) % 12 in (0, 7)
    assert wrong <= 0.03 * moves


def test_the_chorale_comes_back_with_another_harmony_and_closes_on_the_tonic():
    song, project = _song("corale", "solenne", 1)
    inner, pedal = (next(t.name for t in project.tracks if t.name.startswith(n)) for n in ("Voci", "Ped"))
    first, last = _named(song, "A")[0], _named(song, "A")[-1]
    assert first != last and _section(song, project, None, first, inner) != _section(song, project, None, last, inner)
    tonic = parse_key(song["key"])[0]
    assert _section(song, project, None, last, pedal)[-1][2][0] % 12 == tonic % 12


def test_the_chorale_layouts_stay_near_the_length_asked():
    names = {"a": "A", "b": "B"}
    for target in (12, 16, 24, 32, 40, 48, 56):
        sections = corale.layout(target, names)
        assert abs(sum(b for _n, _r, b in sections) - target) <= 8 and sections[-1][1] == "end"


@pytest.mark.parametrize("genre,name,unit", [("punk", "Strofa", 4.0), ("punk", "Ritornello", 4.0), ("rock", "Ritornello", 4.0), ("psichedelico", "Ritornello", 4.0)])
@pytest.mark.parametrize("seed", [1, 2])
def test_the_hook_returns_and_the_third_phrase_is_new(genre, name, unit, seed):
    song, project = _song(genre, q.GENRES_DATA[genre]["moods"][seed - 1], seed)
    first, second = (_section(song, project, "melody", i) for i in _named(song, name)[:2])
    rhythm = lambda notes: [(t, d) for t, d, _n in notes if t < 2 * unit - 1]
    assert first != second and rhythm(first) == rhythm(second)


@pytest.mark.parametrize("genre", ["balcanico78", "tarantella"])
def test_the_dances_never_repeat_the_tune_note_for_note(genre):
    song, project = _song(genre, q.GENRES_DATA[genre]["moods"][0], 1)
    bar, seen = 3.5 if genre == "balcanico78" else 3.0, {}
    track = next(t for t in project.tracks if t.name == song["choices"]["instruments"]["melody"])
    events = [e for e in track.parsed_events(project.patterns, meter=project.meter()) if e.kind != "rest"]
    for part in song["sections"]:
        a, b = bar * part["start_bar"], bar * (part["start_bar"] + part["bars"])
        tune = tuple((round(e.start - a, 2), tuple(resolve_event_notes(e, track.instrument)[0])) for e in events if a - 1e-6 <= e.start < b - 1e-6)
        if len(tune) > 8:
            assert tune not in seen.get(part["name"], []), part
            seen.setdefault(part["name"], []).append(tune)


@pytest.mark.parametrize("seed", range(1, 5))
def test_the_psychedelic_band_stays_clear_of_the_melody(seed):
    song, project = _song("psichedelico", q.GENRES_DATA["psichedelico"]["moods"][seed], seed)
    melody = [song["choices"]["instruments"]["melody"]]
    clashes = harmony_check.check_project(project, melody_tracks=melody)
    assert len(clashes) <= 0.05 * harmony_check.weighty_notes(project, melody)

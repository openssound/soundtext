"""La marcia (core.marcia), l'orchestrale (core.orchestrale) e l'elettronica (core.elettronica) dei brani rapidi."""

import pytest

from core import elettronica, harmony_check, marcia, orchestrale
from core import quicksong as q
from core.project_io import parse_project_text
from core.rhythm_generate import ChordSpan
from st_language.midi import resolve_event_notes

C_MAJOR = [0, 2, 4, 5, 7, 9, 11]
NAMES = {k: k for k in ("intro", "verse", "chorus", "trio", "break", "growth", "rise", "drop", "end")}


def _spans(roots, bars=8):
    return [ChordSpan(4.0 * k, 4.0, roots[k % len(roots)], True, 4, None) for k in range(bars)]


def _song(genre, mood, seed, **options):
    song = q.quick_song({"genre": genre, "mood": mood, "seed": seed, "duration": 120, **options})
    return song, parse_project_text(song["text"], genre)


def _section(song, project, part, role, nth=0):
    """Le note di una parte in una sezione: [(inizio dalla sezione, durata, note)]."""
    found = [s for s in song["sections"] if s["role"] == role][nth]
    start, track = 4.0 * found["start_bar"], next(t for t in project.tracks if t.name == song["choices"]["instruments"][part])
    events = [e for e in track.parsed_events(project.patterns, meter=project.meter()) if e.kind != "rest"]
    return [(round(e.start - start, 3), e.duration, resolve_event_notes(e, track.instrument)[0])
            for e in events if start - 1e-6 <= e.start < start + 4.0 * found["bars"] - 1e-6]


# ------------------------------------------------------------ le forme

def test_the_forms_come_close_to_the_asked_length():
    for target in (24, 40, 56, 80, 112):
        for made in (marcia.layout(target, NAMES), orchestrale.layout(target, NAMES), elettronica.layout(target, NAMES)):
            assert abs(sum(bars for _n, _r, bars in made) - target) <= 12
            assert made[0][1] == "intro" and made[-1][1] == "end"
    roles = [role for _n, role, _b in elettronica.layout(56, NAMES)]
    assert all(roles[k + 1] == "chorus" for k, role in enumerate(roles) if role == "bridge")      # la salita porta sempre al drop


@pytest.mark.parametrize("genre, mood, seed", [("marcia", "allegra", 1), ("marcia", "tesa", 12), ("orchestrale", "epica", 4), ("orchestrale", "calma", 5),
                                               ("elettronica", "allegra", 1), ("elettronica", "oscura", 4), ("elettronica", "epica", 3)])
def test_the_songs_do_not_clash(genre, mood, seed):
    song, project = _song(genre, mood, seed)
    assert not harmony_check.check_project(project, melody_tracks=[song["choices"]["instruments"]["melody"]])


@pytest.mark.parametrize("genre, mood, seed", [("marcia", "tesa", 35), ("marcia", "energica", 46), ("orchestrale", "nostalgica", 32), ("orchestrale", "tesa", 50),
                                               ("elettronica", "avventurosa", 20), ("elettronica", "drammatica", 40)])
def test_every_part_stays_in_the_range_of_its_instrument(genre, mood, seed):
    _song_, project = _song(genre, mood, seed)
    for track in project.tracks:
        if track.instrument.is_percussion or track.instrument_name == "Tuba":
            continue
        pitches = [n for e in track.parsed_events(project.patterns, meter=project.meter()) if e.kind != "rest" for n in resolve_event_notes(e, track.instrument)[0]]
        assert track.instrument.range_low <= min(pitches) and max(pitches) <= track.instrument.range_high, track.name


@pytest.mark.parametrize("genre", ["marcia", "orchestrale", "elettronica"])
def test_other_meters_and_loops_keep_the_common_form(genre):
    for options in ({"meter": "3/4"}, {"loop": True}):
        song, _project = _song(genre, "allegra", 3, **options)
        assert not {"Trio", "Sviluppo", "Salita", "Drop"} & {s["name"] for s in song["sections"]}


# ------------------------------------------------------------ la marcia

def test_the_tuba_steps_and_the_brass_answer_off_the_beat():
    chords = _spans([0, 7])
    assert all(t == int(t) for t, *_ in marcia.tuba(chords, 32.0, C_MAJOR, 100))
    assert all(t % 1 == 0.5 for t, *_ in marcia.afterbeats(chords, 32.0, C_MAJOR, 90, 53))


def test_the_trio_is_a_fourth_higher_soft_and_then_grand():
    song, project = _song("marcia", "allegra", 1)
    trios = [s for s in song["sections"] if s["role"] == "bridge"]
    assert len(trios) == 2 and (song["key"], trios[0]["key"], song["sections"][-1]["key"]) == ("Bb", "Eb", "Eb")
    assert not _section(song, project, "comp2", "bridge") and len(_section(song, project, "comp2", "bridge", 1)) > 60        # l'ottavino
    assert [n for _t, _d, n in _section(song, project, "melody", "bridge")] == [n for _t, _d, n in _section(song, project, "melody", "bridge", 1)]


# ------------------------------------------------------------ l'orchestrale

def test_the_strings_answer_the_soloist_in_the_development():
    song, project = _song("orchestrale", "allegra", 1)
    solo, strings = _section(song, project, "melody", "bridge"), _section(song, project, "comp", "bridge")
    assert {int(t // 4) for t, _d, _n in solo[:-1]} <= {0, 2, 4, 6, 7} and solo
    assert all(len([t for t, _d, _n in strings if 4 * bar <= t < 4 * bar + 4]) >= 3 for bar in (1, 3, 5))


def test_timpani_play_only_tonic_and_dominant():
    chords = _spans([0, 5, 7, 2])
    for role in ("chorus", "bridge", "intro"):
        line = orchestrale.timpani(chords, 32.0, role, "epico", 0, 100)
        assert line and {n[0] % 12 for _t, _d, n, _v in line} <= {0, 7}
    roll = [v for t, _d, _n, v in orchestrale.timpani(chords, 32.0, "bridge", "lirico", 0, 100) if t >= 24]
    assert roll == sorted(roll) and len(roll) == 32


# ------------------------------------------------------------ l'elettronica

def test_the_build_up_gets_faster_and_stops_before_the_drop():
    cells = elettronica.drums(4, "bridge", "house", 1, 0, False)
    hits = [sum(1 for at, (_d, names, _v) in cells.items() if at // 16 == bar and "snare" in names) for bar in range(4)]
    assert hits == [4, 4, 8, 12] and max(cells) < 60
    song, project = _song("elettronica", "allegra", 1)
    for part in ("melody", "comp", "comp2", "bass", "drums"):
        assert all(t + d <= 15.0 + 1e-6 for t, d, _n in _section(song, project, part, "bridge")), part


def test_the_drop_has_the_kick_on_every_beat_and_the_bass_between():
    for kind in ("house", "trance", "techno"):
        cells = elettronica.drums(8, "chorus", kind, 1, 0, True)
        assert all("kick" in cells[16 * bar + 4 * beat][1] for bar in range(7) for beat in range(4))
        assert all(slot % 4 for figure in elettronica.BASS[kind] for slot, _d, _jump in figure)
    calm = elettronica.drums(8, "verse", "house", 1, 0, False, 1)
    assert not any("kick" in names for _d, names, _v in calm.values())                            # la seconda strofa e' la pausa

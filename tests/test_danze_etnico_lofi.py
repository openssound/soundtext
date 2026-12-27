"""La mazurka e la tarantella (core.danze), l'etnico 6/8 (core.afro) e il lo-fi (core.lofi) dei brani rapidi."""

import re

import pytest

from core import afro, danze, harmony_check, lofi
from core import quicksong as q
from core.project_io import parse_project_text
from core.rhythm_generate import ChordSpan
from st_language.midi import resolve_event_notes

GENRES = ("mazurka", "tarantella", "afro68", "lofi")
C_MAJOR = [0, 2, 4, 5, 7, 9, 11]
NAMES = {k: k for k in ("intro", "verse", "chorus", "trio", "drum", "pause", "end")}


def _song(genre, mood, seed, **options):
    song = q.quick_song({"genre": genre, "mood": mood, "seed": seed, "duration": 120, **options})
    return song, parse_project_text(song["text"], genre)


def _section(song, project, part, role, nth=0, bar=3.0):
    """Le note di una parte in una sezione: [(inizio dalla sezione, durata, note)]."""
    found = [s for s in song["sections"] if s["role"] == role][nth]
    start, track = bar * found["start_bar"], next(t for t in project.tracks if t.name == song["choices"]["instruments"][part])
    events = [e for e in track.parsed_events(project.patterns, meter=project.meter()) if e.kind != "rest"]
    return [(round(e.start - start, 3), e.duration, resolve_event_notes(e, track.instrument)[0])
            for e in events if start - 1e-6 <= e.start < start + bar * found["bars"] - 1e-6]


# ------------------------------------------------------------ tutti e quattro

@pytest.mark.parametrize("genre", GENRES)
def test_the_forms_come_close_to_the_asked_length(genre):
    for target in (24, 40, 56, 80, 110):
        if genre == "lofi" and target > 90:
            continue
        made = danze.layout(genre, target, NAMES) if genre in ("mazurka", "tarantella") else (afro if genre == "afro68" else lofi).layout(target, NAMES)
        assert abs(sum(bars for _n, _r, bars in made) - target) <= 14, target
        assert made[0][1] == "intro" and made[-1][1] == "end"


@pytest.mark.parametrize("genre", GENRES)
@pytest.mark.parametrize("seed", [3, 4])
def test_the_songs_do_not_clash_and_stay_in_range(genre, seed):
    song, project = _song(genre, q.GENRES_DATA[genre]["moods"][seed % 3], seed)
    assert len(harmony_check.check_project(project, melody_tracks=[song["choices"]["instruments"]["melody"]])) <= 2
    for track in project.tracks:
        if track.instrument.is_percussion:
            continue
        pitches = [n for e in track.parsed_events(project.patterns, meter=project.meter()) if e.kind != "rest" for n in resolve_event_notes(e, track.instrument)[0]]
        assert track.instrument.range_low <= min(pitches) and max(pitches) <= track.instrument.range_high, track.name


@pytest.mark.parametrize("genre, other", [("mazurka", "4/4"), ("tarantella", "4/4"), ("afro68", "4/4"), ("lofi", "3/4")])
def test_other_meters_and_loops_keep_the_common_form(genre, other):
    for options in ({"meter": other}, {"loop": True}):
        song, _project = _song(genre, q.GENRES_DATA[genre]["moods"][0], 3, **options)
        assert not {"Trio", "Tamburello", "Percussioni", "Pausa"} & {s["name"] for s in song["sections"]}


# ------------------------------------------------------------ i balli

def test_the_mazurka_is_dotted_and_leans_on_the_second_beat():
    dotted = [tune for tune in danze.TUNES["mazurka"]["verse"] if any(abs(d - 0.75) < 1e-6 for figure in tune for _s, d, _g in figure)]
    assert len(dotted) == len(danze.TUNES["mazurka"]["verse"])
    cells = danze.drums(8, "mazurka", "chorus", 1, 0, 0, False, False, False)
    assert all("snare" in cells[12 * bar + 4][1] and cells[12 * bar + 4][2] > cells[12 * bar + 8][2] for bar in range(8))


def test_the_trio_goes_up_and_the_song_comes_home():
    for genre, seed in (("mazurka", 1), ("tarantella", 1)):
        song, _project = _song(genre, "allegra", seed)
        trio = {s["key"] for s in song["sections"] if s["name"] == "Trio"}
        assert trio == {q._trio_key(song["key"])} and song["sections"][-1]["key"] == song["key"]


def test_the_tambourine_never_stops_and_the_soloist_calls_over_it():
    cells = danze.drums(8, "tarantella", "solo", 1, 0, 0, False, False, False)
    assert all("tambourine" in cells[12 * bar + i][1] for bar in range(8) for i in range(0, 12, 2))
    song, project = _song("tarantella", "allegra", 1)
    calls = _section(song, project, "melody", "solo")
    assert calls and all(t % 12 < 6 for t, _d, _n in calls) and not _section(song, project, "bass", "solo")


def test_the_second_time_is_ornamented_but_keeps_the_theme():
    for genre in ("mazurka", "tarantella"):
        song, project = _song(genre, "allegra", 1)
        first, again = ({(t, n[-1]) for t, _d, n in _section(song, project, "melody", "verse", k)} for k in (0, 1))
        assert len(first & again) >= 0.8 * len(first) and first != again


# ------------------------------------------------------------ l'etnico

def test_the_bell_keeps_the_seven_strokes_and_the_weaves_interlock():
    cells = afro.drums(8, "verse", 1, 0, False)
    for pair in range(4):
        struck = {i for i in range(12) if "cowbell" in cells[24 * pair + 2 * i][1]}
        assert struck == set(afro.BELL)
    for high, low in afro.WEAVES:
        assert not set(high) & set(low) and set(high) | set(low) == set(range(12))


def test_the_answer_is_the_same_phrase_while_the_soloist_is_silent():
    song, project = _song("afro68", "allegra", 1)
    solo, reply = _section(song, project, "melody", "verse"), _section(song, project, "pad", "verse")
    assert solo and reply and all(t % 12 < 6 for t, _d, _n in solo) and all(t % 12 >= 6 for t, _d, _n in reply)
    assert [(t, d) for t, d, _n in reply if t < 12] == [(t - 12, d) for t, d, _n in reply if t >= 12]


def test_the_village_has_no_voices_and_many_instruments():
    """Il tema gira fra gli strumenti etnici, la risposta e' di un'altra famiglia, e nessuna parte e' cantata."""
    from core import quicksong as q
    leads, replies = set(), set()
    for mood in q.GENRES_DATA["afro68"]["moods"]:
        for seed in range(30):
            made = q.resolve({"genre": "afro68", "mood": mood, "seed": seed})["instruments"]
            assert not any(word in name for name in made.values() for word in ("Choir", "Voice")), made
            assert len(set(made.values())) == len(made), made                                  # due parti, due strumenti
            assert (made["melody"] in q._VILLAGE_WINDS) != (made["pad"] in q._VILLAGE_WINDS), made
            leads.add(made["melody"])
            replies.add(made["pad"])
    assert leads == set(q._INSTRUMENT_ALTS_GENRE["afro68"]["melody"]) and len(replies) >= 7
    chosen = q.resolve({"genre": "afro68", "mood": "allegra", "seed": 1, "parts": {"melody": {"instrument": "Flute"}}})["instruments"]
    assert chosen["melody"] == "Flute"


# ------------------------------------------------------------ il lo-fi

def test_the_melody_breathes_and_the_drums_leave_in_the_pause():
    song, project = _song("lofi", "calma", 1)
    sung = _section(song, project, "melody", "verse", bar=4.0)
    assert sung and all(t % 16 < 8 for t, _d, _n in sung)
    assert not _section(song, project, "drums", "bridge", bar=4.0) and not _section(song, project, "bass", "bridge", bar=4.0)
    assert _section(song, project, "comp", "bridge", bar=4.0)


def test_the_bass_follows_the_kick():
    chords = [ChordSpan(4.0 * k, 4.0, (0, 9, 5, 7)[k % 4], True, 4, None) for k in range(8)]
    _song("lofi", "calma", 1)                                                                  # rende disponibili gli strumenti del genere
    parts = ("comp", "comp2", "bass", "melody", "drums")
    c = {"genre": "lofi", "mood": "calma", "parts": {}, "seeds": {p: 5 for p in parts},
         "instruments": dict(zip(parts, ("Electric_Piano_1", "Pad_2_warm", "Fretless_Bass", "Vibraphone", "Drums")))}
    made = lofi.band(c, {"melody": ""}, chords, "chorus", C_MAJOR, 0, 32.0, "normal")
    from core.bigband import _events
    kicks = {round(e.start, 3) for e in _events(made["drums"]) if "kick" in ([e.name] if e.name else [i.get("name") for i in e.items or []])}
    starts = [round(e.start, 3) for e in _events(made["bass"]) if e.kind != "rest"]
    assert sum(t in kicks for t in starts) >= len(starts) - 2                                  # salvo la salita all'ottava in fondo al giro


@pytest.mark.parametrize("genre", ["lofi", "afro68", "elettronica"])
def test_in_a_loop_only_the_drums_change_from_one_round_to_the_next(genre):
    song = q.quick_song({"genre": genre, "mood": q.GENRES_DATA[genre]["moods"][0], "loop": True, "seed": 8, "variety": 0})
    made = {part: re.findall(rf'^Box {name} "[^"]*" \|[\d.]+:\n((?:  .*\n?)+)', song["text"], re.M) for part, name in song["choices"]["instruments"].items()}
    assert len(set(made["drums"])) >= 3 and len(made["drums"]) == 4
    assert made["bass"][0] == made["bass"][2] and made["comp"][0] == made["comp"][2]                # l'armonia e' la stessa

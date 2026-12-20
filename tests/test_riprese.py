"""I temi che tornano variati (core.riprese) in swing, big band, bossa, funk e mazurka, e il gruppo che non urta il tema."""

import _config_isolation  # noqa: F401
import pytest

from core import harmony_check
from core import quicksong as q
from core.instruments import get_instrument
from core.project_io import parse_project_text
from core.rhythm_generate import ChordSpan, parse_key
from core.riprese import clear_text, varied
from st_language.midi import resolve_event_notes

VARIED = ("swing", "bigband", "bossa", "funk", "mazurka")


def _song(genre, seed):
    moods = q.GENRES_DATA[genre]["moods"]
    song = q.quick_song({"genre": genre, "mood": moods[(seed - 1) % len(moods)], "seed": seed, "duration": 120})
    return song, parse_project_text(song["text"], "Brano")


def _tunes(song, project, bar):
    """{nome della sezione: [le note del tema, una lista per ogni volta che la sezione passa]}."""
    track = next(t for t in project.tracks if t.name == song["choices"]["instruments"]["melody"])
    events = [e for e in track.parsed_events(project.patterns, meter=project.meter()) if e.kind != "rest"]
    out = {}
    for part in song["sections"]:
        a, b = bar * part["start_bar"], bar * (part["start_bar"] + part["bars"])
        tune = [(round(float(e.start) - a, 2), round(float(e.duration), 2), tuple(resolve_event_notes(e, track.instrument)[0]))
                for e in events if a - 1e-6 <= e.start < b - 1e-6]
        if part["role"] not in ("break", "fade", "intro", "solo", "end") and tune:
            tonic = parse_key(part["key"])[0]                 # gli ultimi giri possono salire di tonalita': si contano i gradi
            out.setdefault(part["name"], []).append([(t, d, tuple((p - tonic) % 12 for p in n)) for t, d, n in tune])
    return out


@pytest.mark.parametrize("genre", VARIED)
@pytest.mark.parametrize("seed", [1, 2])
def test_a_returning_theme_is_recognisable_but_never_a_copy(genre, seed):
    song, project = _song(genre, seed)
    bar = 3 if genre == "mazurka" else 4
    returned = 0
    for name, tunes in _tunes(song, project, bar).items():
        for k, tune in enumerate(tunes[1:], 1):
            assert tune not in tunes[:k], (name, k)
            returned += 1
            # la prima frase ha lo stesso ritmo, e nel resto la maggior parte delle note parte dove partiva
            head = lambda notes: [t for t, _d, _n in notes if t < 2 * bar - 1]
            first, again = ({t for t, _d, _n in notes} for notes in (tunes[0], tune))
            assert head(tunes[0]) == head(tune) and len(first & again) >= 0.7 * len(first), (name, k)
    assert returned


@pytest.mark.parametrize("genre", ["swing", "bigband", "bossa"])
@pytest.mark.parametrize("seed", [1, 3, 5, 7])
def test_the_band_does_not_rub_against_the_theme(genre, seed):
    song, project = _song(genre, seed)
    melody = [song["choices"]["instruments"]["melody"]]
    assert len(harmony_check.check_project(project, melody_tracks=melody)) <= 2
    for track in project.tracks:
        if not track.instrument.is_percussion:
            for event in track.parsed_events(project.patterns, meter=project.meter()):
                notes = resolve_event_notes(event, track.instrument)[0] if event.kind != "rest" else []
                assert not notes or max(notes) <= track.instrument.range_high, (track.name, notes)


class _Harmony:
    """Un accordo solo, do maggiore."""

    def chord_at(self, _t):
        return ChordSpan(start_beat=0.0, duration_beats=32.0, root_pc=0, third=4, has_fifth=True, seventh=None)


def test_the_first_phrase_the_last_note_and_the_gaps_stay():
    phrase = [(0.0, 1.0, 64), (1.0, 1.0, 67), (2.0, 1.0, 72), (3.0, 2.0, 67)]
    notes = [(8.0 * k + t, d, p, False) for k in range(4) for t, d, p in phrase]
    scale = [0, 2, 4, 5, 7, 9, 11]
    assert varied(notes, _Harmony(), scale, 0, 32.0, 8.0, 55, 80) == notes
    for turn in range(1, 6):
        again = varied(notes, _Harmony(), scale, turn, 32.0, 8.0, 55, 80)
        assert again != notes and [n for n in again if n[0] < 8] == notes[:4] and again[-1] == notes[-1]
        assert all(n[0] % 8 + n[1] <= 5.0 + 1e-6 and n[2] % 12 in scale for n in again)            # i buchi restano buchi


def test_clear_text_drops_only_what_rubs():
    text, melody = "8: 90@ 4[c*4 e*4 g*4] 90@ 4[c*4 f*4 a*4]", "8: 90@ 4c*5 90@ 4f#*4"
    cleared = clear_text(text, melody, "Piano", 4.0)
    assert "f*4" not in cleared and "a*4" in cleared and "[c*4 e*4 g*4]" in cleared
    assert clear_text(text, "8: 90@ 8c*5", "Piano", 4.0) == text
    assert get_instrument("Piano").range_low < 48


@pytest.mark.parametrize("genre", ["metal", "chacha"])
@pytest.mark.parametrize("seed", [4, 5, 7, 8])
def test_the_choruses_have_no_chord_a_semitone_from_the_theme(genre, seed):
    """Nel metal i tritoni dei riff col basso restano: sono il suono del genere."""
    moods = q.GENRES_DATA[genre]["moods"]
    song = q.quick_song({"genre": genre, "mood": moods[seed % len(moods)], "seed": seed, "duration": 120})
    project = parse_project_text(song["text"], "Brano")
    choruses = [(4 * p["start_bar"], 4 * (p["start_bar"] + p["bars"])) for p in song["sections"] if p["role"] in ("chorus", "end")]
    comps = {song["choices"]["instruments"].get(part) for part in ("comp", "comp2")}
    clashes = harmony_check.check_project(project, melody_tracks=[song["choices"]["instruments"]["melody"]])
    assert choruses and not [k for k in clashes if k.kind == "minor_second" and k.other_track in comps and any(a <= k.beat < b for a, b in choruses)]

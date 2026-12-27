"""I brani lunghi di «Un brano in 60 secondi», da 5 a 10 minuti (core.quicksong._long_sections): ogni genere arriva vicino alla
durata chiesta senza superarla, il testo e' valido e l'armonia tiene come nei brani corti."""
from core import harmony_check as hc
from core import quicksong as q
from core.project_io import parse_project_text
from tests.test_quicksong import _valid

LONG = [d for d in q.DURATIONS if d > 240]


def _clashes(song):
    project = parse_project_text(song["text"], "Brano")
    name = (song["choices"].get("tracks") or {}).get("melody") or song["choices"]["instruments"].get("melody")
    melody = [name] if name else []
    found = [c for c in hc.check_project(project, melody_tracks=melody) if not (song["genre"] in q.TRITONE_GENRES and c.kind == "tritone")]
    return len(found), hc.weighty_notes(project, melody) or 1


def ten_minutes(genre):
    """Il brano da 10 minuti di un genere: lo usano test_quick_long_*.py, divisi perche' online ogni file gira su un solo processo."""
    song = q.quick_song({"genre": genre, "mood": q.GENRES_DATA[genre]["moods"][0], "duration": 600, "seed": 7})
    _valid(q, song)
    assert 0.85 * 600 <= song["seconds"] <= 600, song["seconds"]
    roles = [s["role"] for s in song["sections"]]
    assert sum(r == "end" for r in roles) == 1 and not any(r in ("intro", "end") for r in roles[1:-2])
    clashes, notes = _clashes(song)
    assert clashes / notes <= 0.15, f"{clashes} scontri su {notes} note"


def five_to_nine_minutes(genre):
    """Da 5 a 9 minuti il brano cresce e non supera mai la durata chiesta."""
    moods = q.GENRES_DATA[genre]["moods"]
    lengths = []
    for duration in (300, 420, 540):
        song = q.quick_song({"genre": genre, "mood": moods[-1], "duration": duration, "seed": 21, "bpm": 100})
        assert 0.75 * duration <= song["seconds"] <= duration, (duration, song["seconds"])
        lengths.append(song["seconds"])
    assert lengths == sorted(set(lengths))


def test_a_long_song_has_solos_that_differ():
    for genre in ("rock", "pop", "jazz"):
        song = q.quick_song({"genre": genre, "mood": q.GENRES_DATA[genre]["moods"][0], "duration": 600, "seed": 7, "compact": False})
        project = parse_project_text(song["text"], "Brano")
        name = (song["choices"].get("tracks") or {}).get("melody") or song["choices"]["instruments"]["melody"]
        track = next(t for t in project.tracks if t.name == name)
        events = [e for e in project.track_events(track) if e.kind == "note"] if hasattr(project, "track_events") else \
            [e for e in track.parsed_events(project.patterns, project.meter()) if e.kind == "note"]
        beats = {"4/4": 4, "3/4": 3, "6/8": 3, "7/8": 3.5}[song["meter"]]
        at, solos = 0.0, []
        for s in song["sections"]:
            end = at + s["bars"] * beats
            if s["role"] == "solo":
                solos.append(tuple((round(float(e.start) - at, 3), e.letter, e.octave) for e in events if at <= float(e.start) < end))
            at = end
        assert len(solos) >= 2 and all(solos) and len(set(solos)) >= 0.9 * len(solos), (genre, len(set(solos)), len(solos))


def test_every_long_duration_and_every_form():
    for k, duration in enumerate(LONG):
        for form in q.FORMS:
            song = q.quick_song({"genre": ("pop", "valzer", "hiphop")[k % 3], "duration": duration, "form": form, "seed": 3 + k, "ending": "sfumato"})
            assert 0.7 * duration <= song["seconds"] <= 1.05 * duration, (duration, form, song["seconds"])


def test_the_march_goes_home_at_the_da_capo():
    """In un brano lungo la marcia ricomincia dopo il Trio: la prima parte torna nella sua tonalita'."""
    song = q.quick_song({"genre": "marcia", "duration": 600, "seed": 7})
    roles = [s["role"] for s in song["sections"]]
    assert "verse" in roles[roles.index("bridge"):]

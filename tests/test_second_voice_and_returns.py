"""La seconda voce non urta il gruppo, la ritmica della big band ascolta i sassofoni, e il tema che torna non e' una copia."""
import _config_isolation  # noqa: F401  (isola la configurazione: prima di importare core)
import pytest
from core import harmony_check
from core.project_io import parse_project_text
from core.quicksong import part_track, quick_song
from core.riprese import clear_voice, run_up
from core.rhythm_generate import ChordSpan

C = [ChordSpan(0.0, 4.0, 0, True, 4)]


@pytest.mark.parametrize("genre,mood", [("afro68", "allegra"), ("afro68", "giocosa"), ("bossa", "allegra"), ("bossa", "intima"),
                                        ("mazurka", "malinconica"), ("mazurka", "festosa"), ("soul", "allegra")])
def test_the_second_voice_is_never_a_semitone_from_the_band(genre, mood):
    for seed in (11, 23768):
        song = quick_song({"genre": genre, "mood": mood, "seed": seed, "duration": 90})
        if "harm" not in song["parts"]:
            continue
        project = parse_project_text(song["text"], "Brano")
        clashes = harmony_check.check_project(project, melody_tracks=[part_track(song["choices"], "harm")])
        assert [str(c) for c in clashes if c.kind == "minor_second"] == []


@pytest.mark.parametrize("genre", ["afro68", "soul", "newwave", "ballata", "ballata68", "chacha", "marcia", "orchestrale",
                                   "jazz", "grunge", "disco", "samba", "pop", "country", "valzer", "reggae", "fusion",
                                   "hiphop", "lofi", "elettronica"])
def test_a_returning_theme_starts_the_same_and_then_changes(genre):
    song = quick_song({"genre": genre, "seed": 11, "duration": 120})
    project = parse_project_text(song["text"], "Brano")
    track = next(t for t in project.tracks if t.name == part_track(song["choices"], "melody"))
    notes, bar = harmony_check._sounding(project, track), 3 if genre in ("afro68", "ballata68", "valzer") else 4
    seen, before = {}, None
    for s in song["sections"]:
        again, before = s["name"] == before, s["name"]
        if s["role"] not in (("chorus",) if genre == "valzer" else ("verse", "chorus")):      # la strofa del valzer torna fiorita
            continue
        a = s["start_bar"] * bar
        body = [(round((t - a) * 4) / 4, p % 12) for t, _d, p in notes if a - 1e-6 <= t < a + s["bars"] * bar - 1e-6]
        if not body:                                                    # la strofa dell'hip hop: il posto della voce
            continue
        first = seen.setdefault((s["name"], s["bars"]), body)
        if first is not body and genre == "jazz" and again:              # AABA: la seconda A di fila ribadisce il tema
            assert body == first
        elif first is not body:
            assert body != first
            same = 2 * bar - (1 if genre == "valzer" else 0)            # nel valzer l'ultimo quarto puo' gia' salire verso la parte variata
            assert [n for n in body if n[0] < same] == [n for n in first if n[0] < same]


def test_clear_voice_moves_a_note_that_rubs():
    made = clear_voice("4: 4d*4", "4: 4g*4", {"comp": "4: 4[c#*4 e*4]"}, {"comp": "Piano", "harm": "Trumpet"}, C, range(0, 12, 2), 4.0)
    assert "d*4" not in made and "r" not in made.split()[1:2]
    assert clear_voice("4: 4e*4", "4: 4g*4", {"comp": "4: 4[c*4 g*4]"}, {"comp": "Piano", "harm": "Trumpet"}, C, (0, 2, 4, 5, 7, 9, 11), 4.0) == "4: 4e*4"


def test_run_up_only_when_the_section_returns():
    chords = [ChordSpan(4.0 * k, 4.0, (0, 5)[k % 2], True, 4) for k in range(8)]
    bass = [(0.5 * k, 0.5, [36 if k // 8 % 2 == 0 else 41], 90) for k in range(64)]
    assert run_up(bass, chords, (0, 2, 4, 5, 7, 9, 11), 0, 32.0) == bass
    first, second = (run_up(bass, chords, (0, 2, 4, 5, 7, 9, 11), turn, 32.0) for turn in (1, 2))
    assert first != bass and second != bass and first != second
    assert len(first) == len(bass)


@pytest.mark.parametrize("mood", ["allegra", "romantica", "nostalgica"])
def test_the_big_band_rhythm_section_listens_to_the_saxes(mood):
    song = quick_song({"genre": "bigband", "mood": mood, "seed": 11, "duration": 90})
    project = parse_project_text(song["text"], "Brano")
    reeds = [part_track(song["choices"], p) for p in ("harm", "bari") if p in song["choices"]["instruments"]]
    clashes = harmony_check.check_project(project, melody_tracks=reeds)
    assert [str(c) for c in clashes if c.kind == "minor_second"] == []
    assert len(clashes) <= 4


def test_steady_bass_prefers_the_melody_to_the_section():
    from core.ska import steady_bass
    line = "4: 2c*4"
    assert steady_bass(line, "4: 4g*4", C) == line
    assert steady_bass(line, "4: 4g*4", C, [(0.0, 4.0, 66, 80)]) != line


def test_the_jazz_and_samba_bass_make_no_tritone_with_the_theme():
    for genre in ("jazz", "samba"):
        song = quick_song({"genre": genre, "mood": "allegra", "seed": 11, "duration": 90})
        project = parse_project_text(song["text"], "Brano")
        clashes = harmony_check.check_project(project, melody_tracks=[part_track(song["choices"], "melody")])
        assert len(clashes) <= 1, [str(c) for c in clashes]


def test_steady_bass_keeps_the_sixteenths():
    from core.ska import steady_bass
    assert steady_bass("16: 3c*2 c*2 12r", "1: f#*4", C).startswith("16:")


@pytest.mark.parametrize("genre,mood", [("rock", "energica"), ("polka", "allegra"), ("tarantella", "allegra"), ("psichedelico", "sognante")])
def test_bass_and_organ_leave_room_for_the_theme(genre, mood):
    song = quick_song({"genre": genre, "mood": mood, "seed": 11, "duration": 120})
    project = parse_project_text(song["text"], "Brano")
    theme = [part_track(song["choices"], p) for p in ("melody", "harm") if p in song["choices"]["instruments"]]
    clashes = harmony_check.check_project(project, melody_tracks=theme)
    assert len(clashes) <= 2, [str(c) for c in clashes]
    assert not [c for c in clashes if c.kind == "minor_second"]


def test_steady_bass_keeps_the_length_of_a_three_beat_section():
    from core.ska import steady_bass
    assert steady_bass("4: 2c*2 r 2c*2 r", "4: 4f#*4 2c*4", C, total=6.0).endswith("r")


def test_no_list_of_the_data_is_overwritten_in_quicksong():
    """La lista dei bassi che scansano il tema aveva preso il nome di quella dei bassi senza variazioni (cha-cha-cha, punk, grunge,
    polka) e la copriva: nel cha-cha-cha e nel punk il basso era tornato a variare a caso."""
    import ast
    import inspect
    from core import quicksong
    from core import quicksong_data as data
    taken = set()
    for node in ast.parse(inspect.getsource(quicksong)).body:
        if isinstance(node, ast.ImportFrom):
            taken |= {a.asname or a.name for a in node.names}
        elif isinstance(node, ast.Assign):
            assert not taken & {t.id for t in node.targets if isinstance(t, ast.Name)}
    assert quicksong._STEADY_BASS_GENRES is data._STEADY_BASS_GENRES


@pytest.mark.parametrize("genre,part", [("pianosolo", "melody"), ("chitarrasola", "comp")])
def test_the_solo_instrument_changes_something_when_a_section_returns(genre, part):
    song = quick_song({"genre": genre, "seed": 11, "duration": 120})
    project = parse_project_text(song["text"], "Brano")
    for track in project.tracks:
        notes, seen, changed = harmony_check._sounding(project, track), {}, []
        for s in [s for s in song["sections"] if s["role"] in ("verse", "chorus")]:
            a = 4 * s["start_bar"]
            body = [(round((t - a) * 4) / 4, p % 12) for t, _d, p in notes if a - 1e-6 <= t < a + 4 * s["bars"] - 1e-6]
            if s["name"] in seen:
                changed.append(body != seen[s["name"]])
            seen.setdefault(s["name"], body)
        assert changed and any(changed), track.name

"""Jazz modale, blues acustico, folk d'autore, sinfonica classica e le scene da cinema muto dell'orchestrale
(core.modale, core.blues_acustico, core.folk, core.sinfonica, core.scene)."""
import pytest

from core import harmony_check
from core import quicksong as q
from core.rhythm_generate import parse_key
from core.project_io import parse_project_text
from core.scene import SCENES
from core.varianti import counts, sound
from st_language.midi import resolve_event_notes, sounding_events
from tests.test_quicksong import _valid

GENRES = ("modale", "bluesacustico", "rurale", "folk", "sinfonica")


def _song(genre, mood=None, seed=1, duration=60, **more):
    song = q.quick_song({"genre": genre, "mood": mood or q.GENRES_DATA[genre]["moods"][0], "seed": seed, "duration": duration, **more})
    return song, parse_project_text(song["text"], "B")


def _track(song, role):
    return (song["choices"].get("tracks") or {}).get(role) or song["choices"]["instruments"].get(role)


def _notes(project, name):
    track = next(t for t in project.tracks if t.name == name)
    out = []
    for e in sounding_events(track.parsed_events(project.patterns, meter=project.meter())):
        if e.kind not in ("control", "sustain", "tempo_marker", "rest") and e.duration > 0:
            out.append((e.start, e.duration, tuple(sorted(resolve_event_notes(e, track.instrument)[0]))))
    return out


@pytest.mark.parametrize("genre", GENRES)
def test_every_mood_writes_a_song_without_clashes(genre):
    for k, mood in enumerate(q.GENRES_DATA[genre]["moods"]):
        song, project = _song(genre, mood, seed=60 + k)
        _valid(q, song, 60)
        clashes = [c for c in harmony_check.check_project(project, melody_tracks=[_track(song, "melody")])
                   if not (genre in q.TRITONE_GENRES and c.kind == "tritone")]
        assert not clashes, (mood, clashes[:3])


@pytest.mark.parametrize("genre", GENRES)
@pytest.mark.parametrize("duration", [15, 240, 600])
def test_short_and_long_songs_keep_their_length(genre, duration):
    song, _project = _song(genre, seed=5, duration=duration)
    _valid(q, song, duration)


@pytest.mark.parametrize("genre", GENRES)
@pytest.mark.parametrize("more", [{"meter": "3/4"}, {"chords": "Am F C G"}, {"loop": True}, {"parts": {"melody": {"on": False}}}, {"parts": {"comp": {"on": False}}}],
                         ids=["tre_quarti", "accordi_miei", "loop", "senza_melodia", "senza_accordi"])
def test_the_choices_of_the_user_still_work(genre, more):
    song, project = _song(genre, seed=8, **more)
    assert song["bars"] > 0 and project.tracks


def test_two_songs_of_a_genre_have_different_tunes():
    for genre in GENRES:
        tunes = set()
        for seed in range(8):
            song, project = _song(genre, seed=seed)
            root = parse_key(song["choices"]["key"])[0]
            tunes.add(tuple((round(s % 4, 2), (p[-1] - root) % 12) for s, _d, p in _notes(project, _track(song, "melody"))[:8]))
        assert len(tunes) >= 7, genre


@pytest.mark.parametrize("genre", GENRES)
def test_the_tunes_move_by_step(genre):
    """Su dodici semi: per grado da 0.52 a 0.65, salti da 0.07 a 0.11. Prima di core.insieme.led: grado 0.25-0.4, salti fino a 0.4."""
    from core.melody_generate import melody_measures
    if genre == "bluesacustico":                             # la scala del blues e' a cinque note: il suo grado arriva a tre semitoni
        near = far = moves = 0
        for seed in range(1, 7):
            song, project = _song(genre, seed=seed)
            line = [p[-1] for _s, _d, p in _notes(project, _track(song, "melody"))]
            gaps = [abs(b - a) for a, b in zip(line, line[1:]) if a != b]
            near, far, moves = near + sum(g <= 3 for g in gaps), far + sum(g > 7 for g in gaps), moves + len(gaps)
        assert near / moves >= 0.65 and far / moves <= 0.08
        return
    found = []
    for seed in range(1, 7):
        song, project = _song(genre, seed=seed)
        found.append(melody_measures([(s, d, p[-1]) for s, d, p in _notes(project, _track(song, "melody"))]))
    assert sum(m["step"] for m in found) / 6 >= 0.42 and sum(m["leap"] for m in found) / 6 <= 0.18


def test_modal_jazz_stays_long_on_a_chord():
    for seed in range(4):
        song, project = _song("modale", seed=seed)
        bass = _notes(project, _track(song, "bass"))
        assert len({p[0] % 12 for _s, _d, p in bass}) >= 3                     # il basso cammina
        assert any(s["name"] == "Tema" for s in song["sections"])


@pytest.mark.parametrize("genre", ["bluesacustico", "rurale"])
def test_the_acoustic_blues_goes_round_in_twelve_or_eight_bars(genre):
    for seed in range(6):
        song, project = _song(genre, seed=seed)
        assert all(s["bars"] % 12 == 0 or s["bars"] % 8 == 0 for s in song["sections"] if s["name"].startswith("Giro")), song["sections"]
        guitar = _notes(project, _track(song, "comp"))
        assert min(p[0] for _s, _d, p in guitar) < 50 < max(p[-1] for _s, _d, p in guitar)       # il pollice e le dita


def test_the_acoustic_blues_bends_its_notes_and_the_guitar_answers():
    """Misure su 48 semi: quinta bemolle 0.10 del canto, sensibile mai, battute senza canto 0.26 (dove la chitarra suona la sua frase)."""
    blue = tones = 0
    for seed in range(8):
        song, project = _song("bluesacustico", seed=seed)
        root = parse_key(song["choices"]["key"])[0]
        sung = _notes(project, _track(song, "melody"))
        assert not [p for _s, _d, p in sung if (p[-1] - root) % 12 == 11], seed
        blue, tones = blue + sum((p[-1] - root) % 12 == 6 for _s, _d, p in sung), tones + len(sung)
        assert ">" in "".join(song["text"].split("Box " + _track(song, "melody"))[1:]), seed                    # la nota tirata
        guitar = _notes(project, _track(song, "comp"))
        for bar in set(range(song["bars"])) - {int(s // 4) for s, _d, _p in sung}:
            assert sum(1 for s, _d, p in guitar if bar <= s / 4 < bar + 1) >= 3, (seed, bar)            # nessun vuoto senza risposta
        heard = {(p[0] - root) % 12 for _s, _d, p in guitar} | {(m - root) % 12 for _s, _d, p in guitar for m in p}
        assert {5, 11} <= heard and 10 in heard, seed                                              # le settime del V e della tonica
    assert blue / tones >= 0.05


def test_the_symphony_goes_to_another_key_and_comes_back():
    song, _project = _song("sinfonica", "allegra", seed=3, duration=240)
    names = [s["name"] for s in song["sections"]]
    assert names.index("Primo tema") < names.index("Secondo tema") and names[-1] == "Coda" and names.count("Primo tema") >= 2


def test_the_slowdown_of_a_two_hand_part_does_not_cut_the_hands():
    """Il tempo si scrive a inizio battuta, mai dentro le due voci."""
    import re
    for genre in ("bluesacustico", "rurale", "folk"):
        for seed in range(4):
            song, _project = _song(genre, seed=seed, ending="rallentando")
            for hands in re.findall(r"\{[^}]*;[^}]*\}", song["text"]):
                assert "tempo=" not in hands, (genre, seed, hands)


def test_the_silent_film_scenes_change_the_first_theme():
    first = counts("orchestrale")[3] - len(SCENES) + 1
    assert [sound("orchestrale", n)["scene"] for n in range(first, first + len(SCENES))] == list(SCENES)
    plain, project = _song("orchestrale", "tesa", seed=2)
    heard = {tuple(_notes(project, _track(plain, "comp")))}
    for n in range(first, first + len(SCENES)):
        song, project = _song("orchestrale", "tesa", seed=2, variants=(0, 0, 0, n))
        _valid(q, song, 60)
        heard.add(tuple(_notes(project, _track(song, "comp"))))
    assert len(heard) == len(SCENES) + 1


@pytest.mark.parametrize("mood", ("allegra", "drammatica", "elegante"))
def test_the_symphony_rests_all_together_only_before_the_development(mood):
    song, project = _song("sinfonica", mood, seed=4, bars=56)
    total = 4 * sum(s["bars"] for s in song["sections"])
    busy = [False] * int(4 * total)
    for track in project.tracks:
        for start, long, _pitches in _notes(project, track.name):
            for k in range(int(round(4 * start)), min(len(busy), int(round(4 * (start + long))))):
                busy[k] = True
    growth = next(4 * s["start_bar"] for s in song["sections"] if s["role"] == "bridge") - 4 * song["sections"][0]["start_bar"]
    first = 4 * song["sections"][0]["bars"]
    for k in range(len(busy) - 7):
        if k >= 4 * first - 8 and not any(busy[k:k + 6]):                # un beat e mezzo di silenzio di tutti
            assert growth - 2 - 1e-6 <= k / 4.0 < growth, (mood, k / 4.0)

"""Ragtime, klezmer, gospel, flamenco, rumba gitana e salsa (core.ragtime, core.klezmer, core.gospel, core.flamenco, core.salsa)."""
import pytest

from core import harmony_check
from core import quicksong as q
from core.melody_generate import melody_measures
from core.rhythm_generate import parse_key
from core.varianti import counts
from tests.test_modale_blues_folk_sinfonica import _notes, _song, _track
from tests.test_quicksong import _valid

GENRES = ("ragtime", "klezmer", "gospel", "flamenco", "rumba", "salsa")


@pytest.mark.parametrize("genre", GENRES)
def test_every_mood_writes_a_song_without_clashes(genre):
    for k, mood in enumerate(q.GENRES_DATA[genre]["moods"]):
        song, project = _song(genre, mood, seed=60 + k)
        _valid(q, song, 60)
        clashes = harmony_check.check_project(project, melody_tracks=[_track(song, "melody")])
        assert not clashes, (mood, clashes[:3])


@pytest.mark.parametrize("genre", GENRES)
@pytest.mark.parametrize("duration", [15, 240, 600])
def test_short_and_long_songs_keep_their_length(genre, duration):
    song, _project = _song(genre, seed=5, duration=duration)
    _valid(q, song, duration)


@pytest.mark.parametrize("genre", GENRES)
@pytest.mark.parametrize("more", [{"meter": "3/4"}, {"meter": "4/4"}, {"meter": "6/8"}, {"chords": "Am F C G"}, {"loop": True}, {"parts": {"melody": {"on": False}}},
                                  {"parts": {"comp": {"on": False}}}, {"ending": "sfumato", "key": "Fm"}, {"ensemble": "elettronica"}],
                         ids=["tre_quarti", "quattro_quarti", "sei_ottavi", "accordi_miei", "loop", "senza_melodia", "senza_accordi", "sfumato_minore", "elettronica"])
def test_the_choices_of_the_user_still_work(genre, more):
    song, project = _song(genre, seed=8, **more)
    assert song["bars"] > 0 and project.tracks


@pytest.mark.parametrize("genre", GENRES)
def test_the_songs_have_different_tunes(genre):
    tunes, found, steps = set(), [], 3.0 if genre == "flamenco" else 4.0
    for seed in range(0, 64, 8):
        song, project = _song(genre, seed=seed)
        root, notes = parse_key(song["choices"]["key"])[0], _notes(project, _track(song, "melody"))
        tunes.add(tuple((round(s % steps, 2), (p[-1] - root) % 12) for s, _d, p in notes[:8]))
        found.append(melody_measures([(s, d, p[-1]) for s, d, p in notes], steps))
    assert len(tunes) == 8
    # il gospel canta sulla pentatonica, come gli spiritual: qui la terza minore e' un passo
    assert sum(m["step"] for m in found) / 8 >= (0.22 if genre == "gospel" else 0.28) and sum(m["leap"] for m in found) / 8 <= 0.24, found


@pytest.mark.parametrize("genre", GENRES)
def test_every_variant_changes_the_song(genre):
    top = counts(genre)
    plain = _song(genre, seed=3)[0]["text"]
    for aspect in (0, 1, 2, 3):
        for number in range(1, top[aspect] + 1):
            song, _project = _song(genre, seed=3, variants=[number if k == aspect else 0 for k in range(5)])
            _valid(q, song, 60)
            assert song["text"] != plain, (aspect, number)


def test_the_ragtime_is_a_piano_whose_trio_moves_up_a_fourth():
    song, project = _song("ragtime", "allegra", seed=2, duration=180, key="C")
    assert [t.instrument.name for t in project.tracks if _notes(project, t.name)] == ["Piano", "Piano"]
    keys = {s["role"]: s["key"] for s in song["sections"]}
    assert keys["verse"] == "C" and keys["solo"] == "F", keys


def test_the_flamenco_counts_twelve_beats_and_the_rumba_four():
    song, _project = _song("flamenco", seed=2)
    assert song["meter"] == "3/4" and all(s["bars"] % 4 == 0 for s in song["sections"])
    assert _song("rumba", seed=2)[0]["meter"] == "4/4"


def test_the_klezmer_ends_on_three_hits_and_the_salsa_on_two():
    for genre, hits in (("klezmer", 3), ("salsa", 2)):
        song, project = _song(genre, "festosa", seed=2)
        last = {s for s, _d, _p in _notes(project, _track(song, "comp")) if s >= (song["bars"] - 1) * 4}
        assert len(last) == hits, (genre, last)


def test_the_last_gospel_refrain_rises_a_semitone():
    song, _project = _song("gospel", "festosa", seed=2, duration=240, key="C")
    keys = [s["key"] for s in song["sections"] if s["role"] == "chorus"]
    assert keys[0] == "C" and parse_key(keys[-1])[0] == 1, keys


def test_the_ragtime_bass_moves_near_and_not_only_on_the_root():
    """Nei rag veri il basso del primo quarto e' la fondamentale sei volte su dieci, non sempre."""
    from types import SimpleNamespace
    from core.ragtime import stride
    chords = [SimpleNamespace(root_pc=pc, third=4, fifth=7, seventh=None, has_fifth=True, start_beat=4.0 * k, duration_beats=4.0) for k, pc in enumerate((0, 5, 0, 7) * 2)]
    roots = total = 0
    for seed in range(20):
        for t, _d, notes, _v in stride(chords, 32.0, [0, 2, 4, 5, 7, 9, 11], str(seed), 88, False):
            if t % 4 == 0:
                roots, total = roots + (min(notes) % 12 == chords[int(t // 4)].root_pc), total + 1
            assert 24 <= min(notes) and len(notes) <= 4
    assert 0.6 <= roots / total <= 0.95, roots / total


def test_the_choir_moves_its_voices_as_little_as_it_can():
    from types import SimpleNamespace
    from core.insieme import led_grip
    span = lambda pc, third=4: SimpleNamespace(root_pc=pc, third=third, fifth=7, seventh=None, has_fifth=True)
    grip = led_grip(span(0), None, 57, 76)
    for chord in (span(5), span(0), span(7), span(9, 3), span(2, 3), span(7), span(0)):
        after = led_grip(chord, grip, 57, 76)
        assert len(after) == 3 and 57 <= after[0] and after[-1] <= 76 and sum(abs(a - b) for a, b in zip(grip, after)) <= 9, (grip, after)
        grip = after


@pytest.mark.parametrize("genre", ["tango", "napoletana", "quartetto", "concerto", "notturno"])
def test_the_figures_counted_on_old_music_have_no_clashes(genre):
    """Le due ultime figure e l'ultimo gruppo di giri di ogni genere."""
    top = counts(genre)
    for number, seed in ((top[1] - 1, 4), (top[1], 5)):
        song, project = _song(genre, seed=seed, variants=[0, number, 0, top[3], 0])
        _valid(q, song, 60)
        assert not harmony_check.check_project(project, melody_tracks=[_track(song, "melody")]), number


@pytest.mark.parametrize("genre", ["tango", "napoletana", "flamenco", "rumba", "salsa"])
def test_the_genres_that_play_their_own_variants_have_no_clashes(genre):
    """Ogni numero delle varianti, con un tema composto ogni volta da capo."""
    top = counts(genre)
    for n in range(1, max(top[:4]) + 1):
        mood = q.GENRES_DATA[genre]["moods"][n]
        song, project = _song(genre, mood, seed=30 + n, variants=[min(n, t) for t in top[:4]] + [2 * n])
        _valid(q, song, 60)
        assert not harmony_check.check_project(project, melody_tracks=[_track(song, "melody")]), (genre, n)
        assert "maj7" not in song["text"].split("\n\n", 1)[1] or genre == "salsa"


def test_the_salsa_bass_jumps_over_the_downbeat_and_the_piano_never_stops():
    """Il tumbao: dopo la prima battuta il basso attacca sul levare del due e sul quattro; il montuno suona in ogni battuta."""
    song, project = _song("salsa", "festosa", seed=4)
    section = next(s for s in song["sections"] if s["role"] == "chorus")
    first = 4.0 * sum(s["bars"] for s in song["sections"][:song["sections"].index(section)])
    bass = [s - first for s, _d, _p in _notes(project, _track(song, "bass")) if first + 4 <= s < first + 4.0 * section["bars"]]
    piano = [s - first for s, _d, _p in _notes(project, _track(song, "comp")) if first <= s < first + 4.0 * section["bars"]]
    assert sum(s % 4 in (1.5, 3.0) for s in bass) >= 0.75 * len(bass), bass
    assert all(sum(4 * b <= s < 4 * b + 4 for s in piano) >= 4 for b in range(section["bars"]))


def test_the_flamenco_guitar_leans_on_the_accents_of_the_twelve_beats():
    from core.flamenco import ACCENTS, MARKS
    for name, marks in MARKS.items():
        strong = {beat for beat, how in marks if how in "DB"}
        assert set(ACCENTS) <= {int(b) for b in strong}, name
        assert all(a < b for (a, _x), (b, _y) in zip(marks, marks[1:]))


def test_the_rumba_fan_has_sixteen_strokes_and_keeps_moving():
    from core.flamenco import FANS, _STROKES
    assert all(len(fan) == 16 and set(fan) - {"."} <= set(_STROKES) and fan.count(".") <= 2 for fan in FANS)


def test_the_mandolin_shakes_the_long_notes_of_the_neapolitan_song():
    song, _project = _song("napoletana", "romantica", seed=2)
    assert song["choices"]["instruments"]["melody"] == "Acoustic_Guitar_Steel" and "$trem" in song["text"]

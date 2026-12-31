"""Qualita' misurabile dei generatori (docs, 8.7): per ogni genere di «Un brano in 60 secondi» e per un insieme fisso di semi,
i registri delle parti non si sovrappongono, le note forti della melodia sono dell'accordo, le quinte e le ottave parallele
fra basso e melodia restano rare; per ogni stile, piu' intensita' non e' mai meno note. Le soglie sono quelle misurate sul
generatore di oggi (con un po' di margine): una modifica che peggiora una misura fa fallire il test, e va ascoltata a
confronto prima e dopo con gli stessi semi."""
import os
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _config_isolation  # noqa: F401,E402

import pytest  # noqa: E402

from core import rhythm_generate as rg  # noqa: E402
from core.project_io import parse_project_text  # noqa: E402
from core.quicksong import _COMFORT_HIGH, GENRES_DATA, quick_song  # noqa: E402

SEEDS = (1, 2)
_cache = {}


def _notes(project, track):
    """[(inizio in beat, durata, [note MIDI])] di una traccia."""
    from st_language.midi import resolve_event_notes, sounding_events
    out = []
    for ev in sounding_events(track.parsed_events(project.patterns, meter=project.meter())):
        if ev.kind in ("control", "sustain", "tempo_marker", "rest"):
            continue
        if getattr(ev, "grace", None) or ev.duration <= 0:      # un abbellimento si suona prima del tempo: non e' la nota sul tempo
            continue
        notes, _velocity = resolve_event_notes(ev, track.instrument)
        if notes:
            out.append((ev.start, ev.duration, sorted(notes)))
    return out


def _bends(project, track):
    """{inizio: nota d'arrivo} delle note piegate (il bend blues parte un semitono sotto e arriva sulla nota)."""
    from core.chords import pitch_to_midi
    return {round(ev.start, 4): pitch_to_midi(*ev.slide_points[-1]) for ev in track.parsed_events(project.patterns, meter=project.meter())
            if ev.kind == "slide" and ev.slide_points}


def _song(genre, seed):
    key = (genre, seed)
    if key not in _cache:
        mood = GENRES_DATA[genre]["moods"][seed % len(GENRES_DATA[genre]["moods"])]
        made = quick_song({"genre": genre, "mood": mood, "duration": 45, "seed": seed, "variety": 0})
        project = parse_project_text(made["text"], "Prova")
        names = made["choices"]["instruments"]
        parts = {part: _notes(project, t) for part, name in names.items() for t in project.tracks if t.name == name
                 and part in ("melody", "bass", "comp", "comp2")}
        parts["bends"] = next((_bends(project, t) for t in project.tracks if t.name == names.get("melody")), {})
        bar = {"4/4": 4.0, "3/4": 3.0, "6/8": 3.0, "7/8": 3.5}[made["meter"]]
        _cache[key] = (parts, bar)
    return _cache[key]


@pytest.mark.parametrize("genre", list(GENRES_DATA))
def test_registers_of_the_parts_do_not_overlap(genre):
    for seed in SEEDS:
        parts, _bar = _song(genre, seed)
        if not parts.get("melody") or not parts.get("bass") or not parts.get("comp"):
            continue
        bass = statistics.mean(n[2][0] for n in parts["bass"])
        comp = statistics.mean(sum(n[2]) / len(n[2]) for n in parts["comp"])
        melody = statistics.mean(n[2][-1] for n in parts["melody"])
        assert bass + 5 <= comp, (genre, seed, bass, comp)               # il basso sta sotto l'accompagnamento (elettronica: il pad e' basso, 6 semitoni)
        assert melody >= comp - 8, (genre, seed, melody, comp)           # la melodia non scende sotto di esso
        # un'ottava meno uno: nelle atmosfere tese il basso tiene la tonica sotto la strofa (pedale), che sta un po' sopra le fondamentali
        assert melody >= bass + 11, (genre, seed, melody, bass)
        assert min(n[2][0] for n in parts["bass"]) >= 28, genre          # nessuna nota sotto il mi basso del contrabbasso


def _jazz_genre(genre):
    """Il genere ha il carattere del jazz (MELODY_CHARACTERS: "tensions"): sul tempo forte la melodia tiene anche le tensioni."""
    from core.melody_generate import MELODY_CHARACTERS
    from core.quicksong import _GENRE_CHARACTER
    return bool(MELODY_CHARACTERS.get(_GENRE_CHARACTER.get(genre, ""), {}).get("tensions"))


def _strong_beat_hits(genre, seed):
    parts, bar = _song(genre, seed)
    comping = parts.get("comp", []) + parts.get("comp2", [])
    harmony = comping + parts.get("bass", [])
    jazz = _jazz_genre(genre)
    hits = total = 0
    for start, _dur, notes in parts.get("melody", []):
        if abs(start % bar) > 1e-6:
            continue
        index = int(start // bar)
        pitch_classes = {n % 12 for s, _d, ns in harmony if index * bar - 1e-6 <= s < (index + 1) * bar - 1e-6 for n in ns}
        chord = {n % 12 for s, _d, ns in comping if index * bar - 1e-6 <= s < (index + 1) * bar - 1e-6 for n in ns}
        root = next((ns[0] % 12 for s, _d, ns in parts.get("bass", []) if abs(s - start) < 1e-6), None)
        if jazz and root is not None:
            # le tensioni del jazz sopra la fondamentale del basso (core.melody_generate._jazz_tensions): la nona, la sesta sugli
            # accordi maggiori e di settima, l'undicesima sui minori. Negli standard sono un quarto delle note sul primo tempo.
            intervals = {(pc - root) % 12 for pc in chord}
            pitch_classes |= {(root + 2) % 12}
            if 4 in intervals or 10 in intervals:
                pitch_classes |= {(root + 9) % 12}
            if 3 in intervals:
                pitch_classes |= {(root + 5) % 12}
        if len(pitch_classes) < 2 or len(chord) < 2:
            # nella battuta l'accordo non si sente: solo la fondamentale del basso, o l'accompagnamento a note singole sopra un basso
            # che cammina (il rock'n'roll nostalgico: la e sol nella battuta di la minore, dove il do della melodia e' giusto)
            continue
        if len(chord) == 2 and any((root + 7) % 12 in chord for root in chord):
            # l'accompagnamento suona solo power chord (fondamentale e quinta): la terza la mette la melodia
            root = next(r for r in chord if (r + 7) % 12 in chord)
            pitch_classes |= {(root + 3) % 12, (root + 4) % 12}
        hits += parts["bends"].get(round(start, 4), notes[-1]) % 12 in pitch_classes
        total += 1
    return hits, total


def test_melody_notes_on_the_strong_beat_belong_to_the_chord():
    all_hits = all_total = 0
    for genre in GENRES_DATA:
        hits = total = 0
        for seed in SEEDS:
            h, t = _strong_beat_hits(genre, seed)
            hits, total = hits + h, total + t
        if total >= 6:
            assert hits / total >= 0.85, (genre, hits, total)
        all_hits, all_total = all_hits + hits, all_total + total
    # contando la terza sopra i power chord e saltando le battute col solo basso il totale e' circa il 97,6 %: 0.95 tiene il margine
    assert all_hits / all_total >= 0.95, (all_hits, all_total)


def test_parallel_fifths_and_octaves_between_bass_and_melody_stay_rare():
    parallel = pairs = 0
    for genre in GENRES_DATA:
        for seed in SEEDS:
            parts, bar = _song(genre, seed)
            previous = None
            for start, _dur, notes in parts.get("melody", []):
                if abs(start % bar) > 1e-6:
                    continue
                under = [n for s, d, n in parts.get("bass", []) if s - 1e-6 <= start < s + d - 1e-6]
                current = (notes[-1], under[0][0]) if under else None
                if previous and current:
                    pairs += 1
                    first, second = (previous[0] - previous[1]) % 12, (current[0] - current[1]) % 12
                    moved = previous[0] != current[0] and previous[1] != current[1]
                    parallel += moved and first == second and first in (0, 7)
                previous = current
    assert pairs > 300
    assert parallel / pairs <= 0.2, (parallel, pairs)                # misurato 0.14: da portare a zero


SONG = "ST: 2.6\nTempo: 100 BPM\nMetrica: 4/4\nTonalita: C\n\nPiano:\n  1: C | Am | F | G | C | Am | F | G |\n"
def _energy(text, instrument):
    """La somma delle velocity di tutti gli attacchi: la «forza» di un testo."""
    from core.model import Project
    project = Project(name="t")
    track = project.add_track("X", instrument, text)
    return sum(max(1, e.velocity or 80) for e in track.parsed_events(project.patterns, meter=project.meter())
               if e.kind in ("note", "chord", "block"))


def test_more_intensity_means_more_energy_for_every_style():
    from mobile import engine
    for kind, styles, instrument in (("drums", rg.DRUM_STYLES, "Drums"), ("bass", rg.BASS_STYLES, "Bass"),
                                     ("comping", rg.COMPING_STYLES, "Piano")):
        for style in styles:
            energy = []
            for intensity in ("light", "normal", "full"):
                total = 0
                for seed in (1, 2, 3):
                    text = engine.generate(SONG, kind, {"style": style, "bars": 8, "seed": seed, "intensity": intensity,
                                                        "variability": 0, "source": "Piano"})["text"]
                    total += _energy(text, instrument)
                energy.append(total)
            assert energy[0] < energy[1] <= energy[2] and energy[0] < energy[2], (kind, style, energy)


# ------------------------------------------------------------------ melodie dal motivo (core.melody_generate)

def _melody_measures():
    from core.melody_generate import melody_measures
    out = []
    for genre in GENRES_DATA:
        for seed in SEEDS:
            parts, bar = _song(genre, seed)
            notes = [(s, d, n[-1]) for s, d, n in parts.get("melody", [])]
            if len(notes) >= 8:
                out.append(((genre, seed), melody_measures(notes, bar)))
    return out


def test_the_melodies_move_by_step_with_few_leaps_and_bring_their_motif_back():
    """Soglie tarate sulle misure di tools/misura_melodie.py (tutti i generi, semi 1 e 2): in media grado 0.556, salti 0.096,
    battute con le stesse note (anche trasposte) di un'altra 0.385, ribattute 0.12; prima del motivo: grado 0.44, salti 0.11,
    note uguali 0.21. Una modifica che peggiora queste medie fa fallire il test."""
    rows = _melody_measures()
    assert len(rows) >= 40

    def mean(key):
        return statistics.mean(m[key] for _k, m in rows)
    assert mean("step") >= 0.5, mean("step")
    assert mean("leap") <= 0.12, mean("leap")
    assert mean("same_notes_transposed") >= 0.3, mean("same_notes_transposed")
    assert mean("repeat") <= 0.2, mean("repeat")
    assert all(m["durations"] >= 3 for _k, m in rows), [k for k, m in rows if m["durations"] < 3]      # durate diverse


def test_the_melody_score_prefers_the_stepwise_phrase_with_a_peak_to_an_arpeggio():
    from core.melody_generate import melody_score
    from core.rhythm_generate import extract_chords_from_track
    chords = extract_chords_from_track("4C 4G", {})
    stepwise = [(0, 1, 72), (1, 0.5, 74), (1.5, 0.5, 76), (2, 1, 74), (3, 0.5, 72), (3.5, 0.5, 71), (4, 2, 72)]
    arpeggio = [(0, 0.5, 60), (0.5, 0.5, 64), (1, 0.5, 67), (1.5, 0.5, 72), (2, 0.5, 67), (2.5, 0.5, 64), (3, 0.5, 60),
                (3.5, 0.5, 67), (4, 0.5, 72)]
    assert melody_score(stepwise, chords, "chorus") > melody_score(arpeggio, chords, "chorus")
    assert melody_score(stepwise, chords) == melody_score(list(stepwise), chords)


def test_the_same_seed_gives_the_same_melody_and_the_song_stays_fast():
    import time
    first = quick_song({"genre": "pop", "mood": "allegra", "duration": 60, "seed": 7})
    started = time.time()
    second = quick_song({"genre": "pop", "mood": "allegra", "duration": 60, "seed": 7})
    assert first["text"] == second["text"]
    assert time.time() - started < 5.0            # dal tocco al primo suono: sul computer di prova circa 0.2 s


def test_the_key_depends_on_the_genre_and_suits_the_guitar_or_the_horns():
    keys = {}
    for genre in ("pop", "rock", "jazz", "soul", "blues", "country"):
        for seed in range(1, 9):
            keys.setdefault(genre, set()).add(quick_song({"genre": genre, "mood": "allegra", "duration": 15, "seed": seed})["key"])
    assert len(set.union(*keys.values())) >= 8                     # tonalita' varie
    assert len({genre: frozenset(k) for genre, k in keys.items()}.values()) > 2        # lo stesso seme non da' la stessa tonalita' in ogni genere
    assert not keys["rock"] & {"Bb", "Eb", "Ab"}                    # il rock sta dove la chitarra suona piena


# ------------------------------------------------------------------ il carattere della melodia per genere

def test_every_genre_has_a_melody_character_that_exists():
    from core.melody_generate import MELODY_CHARACTERS
    from core.quicksong import _GENRE_CHARACTER
    assert set(GENRES_DATA) <= set(_GENRE_CHARACTER)
    assert set(_GENRE_CHARACTER.values()) <= set(MELODY_CHARACTERS)
    for name, ch in MELODY_CHARACTERS.items():
        assert ch["form"] in ("sentence", "period", "sequence", "call", "ostinato"), name
        assert ch["rhythm"] in ("mixed", "straight", "synco", "offbeat", "slow"), name
        assert ch.get("verse", name) in MELODY_CHARACTERS, name


def _group(genres, key):
    rows = [m for (genre, _seed), m in _melody_measures() if genre in genres]
    assert rows, genres
    return statistics.mean(m[key] for m in rows)


def test_reggae_starts_in_the_upbeat_ska_sometimes_and_the_other_genres_do_not():
    """Misure (semi 1-4): reggae 1.0, tutti gli altri 0.0. Lo ska parte in levare in una parte delle battute: quando ci partivano
    tutte, la melodia sembrava un esercizio."""
    assert _group(("reggae",), "offbeat_start") >= 0.9
    assert 0.1 <= _group(("ska",), "offbeat_start") <= 0.8, _group(("ska",), "offbeat_start")
    # nel blues acustico e nel jazz modale la voce entra spesso dopo il primo tempo, sulla chitarra o sull'ostinato (12 semi: 0.23 e 0.28)
    for call in ("bluesacustico", "rurale", "modale"):
        assert _group((call,), "offbeat_start") <= 0.8, call
    # la salsa e la rumba cantano sulla clave: una parte delle battute parte in levare (40 semi: 0.37 e 0.21)
    for clave in ("salsa", "rumba"):
        assert _group((clave,), "offbeat_start") <= 0.6, clave
    others = [g for g in GENRES_DATA if g not in ("reggae", "ska", "bluesacustico", "rurale", "modale", "salsa", "rumba")]
    # su otto semi la media e' 0.058 (da 0.04 a 0.08 secondo la coppia): 0.05 reggeva solo coi semi 1 e 2
    assert _group(others, "offbeat_start") <= 0.06


def test_latin_jazz_and_funk_syncopate_and_marches_waltzes_and_country_do_not():
    """Misure: sincopi (note lunghe sul «e») 0.20 nei generi sincopati, 0.02 in quelli a crome regolari."""
    assert _group(("bossa", "samba", "chacha", "jazz", "swing", "bigband", "fusion", "funk", "soul", "disco"), "synco") >= 0.12
    assert _group(("country", "valzer", "mazurka", "marcia", "polka", "minuetto", "punk", "metal", "grunge", "rock"), "synco") <= 0.06


def test_jazz_and_big_band_develop_the_motif_in_sequence():
    """Misure: battute uguali o in sequenza a un'altra 0.74 in jazz, swing e big band, 0.43 nei generi a frasi e a periodi."""
    sequence = _group(("jazz", "swing", "bigband"), "same_notes_transposed")
    assert sequence >= 0.6
    assert sequence >= _group(("pop", "rock", "country", "valzer", "marcia"), "same_notes_transposed") + 0.15


def test_every_genre_with_a_melody_keeps_steps_leaps_and_repeats_in_range():
    """Misure per genere (semi 1-5, tools/misura_melodie.py --per-genere): grado da 0.32 (etnico 6/8) a 0.62, salti fino a 0.16,
    ribattute fino a 0.26 (0.33 coi semi 1 e 2 dell'etnico 6/8; i salti della new wave coi semi 1 e 2 sono 0.221, su 24 semi 0.154): nessun genere diventa un arpeggio, una scala o una nota ripetuta."""
    genres = sorted({genre for (genre, _seed), _m in _melody_measures()})
    assert len(genres) >= 30, genres
    for genre in genres:
        assert _group((genre,), "step") >= 0.30, genre
        assert _group((genre,), "leap") <= 0.23, genre
        assert _group((genre,), "repeat") <= 0.36, genre


def test_the_rock_genres_and_the_tarantella_leap_more_than_waltzes_and_the_minuet():
    """Misure (semi 1 e 2): salti 0.127 in rock, punk, metal, grunge e tarantella; 0.089 in bossa, valzer, mazurka e minuetto
    (prima del ritornello senza martello e delle note di passaggio 0.14 e 0.06: nelle melodie popolari vere i salti sono
    l'11-17 %). Il jazz non e' piu' fra i calmi: negli standard i salti sono il 15 % (vedi il test qui sotto)."""
    leaping = _group(("rock", "punk", "metal", "grunge", "tarantella"), "leap")
    calm = _group(("bossa", "valzer", "mazurka", "minuetto"), "leap")
    assert leaping >= 0.11, leaping
    assert calm <= 0.10, calm
    assert leaping >= calm + 0.035, (leaping, calm)


def test_jazz_and_big_band_speak_jazz():
    """Il linguaggio del jazz, misurato sugli standard del 1919-1930 (OpenEWLD, pubblico dominio negli Stati Uniti): settima e
    tensioni sono un quarto delle note sul primo tempo, i salti il 15 %, una battuta su cinque parte in levare. Misure di oggi (semi
    1 e 2): salti 0.10 in jazz e big band; prima delle tensioni 0.06, e sul primo tempo la settima e le tensioni non c'erano mai."""
    from core.melody_generate import MELODY_CHARACTERS
    assert all(MELODY_CHARACTERS[name].get("tensions") for name in ("jazz", "bigband"))
    assert _group(("jazz", "bigband"), "leap") >= 0.08
    assert _group(("jazz", "swing", "bigband"), "offbeat_start") >= 0.05
    beyond = total = 0
    for genre in ("jazz", "swing", "bigband"):
        for seed in SEEDS:
            parts, bar = _song(genre, seed)
            for start, _d, notes in parts.get("melody", []):
                root = next((ns[0] % 12 for s, _dd, ns in parts.get("bass", []) if abs(s - start) < 1e-6), None)
                if abs(start % bar) > 1e-6 or root is None:
                    continue
                total += 1
                beyond += (notes[-1] - root) % 12 not in (0, 3, 4, 7)     # settima o tensione sopra la fondamentale del basso
    assert total >= 60, total
    assert 0.12 <= beyond / total <= 0.45, (beyond, total)


def test_the_minuet_and_the_waltzes_move_by_step_more_than_the_rock_genres():
    """Misure: grado 0.58 nel minuetto, nel valzer e nella mazurka, 0.47 in rock, punk, metal e grunge."""
    smooth = _group(("minuetto", "valzer", "mazurka"), "step")
    rock = _group(("rock", "punk", "metal", "grunge"), "step")
    assert smooth >= 0.52, smooth
    assert smooth >= rock + 0.05, (smooth, rock)


# ---------------------------------------------------------------------------
# La tessitura della melodia: ogni strumento resta sotto il suo tetto (dove comincia a stridere)
# ---------------------------------------------------------------------------

def _melody_instruments():
    """Tutti gli strumenti che la melodia di un brano in 60 secondi puo' avere: organici, alternative, strumenti dei generi."""
    from core import quicksong as q
    found = {v["melody"] for v in q._ENSEMBLE_PARTS.values() if v.get("melody")}
    for pools in q._INSTRUMENT_ALTS.values():
        found.update(pools.get("melody", ()))
    for pools in q._INSTRUMENT_ALTS_GENRE.values():
        found.update(pools.get("melody", ()))
    return sorted(found)


def _top_note(made, instrument):
    from st_language.midi import resolve_event_notes, sounding_events
    project = parse_project_text(made["text"], "Prova")
    track = next((t for t in project.tracks if t.name == instrument), None)
    if track is None:
        return None
    top = None
    for ev in sounding_events(track.parsed_events(project.patterns, meter=project.meter())):
        if ev.kind in ("control", "sustain", "tempo_marker", "rest") or ev.duration <= 0:
            continue
        pitches, _v = resolve_event_notes(ev, track.instrument)
        if pitches:
            top = max(pitches) if top is None else max(top, max(pitches))
    return top


def test_every_melody_instrument_has_a_ceiling_or_is_a_keyboard():
    from core import quicksong as q
    for name in _melody_instruments():
        assert name in q._COMFORT_HIGH or name in q._NO_COMFORT_HIGH, name
    assert not set(q._COMFORT_HIGH) & set(q._NO_COMFORT_HIGH)


# generi con ritmi, forme e registri diversi: il tetto vale dappertutto, nel verso, nel ritornello e nell'ultimo ritornello
_CEILING_GENRES = (("punk", "grintosa"), ("ska", "allegra"), ("newwave", "malinconica"), ("country", "allegra"),
                   ("tarantella", "energica"), ("orchestrale", "calma"), ("rock", "energica"), ("afro68", "energica"))


@pytest.mark.parametrize("instrument", sorted(_COMFORT_HIGH))
def test_every_melody_instrument_stays_below_its_ceiling(instrument):
    from core.quicksong import _SCREAM
    limit = _COMFORT_HIGH[instrument] + _SCREAM         # il grido voluto dell'ultimo ritornello piu' intenso
    for genre, mood in _CEILING_GENRES:
        for seed in SEEDS:
            made = quick_song({"genre": genre, "mood": mood, "duration": 60, "seed": seed,
                               "parts": {"melody": {"instrument": instrument}}})
            top = _top_note(made, instrument)
            if top is not None and made["choices"]["instruments"].get("melody") == instrument:
                assert top <= limit, (instrument, genre, mood, seed, top, limit)


def test_the_flute_of_the_ethnic_six_eight_stays_below_d_sharp_six():
    for seed in range(1, 13):
        made = quick_song({"genre": "afro68", "mood": "energica", "duration": 60, "seed": seed,
                           "parts": {"melody": {"instrument": "Flute"}}})
        assert _top_note(made, "Flute") <= 87, seed                 # MIDI 87 = re diesis 6


@pytest.mark.parametrize("genre", ["punk", "corale", "pianosolo", "ballata68"])
def test_songs_of_one_genre_have_their_own_theme(genre):
    """Prima i temi scritti erano pochi e molti brani dello stesso genere cominciavano uguali."""
    themes = set()
    for seed in range(1, 7):
        song = quick_song({"genre": genre, "seed": seed, "bars": 32, "key": "C"})
        project = parse_project_text(song["text"], genre)
        tune = project.tracks[-1] if genre in ("pianosolo", "corale") else next(t for t in project.tracks if t.name == song["choices"]["instruments"]["melody"])
        themes.add(tuple((duration, notes[-1]) for _start, duration, notes in _notes(project, tune)[:16]))
    assert len(themes) >= 5

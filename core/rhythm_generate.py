"""
Generazione algoritmica (non basata su IA) di linee di basso e di batteria:
risultato istantaneo, riproducibile per seme e senza dipendenze pesanti (nessun
modello, nessun download, nessuna GPU/CPU intensiva).

Batteria: libreria di pattern per genere (rock, funk, four-on-the-floor,
reggae one-drop, punk, soul, bossa nova, rock'n'roll, shuffle, swing jazz),
ciascuno un giro in 4/4: di 16 sedicesimi, oppure di 12 terzine di ottavo
per shuffle e swing (ogni stile dichiara la sua griglia, vedi
DRUM_STYLES) - vocabolario
ritmico generico e non protetto da copyright (come una progressione di
accordi: la definizione astratta di un genere, non l'espressione originale
di un autore), non importato da nessuna libreria esterna.

Basso: segue gli accordi gia' scritti in un'altra traccia del progetto
(estratti con extract_chords_from_track, simboli o blocchi [...]), in piu'
stili: fondamentale, fondamentale/quinta, walking bass (con la terza e la
settima vere dell'accordo e una nota di avvicinamento cromatico
all'accordo successivo), pedale, due quarti, ottave, blues 1-3-5-6, ottavi,
reggae, bossa nova e shuffle. Ogni stile dichiara la sua griglia (quarti,
ottavi o terzine di ottavo, vedi BASS_PATTERNS).

Entrambi hanno un parametro di variabilita' (0 = sempre lo stesso risultato,
fino a 1) e un seme: a parita' di stile, variabilita' e seme il testo generato
e' identico (riproducibile), cambiando il seme cambia la variazione - note
fantasma, cassa extra, fill diversi, note di passaggio, pause e note tenute
del basso; vedi generate_drum_pattern/generate_bass_from_chords.

Entrambi supportano una "variazione ogni N battute" (fill di batteria /
trattamento alternativo del basso) per evitare il suono meccanico di un
giro ripetuto identico all'infinito - vedi fill_every/variation_every.

Metriche: ogni stile di batteria dichiara la sua (4/4 se non indicata; vedi
drum_styles_for_meter per 3/4, 6/8 e 12/8). Basso e accompagnamento seguono
gli accordi e ripetono il disegno dello stile su battute della durata
indicata (bar_beats), quindi funzionano con qualunque metrica: un disegno
pensato per 4/4 viene troncato alla battuta piu' corta; alcuni stili sono
pensati apposta per 3/4 e 6/8 (valzer, arpeggio in 6/8).
"""

import random
import re
from fractions import Fraction
from typing import Dict, List, NamedTuple, Optional, Tuple

from .chords import parse_chord_symbol, pc_to_letter, midi_note, recognize_chord, CHORD_QUALITIES, pitch_to_midi
from .instruments import PERCUSSION_MAP
from .notation import NotationError, Pattern, parse_track_text
from .model import Project
from . import user_styles
from .i18n import tr


class Variability(NamedTuple):
    """Quanto variare, per aspetto (ciascuno 0-1): 'rhythm' (giri e ritmi
    alternativi, fill, colpi o note che saltano, si allungano o si
    aggiungono, anticipi), 'notes' (note e armonia: varianti, note di
    passaggio, salti d'ottava, note fantasma della batteria, colori e
    sostituzioni degli accordi) e 'dynamics' (velocity). I generatori
    accettano anche un solo numero, che vale per tutti e tre."""
    rhythm: float = 0.0
    notes: float = 0.0
    dynamics: float = 0.0

    def any(self) -> bool:
        return max(self) > 0


def _variability(value) -> Variability:
    """Variability con ogni aspetto limitato a 0-1, da un numero, una
    tupla/Variability o un dizionario {'rhythm', 'notes', 'dynamics'}."""
    if isinstance(value, dict):
        value = Variability(**value)
    if isinstance(value, (int, float)):
        value = (value, value, value)
    return Variability(*(max(0.0, min(1.0, float(v))) for v in value))

SLOTS_PER_BAR = 16  # sedicesimi per battuta in 4/4 (default di _pattern; le altre metriche passano i loro slot)
TRIPLET_SLOTS_PER_BAR = 12  # terzine di ottavo (8T:) per battuta in 4/4: 3 per beat, per shuffle/swing
DEFAULT_GRID = "16:"
TRIPLET_GRID = "8T:"


def tracks_duration_beats(project: Project, exclude_track_name: Optional[str] = None,
                           midi_dir: Optional[str] = None) -> float:
    """Durata (in beat) della piu' lunga tra le tracce del progetto gia'
    scritte, escludendo (se dato) 'exclude_track_name' - tipicamente la
    traccia di destinazione su cui si sta per generare batteria/basso, la cui
    durata attuale non e' un riferimento utile. Usata dai dialoghi di
    generazione per far coprire di default al risultato l'intera estensione
    della musica gia' presente nelle altre tracce, invece di fermarsi prima.
    Le tracce audio contano fino alla fine della loro ultima clip."""
    max_beats = 0.0
    audio = [t for t in project.tracks if t.is_audio and t.name != exclude_track_name]
    if audio:
        from .audio_tracks import audio_tracks_end_beat
        max_beats = audio_tracks_end_beat(project, audio)
    for track in project.tracks:
        if track.name == exclude_track_name or track.is_audio:
            continue
        events = track.parsed_events(project.patterns, midi_dir=midi_dir, meter=project.meter())
        if events:
            max_beats = max(max_beats, max(e.start + e.duration for e in events))
    return max_beats


def track_end_beat(project: Project, track, midi_dir: Optional[str] = None) -> float:
    """Dove finisce il testo gia' scritto di una traccia di note (0 se e'
    vuota): dove si accoda quello che si genera."""
    if track is None or track.is_audio or not track.text.strip():
        return 0.0
    events = track.parsed_events(project.patterns, midi_dir=midi_dir, meter=project.meter())
    return max((e.start + e.duration for e in events), default=0.0)


def part_registers(project: Project, exclude_track_name: Optional[str] = None,
                   midi_dir: Optional[str] = None) -> dict:
    """Dove suonano le parti gia' scritte (note MIDI), per non sovrapporre i
    registri: 'bass_top' (la nota piu' acuta dei bassi), 'comp_top' (il
    registro alto dell'accompagnamento, 75 percentile delle note degli
    strumenti polifonici) e 'melody_low' (il registro basso delle melodie,
    10 percentile degli strumenti a una voce). Le chiavi mancano se non ci
    sono parti di quel tipo; le sigle d'accordo non contano (il loro
    registro lo decide lo strumento)."""
    from .instruments import gm_family_for_program
    groups = {"bass": [], "comp": [], "melody": []}
    for track in project.tracks:
        if track.is_audio or track.name == exclude_track_name or track.mute:
            continue
        instrument = track.instrument
        if instrument.is_percussion:
            continue
        pitches = []
        for ev in track.parsed_events(project.patterns, midi_dir=midi_dir, meter=project.meter()):
            if ev.kind == "note" and ev.letter:
                pitches.append(pitch_to_midi(ev.letter, ev.octave))
            elif ev.kind == "block" and ev.items:
                pitches += [pitch_to_midi(it["letter"], it["octave"]) for it in ev.items
                            if it.get("kind") == "note" and it.get("letter")]
        if not pitches:
            continue
        if gm_family_for_program(instrument.gm_program) == "Bassi":
            groups["bass"] += pitches
        elif instrument.polyphonic:
            groups["comp"] += pitches
        else:
            groups["melody"] += pitches
    out = {}
    if groups["bass"]:
        out["bass_top"] = max(groups["bass"])
    if groups["comp"]:
        comp = sorted(groups["comp"])
        out["comp_top"] = comp[min(len(comp) - 1, int(0.75 * len(comp)))]
    if groups["melody"]:
        mel = sorted(groups["melody"])
        out["melody_low"] = mel[int(0.1 * len(mel))]
    return out


REGISTER_MIN_SPAN = 12      # almeno un'ottava, se no il registro non si stringe


def fit_register(low: int, high: int, polyphonic: bool, registers: dict) -> Tuple[int, int]:
    """L'estensione (low, high) dello strumento ristretta per lasciare
    spazio alle altre parti (vedi part_registers): un accompagnamento sta
    sopra il basso e sotto la melodia, una melodia sopra l'accompagnamento.
    Se resterebbe meno di un'ottava, quel limite non si applica."""
    floor = registers.get("bass_top") if polyphonic else registers.get("comp_top")
    ceiling = registers.get("melody_low") if polyphonic else None
    new_low, new_high = low, high
    if floor is not None and floor + 1 <= high - REGISTER_MIN_SPAN:
        new_low = max(low, floor + 1)
    if ceiling is not None and ceiling - 1 >= new_low + REGISTER_MIN_SPAN:
        new_high = min(high, ceiling - 1)
    return new_low, new_high


def section_end_bars(project: Project, start_beat: float, bars: int, bar_beats: float,
                     exclude_track_name: Optional[str] = None) -> List[int]:
    """Le battute (da 0, contate da start_beat) che chiudono una sezione
    della Struttura brano: quelle subito prima dell'inizio di un box di
    un'altra traccia di note (Strofa, Ritornello...), se cade a inizio
    battuta. Per i fill di sezione della batteria (generate_drum_pattern)."""
    if bar_beats <= 0:
        return []
    out = set()
    for track in project.tracks:
        if track.is_audio or track.name == exclude_track_name:
            continue
        for clip in track.clips:
            rel = (clip.start_beat - start_beat) / bar_beats
            idx = int(round(rel)) - 1
            if abs(rel - round(rel)) < 1e-6 and 0 <= idx < bars - 1:
                out.add(idx)
    return sorted(out)


# ---------------------------------------------------------------------------
# Batteria
# ---------------------------------------------------------------------------

# Ogni pattern e' una lista di SLOTS_PER_BAR elementi: None (pausa) oppure una
# lista di (nome_percussione, velocity) per gli hit simultanei in quello slot.
# 'fill' e' un pattern alternativo (stessa lunghezza) sostituito al posto di
# 'main' ogni fill_every battute (vedi generate_drum_pattern), con un crash
# aggiunto in automatico all'inizio della battuta successiva (rientro tipico
# dopo un fill).
# NB: gli strumenti che suonano nello stesso slot ([kick hihat]) condividono
# la velocity del primo (vedi _slots_to_tokens): nei nuovi stili i suoni
# simultanei hanno la stessa velocity, cosi' il valore scritto e' quello che
# si sente.
def _pattern(hits: Dict[int, List[Tuple[str, int]]],
             slots: int = SLOTS_PER_BAR) -> List[Optional[list]]:
    return [hits.get(i) for i in range(slots)]


def _triplet_pattern(hits: Dict[int, List[Tuple[str, int]]],
                     slots: int = TRIPLET_SLOTS_PER_BAR) -> List[Optional[list]]:
    """Come _pattern, su una griglia di terzine di ottavo (12 slot per
    battuta di 4/4, 3 per beat: 0 = battere, 1 e 2 = le altre due terzine)."""
    return _pattern(hits, slots)


def meter_beats(meter: str) -> float:
    """Durata in beat (quarti) di una battuta nella metrica 'N/D' (es. 3/4 ->
    3, 6/8 -> 3, 12/8 -> 6). ValueError se la metrica non e' valida."""
    try:
        num, den = (int(x) for x in meter.split("/"))
    except (ValueError, AttributeError):
        raise ValueError(tr("Metrica non valida: '{meter}'", meter=meter))
    if num <= 0 or den <= 0:
        raise ValueError(tr("Metrica non valida: '{meter}'", meter=meter))
    return num * 4.0 / den


def project_bar_beats(project) -> float:
    """Durata in beat di una battuta nella metrica iniziale del progetto (4
    se la metrica non e' leggibile)."""
    try:
        return meter_beats(project.time_sig)
    except ValueError:
        return 4.0


def _normalize_meter(meter: str) -> str:
    return meter.replace(" ", "")


DRUM_STYLES: Dict[str, Dict[str, list]] = {
    "rock": {
        "main": _pattern({
            0: [("kick", 105)], 2: [("hihat", 70)], 4: [("snare", 100), ("hihat", 70)],
            6: [("hihat", 70)], 8: [("kick", 105)], 10: [("hihat", 70)],
            12: [("snare", 100), ("hihat", 70)], 14: [("hihat", 70)],
        }),
        "fill": _pattern({
            0: [("kick", 105)], 4: [("snare", 100)], 8: [("kick", 105)],
            10: [("tom1", 95)], 12: [("tom1", 95)], 13: [("tom2", 95)],
            14: [("tom2", 100)], 15: [("snare", 105)],
        }),
    },
    "funk": {
        "main": _pattern({
            0: [("kick", 105), ("hihat", 80)], 2: [("hihat", 65)],
            3: [("kick", 90)], 4: [("snare", 100), ("hihat", 80)],
            6: [("kick", 85), ("hihat", 65)], 7: [("hihat", 60)],
            8: [("hihat", 80)], 10: [("kick", 90), ("hihat", 65)],
            12: [("snare", 100), ("hihat", 80)], 14: [("snare", 55), ("hihat", 65)],
            15: [("hihat", 60)],
        }),
        "fill": _pattern({
            0: [("kick", 105), ("hihat", 80)], 4: [("snare", 100)],
            8: [("tom1", 90)], 9: [("tom1", 90)], 10: [("tom1", 95)],
            11: [("tom2", 90)], 12: [("tom2", 95)], 13: [("tom2", 95)],
            14: [("snare", 100)], 15: [("snare", 105)],
        }),
    },
    "disco": {
        "main": _pattern({
            0: [("kick", 105)], 2: [("hihat_open", 75)], 4: [("snare", 100)],
            6: [("hihat_open", 75)], 8: [("kick", 105)], 10: [("hihat_open", 75)],
            12: [("snare", 100)], 14: [("hihat_open", 75)],
        }),
        "fill": _pattern({
            0: [("kick", 105)], 4: [("snare", 100)], 8: [("kick", 105)],
            9: [("tom1", 90)], 10: [("tom1", 95)], 11: [("tom1", 95)],
            12: [("tom2", 95)], 13: [("tom2", 95)], 14: [("snare", 100)], 15: [("snare", 105)],
        }),
    },
    "reggae": {
        # "One drop": niente cassa/rullante sul battere 1, insieme solo sul 3.
        "main": _pattern({
            0: [("hihat", 65)], 2: [("hihat", 65)], 4: [("hihat", 65)],
            6: [("hihat", 65)], 8: [("kick", 105), ("snare", 100)], 10: [("hihat", 65)],
            12: [("hihat", 65)], 14: [("hihat", 65)],
        }),
        "fill": _pattern({
            2: [("hihat", 65)], 6: [("hihat", 65)], 8: [("kick", 105), ("snare", 100)],
            10: [("tom1", 90)], 12: [("tom1", 95)], 13: [("tom2", 90)],
            14: [("tom2", 95)], 15: [("snare", 100)],
        }),
    },
    "punk": {
        # Ottavi veloci e diritti, cassa sul 1 e sul 3 con una spinta prima del 4.
        "main": _pattern({
            0: [("kick", 100), ("hihat", 100)], 2: [("hihat", 85)],
            4: [("snare", 105), ("hihat", 105)], 6: [("hihat", 85)],
            8: [("kick", 100), ("hihat", 100)], 10: [("kick", 95), ("hihat", 95)],
            12: [("snare", 105), ("hihat", 105)], 14: [("hihat", 85)],
        }),
        "fill": _pattern({
            0: [("kick", 110)], 4: [("snare", 110)], 8: [("kick", 110)],
            10: [("snare", 105)], 12: [("snare", 110)], 13: [("snare", 105)],
            14: [("snare", 110)], 15: [("snare", 115)],
        }),
    },
    "soul": {
        # Groove alla Motown: rullante e battito di mani sul 2 e sul 4, charleston chiuso e tamburello sugli ottavi.
        "main": _pattern({
            0: [("kick", 92), ("hihat", 80), ("tambourine", 90)], 2: [("hihat", 55), ("tambourine", 60)],
            4: [("snare", 102), ("clap", 70), ("hihat", 80), ("tambourine", 100)], 6: [("kick", 80), ("hihat", 55), ("tambourine", 80)],
            8: [("kick", 92), ("hihat", 80), ("tambourine", 90)], 10: [("hihat", 55), ("tambourine", 60), ("kick", 70)],
            12: [("snare", 102), ("clap", 70), ("hihat", 80), ("tambourine", 100)], 14: [("hihat", 55), ("tambourine", 60)],
        }),
        "fill": _pattern({
            0: [("kick", 100)], 4: [("snare", 100)], 8: [("kick", 95)],
            10: [("snare", 80)], 11: [("snare", 85)], 12: [("tom1", 95)],
            13: [("tom1", 95)], 14: [("tom2", 100)], 15: [("snare", 105)],
        }),
    },
    "bossa": {
        # Bossa nova: cassa in "dondolo" (1, e del 2, 3, e del 4), clave di
        # rullante sul bordo (rimshot) e charleston leggero sugli ottavi.
        "main": _pattern({
            0: [("kick", 70), ("rimshot", 70), ("hihat", 70)], 2: [("hihat", 50)],
            3: [("rimshot", 70)], 4: [("hihat", 55)],
            6: [("kick", 65), ("rimshot", 65), ("hihat", 65)],
            8: [("kick", 75), ("hihat", 75)], 10: [("rimshot", 60), ("hihat", 60)],
            12: [("rimshot", 60), ("hihat", 60)], 14: [("kick", 65), ("hihat", 65)],
        }),
        "fill": _pattern({
            0: [("kick", 75), ("rimshot", 75)], 3: [("rimshot", 70)], 6: [("kick", 70), ("rimshot", 70)],
            8: [("tom1", 75)], 10: [("tom1", 80)], 12: [("tom2", 80)],
            14: [("tom2", 85)], 15: [("rimshot", 85)],
        }),
    },
    "rocknroll": {
        # Rock'n'roll anni '50: ottavi sul ride, cassa sul 1 e sul 3, rullante
        # sul 2 e sul 4 con una spinta di cassa prima del 3.
        "main": _pattern({
            0: [("kick", 90), ("ride", 90)], 2: [("ride", 65)],
            4: [("snare", 100), ("ride", 100)], 6: [("ride", 65)],
            8: [("kick", 90), ("ride", 90)], 10: [("kick", 80), ("ride", 80)],
            12: [("snare", 100), ("ride", 100)], 14: [("ride", 65)],
        }),
        "fill": _pattern({
            0: [("kick", 100)], 4: [("snare", 105)], 8: [("kick", 100)],
            10: [("snare", 95)], 12: [("tom1", 100)], 13: [("tom1", 95)],
            14: [("tom2", 100)], 15: [("snare", 110)],
        }),
    },
    "shuffle": {
        # Shuffle blues: terzine di ottavo, charleston sulla prima e sulla
        # terza terzina di ogni beat, cassa sul 1 e sul 3, rullante sul 2 e 4.
        "grid": TRIPLET_GRID,
        "main": _triplet_pattern({
            0: [("kick", 95), ("hihat", 95)], 2: [("hihat", 60)],
            3: [("snare", 100), ("hihat", 100)], 5: [("hihat", 60)],
            6: [("kick", 90), ("hihat", 90)], 8: [("hihat", 60)],
            9: [("snare", 100), ("hihat", 100)], 11: [("hihat", 60)],
        }),
        "fill": _triplet_pattern({
            0: [("kick", 105)], 3: [("snare", 100)], 6: [("kick", 100)],
            8: [("tom1", 90)], 9: [("tom1", 95)], 10: [("tom2", 95)],
            11: [("snare", 105)],
        }),
    },
    "swing": {
        # Swing jazz: ride "spang-a-lang" (1, 2, la del 2, 3, 4, la del 4),
        # charleston col pedale sul 2 e sul 4 e un rullante di commento a
        # volume basso.
        "grid": TRIPLET_GRID,
        "main": _triplet_pattern({
            0: [("ride", 80)], 3: [("ride", 70), ("hihat_pedal", 70)],
            5: [("ride", 55)], 6: [("ride", 75)],
            8: [("snare", 45)], 9: [("ride", 70), ("hihat_pedal", 70)],
            11: [("ride", 55)],
        }),
        "fill": _triplet_pattern({
            0: [("ride", 80)], 3: [("hihat_pedal", 65)], 6: [("snare", 70)],
            8: [("snare", 80)], 9: [("tom1", 85)], 10: [("tom2", 90)], 11: [("snare", 95)],
        }),
    },

    # ---- 3/4 -------------------------------------------------------------
    "waltz": {
        # Valzer: cassa sul 1, rullante leggero e charleston sul 2 e sul 3.
        "meter": "3/4",
        "main": _pattern({
            0: [("kick", 100), ("hihat", 80)], 2: [("hihat", 50)],
            4: [("snare", 70), ("hihat", 75)], 6: [("hihat", 50)],
            8: [("snare", 70), ("hihat", 75)], 10: [("hihat", 50)],
        }, 12),
        "fill": _pattern({
            0: [("kick", 100)], 4: [("snare", 90)], 6: [("tom1", 90)],
            8: [("tom1", 95)], 9: [("tom2", 95)], 10: [("tom2", 100)], 11: [("snare", 105)],
        }, 12),
    },
    "jazz_waltz": {
        # Valzer jazz: ride in terzine, charleston col pedale sul 2 e sul 3.
        "meter": "3/4",
        "grid": TRIPLET_GRID,
        "main": _triplet_pattern({
            0: [("ride", 80), ("kick", 55)], 3: [("ride", 70), ("hihat_pedal", 65)],
            5: [("ride", 55)], 6: [("ride", 70), ("hihat_pedal", 65)], 8: [("ride", 55)],
        }, 9),
        "fill": _triplet_pattern({
            0: [("ride", 80)], 3: [("snare", 70)], 5: [("snare", 75)],
            6: [("tom1", 85)], 7: [("tom2", 90)], 8: [("snare", 95)],
        }, 9),
    },

    # ---- 6/8 (due pulsazioni di tre ottavi) -----------------------------
    "ballad_68": {
        # Ballata in 6/8: charleston su ogni ottavo, cassa sul 1, rullante sul 4.
        "meter": "6/8", "grid": "8:", "pulse": 3,
        "main": _pattern({
            0: [("kick", 100), ("hihat", 80)], 1: [("hihat", 55)], 2: [("hihat", 55)],
            3: [("snare", 95), ("hihat", 75)], 4: [("hihat", 55)], 5: [("hihat", 55)],
        }, 6),
        "fill": _pattern({
            0: [("kick", 100)], 1: [("snare", 80)], 2: [("snare", 85)],
            3: [("tom1", 95)], 4: [("tom2", 95)], 5: [("snare", 105)],
        }, 6),
    },
    "afro_68": {
        # 6/8 afro-cubano: campanaccio col classico disegno in 6/8, cassa sulle
        # due pulsazioni, conga sulle terze note di ogni gruppo.
        "meter": "6/8", "grid": "8:", "pulse": 3,
        "main": _pattern({
            0: [("kick", 95), ("cowbell", 90)], 2: [("cowbell", 75), ("conga_open", 70)],
            3: [("kick", 85), ("cowbell", 80)], 4: [("cowbell", 75)], 5: [("conga_open", 75)],
        }, 6),
        "fill": _pattern({
            0: [("kick", 100), ("cowbell", 90)], 1: [("conga_open", 80)], 2: [("conga_mute", 80)],
            3: [("tom1", 95)], 4: [("tom2", 95)], 5: [("snare", 105)],
        }, 6),
    },

    # ---- 12/8 (quattro pulsazioni di tre ottavi) -------------------------
    "blues_128": {
        # Slow blues in 12/8: charleston sugli ottavi, cassa sul 1 e sul 3,
        # rullante sul 2 e sul 4 (in pulsazioni).
        "meter": "12/8", "grid": "8:", "pulse": 3,
        "main": _pattern({
            0: [("kick", 100), ("hihat", 85)], 1: [("hihat", 55)], 2: [("hihat", 60)],
            3: [("snare", 100), ("hihat", 80)], 4: [("hihat", 55)], 5: [("hihat", 60)],
            6: [("kick", 95), ("hihat", 85)], 7: [("hihat", 55)], 8: [("kick", 70), ("hihat", 60)],
            9: [("snare", 100), ("hihat", 80)], 10: [("hihat", 55)], 11: [("hihat", 60)],
        }, 12),
        "fill": _pattern({
            0: [("kick", 100), ("hihat", 85)], 3: [("snare", 100)], 6: [("kick", 95)],
            7: [("snare", 80)], 8: [("snare", 85)], 9: [("tom1", 95)],
            10: [("tom2", 95)], 11: [("snare", 105)],
        }, 12),
    },
    "slow_rock_128": {
        # Slow rock anni '50 in 12/8: terzine sul ride, cassa sul 1 e sul 3,
        # rullante secco sul 2 e sul 4.
        "meter": "12/8", "grid": "8:", "pulse": 3,
        "main": _pattern({
            0: [("kick", 95), ("ride", 85)], 1: [("ride", 60)], 2: [("ride", 60)],
            3: [("snare", 105), ("ride", 80)], 4: [("ride", 60)], 5: [("ride", 60)],
            6: [("kick", 95), ("ride", 85)], 7: [("ride", 60)], 8: [("ride", 60)],
            9: [("snare", 105), ("ride", 80)], 10: [("ride", 60)], 11: [("ride", 60)],
        }, 12),
        "fill": _pattern({
            0: [("kick", 100), ("ride", 85)], 3: [("snare", 105)], 6: [("kick", 95)],
            8: [("tom1", 90)], 9: [("tom1", 95)], 10: [("tom2", 95)], 11: [("snare", 110)],
        }, 12),
    },
}


# ---- Stili aggiunti (4/4, 5/4, 7/8) -------------------------------------
# Tenuti in un blocco a parte per non spostare quelli storici: stesso
# formato di DRUM_STYLES.
DRUM_STYLES.update({
    "hiphop": {
        # Boom-bap: cassa sul 1, sul "e" del 2 e sul 3 in levare, rullante
        # pieno sul 2 e sul 4, charleston sugli ottavi.
        "main": _pattern({
            0: [("kick", 105), ("hihat", 75)], 2: [("hihat", 60)], 4: [("snare", 105), ("hihat", 75)],
            6: [("hihat", 60)], 7: [("kick", 85)], 8: [("hihat", 75)], 10: [("kick", 95), ("hihat", 60)],
            12: [("snare", 105), ("hihat", 75)], 14: [("hihat", 60)],
        }),
        "fill": _pattern({
            0: [("kick", 105)], 4: [("snare", 105)], 8: [("kick", 100)], 10: [("snare", 90)],
            12: [("snare", 95)], 13: [("snare", 100)], 14: [("tom1", 100)], 15: [("tom2", 105)],
        }),
    },
    "halftime": {
        # Half-time: rullante solo sul 3 (la battuta "respira" il doppio).
        "main": _pattern({
            0: [("kick", 105), ("hihat", 75)], 2: [("hihat", 60)], 4: [("hihat", 70)], 6: [("hihat", 60)],
            7: [("kick", 80)], 8: [("snare", 110), ("hihat", 75)], 10: [("hihat", 60)],
            11: [("kick", 85)], 12: [("hihat", 70)], 14: [("hihat", 60)],
        }),
        "fill": _pattern({
            0: [("kick", 105)], 8: [("snare", 110)], 12: [("tom1", 95)], 13: [("tom1", 95)],
            14: [("tom2", 100)], 15: [("floor", 105)],
        }),
    },
    "metal": {
        # Doppia cassa a sedicesimi, ride sui quarti, rullante sul 2 e sul 4.
        "main": _pattern({i: ([("kick", 95)] + ([("ride", 90)] if i % 4 == 0 else [])
                              + ([("snare", 115)] if i in (4, 12) else [])) for i in range(16)}),
        "fill": _pattern({
            0: [("kick", 105)], 2: [("kick", 100)], 4: [("snare", 115)], 6: [("kick", 100)],
            8: [("tom1", 105)], 9: [("tom1", 105)], 10: [("tom2", 105)], 11: [("tom2", 105)],
            12: [("floor", 110)], 13: [("floor", 110)], 14: [("snare", 115)], 15: [("snare", 120)],
        }),
    },
    "country": {
        # "Train beat": rullante su ogni sedicesimo (piano) con gli accenti sul
        # 2 e sul 4, cassa sul 1 e sul 3.
        "main": _pattern({i: ([("kick", 95)] if i in (0, 8) else [])
                         + [("snare", 100 if i in (4, 12) else 42)] for i in range(16)}),
        "fill": _pattern({
            0: [("kick", 100), ("snare", 45)], 2: [("snare", 45)], 4: [("snare", 100)], 6: [("snare", 45)],
            8: [("snare", 70)], 9: [("snare", 75)], 10: [("snare", 80)], 11: [("snare", 85)],
            12: [("snare", 95)], 13: [("snare", 100)], 14: [("tom1", 105)], 15: [("tom2", 110)],
        }),
    },
    "samba": {
        # Samba: sedicesimi di charleston, surdo (cassa) che accenta la seconda
        # meta' di ogni mezza battuta, tamborim sul bordo del rullante.
        "main": _pattern({
            0: [("kick", 70), ("hihat", 70)], 1: [("hihat", 45)], 2: [("hihat", 55)],
            3: [("kick", 60), ("hihat", 45)], 4: [("kick", 100), ("hihat", 70)], 5: [("hihat", 45)],
            6: [("rimshot", 80), ("hihat", 55)], 7: [("hihat", 45)], 8: [("kick", 70), ("hihat", 70)],
            9: [("hihat", 45)], 10: [("rimshot", 80), ("hihat", 55)], 11: [("kick", 60), ("hihat", 45)],
            12: [("kick", 100), ("hihat", 70)], 13: [("hihat", 45)], 14: [("rimshot", 85), ("hihat", 55)],
            15: [("hihat", 45)],
        }),
        "fill": _pattern({
            0: [("kick", 80)], 4: [("kick", 100)], 8: [("rimshot", 85)], 9: [("rimshot", 80)],
            10: [("tom1", 90)], 11: [("tom1", 90)], 12: [("tom2", 95)], 13: [("tom2", 95)],
            14: [("floor", 100)], 15: [("floor", 105)],
        }),
    },
    "cha_cha": {
        # Cha-cha-cha: campanaccio sui quarti, cassa sul 1 e sul 3, il guiro "lungo, corto-corto", la conga chiusa sul 2 e i due
        # colpi aperti del "cha-cha" sul 4 e sul suo levare, coi timbales.
        "main": _pattern({
            0: [("kick", 95), ("cowbell", 90), ("guiro_long", 72)], 4: [("cowbell", 75), ("conga_mute", 76), ("guiro_short", 60)],
            6: [("guiro_short", 56)], 8: [("kick", 90), ("cowbell", 85), ("guiro_long", 68)],
            12: [("cowbell", 75), ("conga_open", 88), ("guiro_short", 60)], 14: [("timbale_hi", 66), ("conga_open", 92), ("guiro_short", 58)],
        }),
        "fill": _pattern({
            0: [("kick", 95), ("cowbell", 90)], 4: [("cowbell", 75)], 8: [("timbale_hi", 90)],
            10: [("timbale_hi", 90)], 12: [("timbale_low", 95)], 13: [("timbale_low", 95)],
            14: [("timbale_hi", 100)], 15: [("timbale_low", 105)],
        }),
    },
    "march": {
        # Marcia: grancassa sul 1 e sul 3, rullante con i classici "ta-ta-ta".
        "main": _pattern({
            0: [("kick", 100), ("snare", 100)], 4: [("snare", 85)], 6: [("snare", 70)], 7: [("snare", 75)],
            8: [("kick", 95), ("snare", 100)], 12: [("snare", 85)], 14: [("snare", 70)], 15: [("snare", 75)],
        }),
        "fill": _pattern({
            0: [("kick", 100), ("snare", 100)], 4: [("snare", 85)], **{i: [("snare", 60 + 6 * (i - 8))]
                                                                       for i in range(8, 16)},
        }),
    },

    "ska": {
        # Ska: veloce, cassa sull'1 e sul 3, rullante (cerchio) sul 2 e sul 4, il charleston aperto in levare che spinge.
        "main": _pattern({
            0: [("kick", 100), ("hihat", 55)], 2: [("hihat_open", 85)], 4: [("snare", 95), ("hihat", 55)], 6: [("hihat_open", 85)],
            8: [("kick", 95), ("hihat", 55)], 10: [("hihat_open", 85)], 12: [("snare", 95), ("hihat", 55)], 14: [("hihat_open", 85)],
        }),
        "fill": _pattern({
            0: [("kick", 100)], 4: [("snare", 95)], 8: [("snare", 90)], 10: [("snare", 95)],
            12: [("tom1", 95)], 13: [("tom1", 95)], 14: [("tom2", 100)], 15: [("snare", 105)],
        }),
    },
    "polka": {
        # Polka (liscio): «um-pa»: cassa sui tempi dispari, rullante leggero sui pari, charleston chiuso in levare.
        "main": _pattern({
            0: [("kick", 100)], 2: [("hihat", 55)], 4: [("snare", 80)], 6: [("hihat", 55)],
            8: [("kick", 95)], 10: [("hihat", 55)], 12: [("snare", 80)], 14: [("hihat", 55)],
        }),
        "fill": _pattern({
            0: [("kick", 100)], 4: [("snare", 85)], 8: [("kick", 95)], 10: [("snare", 80)], 11: [("snare", 85)],
            12: [("snare", 90)], 13: [("snare", 95)], 14: [("snare", 100)], 15: [("snare", 105)],
        }),
    },
    "mazurka": {
        # Mazurka (liscio, 3/4 veloce): cassa sull'1, il colpo di rullante sul 2 (l'accento che la distingue dal valzer), charleston
        # sul 3.
        "meter": "3/4",
        "main": _pattern({
            0: [("kick", 100), ("hihat", 70)], 4: [("snare", 90), ("hihat", 75)], 8: [("hihat", 70)], 10: [("hihat", 45)],
        }, 12),
        "fill": _pattern({
            0: [("kick", 100)], 4: [("snare", 90)], 6: [("snare", 80)], 8: [("tom1", 95)], 9: [("tom2", 95)],
            10: [("snare", 100)], 11: [("snare", 105)],
        }, 12),
    },
    "tarantella": {
        # Tarantella (6/8 veloce): il tamburello su ogni ottavo con l'accento sulle due pulsazioni, cassa sulle pulsazioni.
        "meter": "6/8", "grid": "8:", "pulse": 3,
        "main": _pattern({
            0: [("kick", 100), ("tambourine", 100)], 1: [("tambourine", 65)], 2: [("tambourine", 70)],
            3: [("kick", 90), ("tambourine", 95)], 4: [("tambourine", 65)], 5: [("tambourine", 75)],
        }, 6),
        "fill": _pattern({
            0: [("kick", 100), ("tambourine", 100)], 1: [("tambourine", 80)], 2: [("snare", 90)],
            3: [("snare", 95)], 4: [("tom1", 95)], 5: [("snare", 105), ("tambourine", 100)],
        }, 6),
    },

    # ---- 5/4 (cinque quarti) ------------------------------------------------
    "rock_54": {
        # 5/4 diviso 3+2: cassa sul 1 e sul 4, rullante sul 3 e sul 5.
        "meter": "5/4",
        "main": _pattern({
            0: [("kick", 100), ("hihat", 80)], 2: [("hihat", 60)], 4: [("hihat", 70)], 6: [("kick", 80), ("hihat", 60)],
            8: [("snare", 100), ("hihat", 80)], 10: [("hihat", 60)], 12: [("kick", 100), ("hihat", 80)],
            14: [("hihat", 60)], 16: [("snare", 100), ("hihat", 80)], 18: [("hihat", 60)],
        }, 20),
        "fill": _pattern({
            0: [("kick", 100), ("hihat", 80)], 4: [("hihat", 70)], 8: [("snare", 100)], 12: [("kick", 100)],
            14: [("snare", 90)], 16: [("tom1", 100)], 17: [("tom1", 100)], 18: [("tom2", 105)], 19: [("floor", 110)],
        }, 20),
    },
    "jazz_54": {
        # 5/4 jazz (alla "Take Five"): ride swing, pedale del charleston sul
        # 2 e sul 4, rullante di commento sul 4.
        "meter": "5/4", "grid": TRIPLET_GRID,
        "main": _triplet_pattern({
            0: [("ride", 80), ("kick", 55)], 3: [("ride", 70), ("hihat_pedal", 65)], 5: [("ride", 55)],
            6: [("ride", 75)], 9: [("ride", 70), ("hihat_pedal", 65), ("rimshot", 60)], 11: [("ride", 55)],
            12: [("ride", 75)],
        }, 15),
        "fill": _triplet_pattern({
            0: [("ride", 80)], 3: [("hihat_pedal", 65)], 6: [("ride", 75)], 9: [("snare", 75)],
            10: [("snare", 80)], 11: [("snare", 85)], 12: [("tom1", 90)], 13: [("tom2", 95)], 14: [("snare", 100)],
        }, 15),
    },

    # ---- 7/8 (sette ottavi) -------------------------------------------------
    "rock_78": {
        # 7/8 diviso 2+2+3: cassa all'inizio dei gruppi da 2, rullante sulla
        # seconda meta' del primo gruppo e sul gruppo da 3.
        "meter": "7/8", "grid": "8:", "pulse": 1,
        "main": _pattern({
            0: [("kick", 100), ("hihat", 80)], 1: [("hihat", 55)], 2: [("snare", 100), ("hihat", 75)],
            3: [("hihat", 55)], 4: [("kick", 95), ("hihat", 80)], 5: [("hihat", 55)], 6: [("snare", 100), ("hihat", 75)],
        }, 7),
        "fill": _pattern({
            0: [("kick", 100)], 2: [("snare", 100)], 3: [("tom1", 95)], 4: [("tom1", 100)],
            5: [("tom2", 100)], 6: [("snare", 110)],
        }, 7),
    },
    "balkan_78": {
        # 7/8 balcanico diviso 3+2+2: cassa sul primo gruppo, rullante sugli altri due.
        "meter": "7/8", "grid": "8:", "pulse": 1,
        "main": _pattern({
            0: [("kick", 100), ("hihat", 80)], 1: [("hihat", 55)], 2: [("hihat", 60)],
            3: [("snare", 95), ("hihat", 75)], 4: [("hihat", 55)], 5: [("snare", 90), ("hihat", 75)],
            6: [("kick", 80), ("hihat", 55)],
        }, 7),
        "fill": _pattern({
            0: [("kick", 100)], 1: [("snare", 80)], 2: [("snare", 85)], 3: [("tom1", 95)],
            4: [("tom1", 95)], 5: [("tom2", 100)], 6: [("snare", 110)],
        }, 7),
    },
})

# Giri alternativi dello stesso stile (con la variabilita' il batterista
# cambia giro all'inizio di un gruppo di battute, vedi generate_drum_pattern).
DRUM_ALTS: Dict[str, List[list]] = {
    "rock": [
        _pattern({0: [("kick", 105), ("hihat", 70)], 2: [("hihat", 70)], 4: [("snare", 100), ("hihat", 70)],
                  6: [("hihat", 70)], 8: [("kick", 105), ("hihat", 70)], 10: [("kick", 90), ("hihat", 70)],
                  12: [("snare", 100), ("hihat", 70)], 14: [("hihat_open", 75)]}),
        _pattern({0: [("kick", 105), ("ride", 80)], 2: [("ride", 65)], 4: [("snare", 100), ("ride", 80)],
                  6: [("ride", 65)], 7: [("kick", 85)], 8: [("kick", 100), ("ride", 80)], 10: [("ride", 65)],
                  12: [("snare", 100), ("ride", 80)], 14: [("ride", 65)]}),
    ],
    "funk": [
        _pattern({0: [("kick", 105), ("hihat", 80)], 2: [("hihat", 65)], 4: [("snare", 100), ("hihat", 80)],
                  5: [("kick", 85)], 6: [("hihat", 65)], 7: [("snare", 40)], 8: [("hihat", 80)],
                  10: [("kick", 90), ("hihat", 65)], 11: [("kick", 80)], 12: [("snare", 100), ("hihat", 80)],
                  14: [("hihat", 65)], 15: [("snare", 40)]}),
    ],
    "disco": [
        _pattern({0: [("kick", 105), ("hihat", 70)], 2: [("hihat_open", 75)], 4: [("kick", 100), ("snare", 100)],
                  6: [("hihat_open", 75)], 8: [("kick", 105), ("hihat", 70)], 10: [("hihat_open", 75)],
                  12: [("kick", 100), ("snare", 100), ("clap", 90)], 14: [("hihat_open", 75)]}),
    ],
    "punk": [
        _pattern({0: [("kick", 100), ("hihat", 100)], 2: [("snare", 95), ("hihat", 85)],
                  4: [("kick", 100), ("hihat", 100)], 6: [("snare", 95), ("hihat", 85)],
                  8: [("kick", 100), ("hihat", 100)], 10: [("snare", 95), ("hihat", 85)],
                  12: [("kick", 100), ("hihat", 100)], 14: [("snare", 100), ("hihat", 85)]}),
    ],
    "soul": [
        _pattern({0: [("kick", 92), ("hihat", 80), ("tambourine", 90)], 2: [("hihat", 55), ("tambourine", 60)],
                  4: [("snare", 102), ("clap", 70), ("hihat", 80), ("tambourine", 100)], 6: [("hihat", 55), ("tambourine", 70)], 7: [("kick", 80)],
                  8: [("kick", 92), ("hihat", 80), ("tambourine", 90)], 10: [("hihat", 55), ("tambourine", 60)], 11: [("snare", 45)],
                  12: [("snare", 102), ("clap", 70), ("hihat", 80), ("tambourine", 100)], 14: [("hihat", 55), ("tambourine", 60)], 15: [("kick", 75)]}),
    ],
    "rocknroll": [
        _pattern({0: [("kick", 90), ("ride", 90)], 2: [("ride", 65)], 3: [("kick", 75)],
                  4: [("snare", 100), ("ride", 100)], 6: [("ride", 65)], 8: [("kick", 90), ("ride", 90)],
                  10: [("ride", 65)], 11: [("kick", 80)], 12: [("snare", 100), ("ride", 100)], 14: [("ride", 65)]}),
    ],
    "reggae": [
        # "Steppers": cassa su ogni quarto, rullante di bordo sul 3.
        _pattern({0: [("kick", 95), ("hihat", 65)], 2: [("hihat", 65)], 4: [("kick", 95), ("hihat", 65)],
                  6: [("hihat", 65)], 8: [("kick", 100), ("rimshot", 90)], 10: [("hihat", 65)],
                  12: [("kick", 95), ("hihat", 65)], 14: [("hihat", 65)]}),
    ],
    "shuffle": [
        _triplet_pattern({0: [("kick", 95), ("ride", 95)], 2: [("ride", 60)], 3: [("snare", 100), ("ride", 100)],
                          5: [("ride", 60), ("kick", 75)], 6: [("kick", 90), ("ride", 90)], 8: [("ride", 60)],
                          9: [("snare", 100), ("ride", 100)], 11: [("ride", 60)]}),
    ],
    "swing": [
        _triplet_pattern({0: [("ride", 80), ("kick", 50)], 3: [("ride", 70), ("hihat_pedal", 70)],
                          5: [("ride", 55), ("snare", 45)], 6: [("ride", 75)],
                          9: [("ride", 70), ("hihat_pedal", 70)], 11: [("ride", 55), ("kick", 55)]}),
    ],
    "hiphop": [
        _pattern({0: [("kick", 105), ("hihat", 75)], 2: [("hihat", 60)], 3: [("kick", 85)],
                  4: [("snare", 105), ("hihat", 75)], 6: [("hihat", 60)], 8: [("hihat", 75)], 9: [("kick", 90)],
                  10: [("kick", 95), ("hihat", 60)], 12: [("snare", 105), ("hihat", 75)], 14: [("hihat", 60)],
                  15: [("kick", 80)]}),
    ],
    "metal": [
        _pattern({i: ([("kick", 95)] if i % 2 == 0 else []) + ([("crash", 95)] if i == 0 else
                                                              [("ride", 85)] if i % 4 == 0 else [])
                  + ([("snare", 115)] if i in (4, 12) else []) for i in range(16)}),
    ],
    "halftime": [
        _pattern({0: [("kick", 105), ("hihat", 75)], 2: [("hihat", 60)], 4: [("hihat", 70)], 6: [("hihat_open", 70)],
                  8: [("snare", 110), ("clap", 110)], 10: [("hihat", 60)], 11: [("kick", 85)],
                  12: [("hihat", 70)], 14: [("hihat", 60)]}),
        _pattern({0: [("kick", 100), ("ride", 75)], 4: [("ride", 65)], 8: [("snare", 105), ("ride", 75)],
                  10: [("kick", 85)], 12: [("ride", 65)], 14: [("ride", 60)]}),
    ],
    "country": [
        _pattern({0: [("kick", 95), ("hihat", 70)], 2: [("hihat", 55)], 4: [("snare", 100), ("hihat", 70)],
                  6: [("hihat", 55)], 8: [("kick", 95), ("hihat", 70)], 10: [("hihat", 55)],
                  12: [("snare", 100), ("hihat", 70)], 14: [("hihat", 55)]}),
        _pattern({0: [("kick", 95), ("hihat", 70)], 2: [("hihat", 55)], 4: [("rimshot", 85), ("hihat", 70)],
                  6: [("hihat", 55)], 8: [("kick", 95), ("hihat", 70)], 10: [("hihat", 55)],
                  12: [("rimshot", 85), ("hihat", 70)], 14: [("hihat", 55)]}),
    ],
    "samba": [
        _pattern({0: [("kick", 80), ("hihat", 70)], 1: [("hihat", 45)], 2: [("hihat", 55)], 3: [("rimshot", 75), ("hihat", 45)],
                  4: [("kick", 100), ("hihat", 70)], 5: [("hihat", 45)], 6: [("hihat", 55)], 7: [("rimshot", 75), ("hihat", 45)],
                  8: [("kick", 80), ("hihat", 70)], 9: [("hihat", 45)], 10: [("rimshot", 80), ("hihat", 55)], 11: [("hihat", 45)],
                  12: [("kick", 100), ("hihat", 70)], 13: [("rimshot", 75), ("hihat", 45)], 14: [("hihat", 55)], 15: [("hihat", 45)]}),
    ],
    "bossa": [
        _pattern({0: [("kick", 70), ("hihat", 70)], 2: [("hihat", 50)], 4: [("rimshot", 70), ("hihat", 55)],
                  6: [("kick", 65), ("hihat", 65)], 8: [("kick", 75), ("hihat", 75)], 10: [("hihat", 60)],
                  12: [("rimshot", 65), ("hihat", 60)], 14: [("kick", 65), ("hihat", 65)]}),
    ],
    "cha_cha": [
        _pattern({0: [("kick", 95), ("cowbell", 90), ("guiro_long", 72)], 4: [("cowbell", 75), ("conga_mute", 76), ("guiro_short", 60)],
                  6: [("guiro_short", 56)], 8: [("kick", 90), ("cowbell", 85), ("guiro_long", 68)], 10: [("conga_mute", 60)],
                  12: [("cowbell", 75), ("conga_open", 88), ("guiro_short", 60)],
                  14: [("timbale_hi", 74), ("conga_open", 92), ("guiro_short", 58)]}),
    ],
    "rock_54": [
        _pattern({0: [("kick", 100), ("ride", 85)], 2: [("ride", 60)], 4: [("kick", 85), ("ride", 70)],
                  6: [("ride", 60)], 8: [("snare", 100), ("ride", 85)], 10: [("ride", 60)],
                  12: [("kick", 100), ("ride", 85)], 14: [("kick", 80), ("ride", 60)],
                  16: [("snare", 100), ("ride", 85)], 18: [("ride", 60)]}, 20),
    ],
}

# Code di fill generiche per la seconda meta' (o l'ultimo quarto) di una
# battuta in 4/4, da unire all'inizio del giro dello stile: danno a ogni
# stile a sedicesimi o a terzine piu' fill fra cui scegliere.
_GENERIC_FILL_TAILS_16 = [
    {8: [("snare", 70)], 9: [("snare", 75)], 10: [("snare", 80)], 11: [("snare", 85)],
     12: [("snare", 90)], 13: [("snare", 95)], 14: [("snare", 100)], 15: [("snare", 110)]},
    {8: [("tom1", 95)], 10: [("tom1", 95)], 12: [("tom2", 100)], 14: [("floor", 105)], 15: [("floor", 105)]},
    {8: [("kick", 100)], 10: [("snare", 95)], 11: [("snare", 90)], 12: [("kick", 100)],
     14: [("snare", 100)], 15: [("snare", 105)]},
    {12: [("tom1", 100)], 13: [("tom1", 100)], 14: [("tom2", 105)], 15: [("floor", 110)]},
]
_GENERIC_FILL_TAILS_T12 = [
    {6: [("snare", 75)], 7: [("snare", 80)], 8: [("snare", 85)], 9: [("tom1", 95)],
     10: [("tom2", 100)], 11: [("floor", 105)]},
    {9: [("snare", 90)], 10: [("snare", 95)], 11: [("snare", 105)]},
]


def _drum_spec(style: str) -> dict:
    """La specifica dello stile: uno di DRUM_STYLES o uno stile personale
    'user:<nome>' (vedi core.user_styles). ValueError se non esiste."""
    spec = DRUM_STYLES.get(style) or user_styles.get_user_style("drums", style)
    if spec is None:
        raise ValueError(tr("Stile di batteria sconosciuto: '{style}' (validi: {0})", ', '.join(DRUM_STYLES), style=style))
    return spec


def _generic_fill(main: List[Optional[list]], per_pulse: int) -> List[Optional[list]]:
    """Fill per uno stile che non ne ha uno suo (stili personali): il giro,
    poi rullante su ogni unita' dell'ultima pulsazione, sempre piu' forte."""
    start = max(0, len(main) - per_pulse)
    tail = [[("snare", min(127, 80 + 8 * k))] for k in range(len(main) - start)]
    return list(main[:start]) + tail


def _style_fills(style: str) -> List[list]:
    """Il fill dello stile piu', per gli stili in 4/4 a sedicesimi o a
    terzine, i fill generici costruiti sul suo giro."""
    spec = _drum_spec(style)
    main = spec["main"]
    fills = [spec.get("fill") or _generic_fill(main, _slots_per_pulse(style, spec.get("grid", DEFAULT_GRID)))]
    if spec.get("meter", "4/4") == "4/4":
        grid = spec.get("grid", DEFAULT_GRID)
        tails = (_GENERIC_FILL_TAILS_16 if grid == DEFAULT_GRID and len(main) == 16
                 else _GENERIC_FILL_TAILS_T12 if grid == TRIPLET_GRID and len(main) == 12 else [])
        for tail in tails:
            start = min(tail)
            fills.append(list(main[:start]) + [tail.get(i) for i in range(start, len(main))])
    return fills


def drum_styles_for_meter(meter: str) -> List[str]:
    """Stili di DRUM_STYLES scritti per la metrica 'meter' (es. '3/4'),
    nell'ordine in cui sono definiti; [] se nessuno la supporta."""
    meter = _normalize_meter(meter)
    return [name for name, spec in DRUM_STYLES.items() if spec.get("meter", "4/4") == meter]


# Strumenti "di tempo" (charleston/ride/tamburello): un colpo isolato fuori dai
# battiti principali puo' saltare senza cambiare il groove.
_TIMEKEEPERS = ("hihat", "ride", "tambourine")

# Dove, per ogni stile, la variabilita' puo' aggiungere (solo su slot vuoti)
# una cassa in piu' ('extra_kick') o un rullante fantasma a volume basso
# ('ghost'). Uno stile senza voce qui (reggae, bossa, disco...) non riceve
# note aggiunte: il suo groove e' definito dai pochi colpi che ha; restano
# le variazioni di velocity, i colpi di tempo saltati e i fill alternativi.
DRUM_VARIATION: Dict[str, Dict[str, list]] = {
    "rock": {"extra_kick": [3, 7, 10, 11, 14]},
    "funk": {"extra_kick": [1, 5, 9, 11, 13], "ghost": [1, 5, 9, 11, 13]},
    "disco": {"ghost": [7, 15]},
    "punk": {"extra_kick": [3, 7, 11, 14]},
    "soul": {"extra_kick": [3, 10, 14], "ghost": [3, 7, 11, 15]},
    "rocknroll": {"extra_kick": [3, 7, 11, 14], "ghost": [3, 7, 15]},
    "shuffle": {"extra_kick": [10], "ghost": [4, 7]},
    "swing": {"extra_kick": [7], "ghost": [4, 7, 10]},
    "waltz": {"ghost": [3, 7, 11]},
    "ballad_68": {"extra_kick": [5], "ghost": [2, 5]},
    "blues_128": {"extra_kick": [5, 11], "ghost": [2, 5, 11]},
    "slow_rock_128": {"extra_kick": [5, 11], "ghost": [8]},
    "hiphop": {"extra_kick": [3, 9, 15], "ghost": [7, 11, 15]},
    "halftime": {"extra_kick": [3, 14], "ghost": [4, 13]},
    "country": {"extra_kick": [6, 14]},
    "march": {"ghost": [2, 10]},
    "ska": {"extra_kick": [11], "ghost": [7, 15]},
    "polka": {"ghost": [6, 14]},
    "mazurka": {"ghost": [6]},
    "rock_54": {"extra_kick": [3, 10, 18], "ghost": [7, 15]},
    "rock_78": {"extra_kick": [5], "ghost": [3]},
    "balkan_78": {"extra_kick": [4], "ghost": [2]},
}


def _slots_per_pulse(style: str, grid: str) -> int:
    """Slot per pulsazione "sentita" dello stile: un quarto in 4/4 e 3/4
    (4 sedicesimi o 3 terzine), un quarto puntato in 6/8 e 12/8 (3 ottavi,
    vedi la chiave 'pulse' di DRUM_STYLES)."""
    spec = DRUM_STYLES.get(style) or user_styles.get_user_style("drums", style) or {}
    pulse = spec.get("pulse")
    if pulse:
        return pulse
    return 3 if grid == TRIPLET_GRID else 4


def _vary_drum_bar(bar: List[Optional[list]], style: str, grid: str,
                   amount: Variability, rng: random.Random, allow_additions: bool) -> List[Optional[list]]:
    """Copia di una battuta con la variazione applicata: colpi di tempo
    isolati che saltano, cassa extra e rullanti fantasma sugli slot VUOTI
    (mai sopra un colpo del disegno: solo se 'allow_additions', cioe' non nei
    fill) e piccole variazioni di velocity sugli slot rimasti."""
    out = [list(h) if h else None for h in bar]
    per_beat = _slots_per_pulse(style, grid)
    if allow_additions:
        for i, hits in enumerate(bar):
            if (hits and len(hits) == 1 and hits[0][0] in _TIMEKEEPERS
                    and i % per_beat != 0 and rng.random() < 0.10 * amount.rhythm):
                out[i] = None
        spec = DRUM_VARIATION.get(style, {})
        for i in spec.get("extra_kick", ()):
            if bar[i] is None and rng.random() < 0.35 * amount.rhythm:
                out[i] = [("kick", rng.randint(80, 100))]
        for i in spec.get("ghost", ()):
            if bar[i] is None and out[i] is None and rng.random() < 0.30 * amount.notes:
                out[i] = [("snare", rng.randint(30, 48))]
    jitter = round(12 * amount.dynamics)
    if jitter:
        for i, hits in enumerate(out):
            if hits:
                delta = rng.randint(-jitter, jitter)
                out[i] = [(name, max(1, min(127, vel + delta))) for name, vel in hits]
    return out


def _vary_fill(main: List[Optional[list]], fill: List[Optional[list]],
               variability: float, rng: random.Random) -> List[Optional[list]]:
    """Il fill completo, oppure (piu' spesso al crescere della variabilita') un
    fill a meta' battuta o sull'ultimo beat: il giro base prosegue e poi il
    fill lo interrompe."""
    kind = rng.choices(["full", "half", "last"], weights=[1.0, variability, variability])[0]
    if kind == "full":
        return list(fill)
    cut = len(main) // 2 if kind == "half" else (len(main) * 3) // 4
    return list(main[:cut]) + list(fill[cut:])


# Intensita' della parte (sezione "C" della proposta: struttura del brano):
# 'light' (strofa tranquilla, intro), 'normal', 'full' (ritornello),
# 'build' (in crescendo: leggera, normale, piena per terzi del brano).
INTENSITIES = ("light", "normal", "full", "build")


def _intensity_at(intensity: str, bar_idx: int, bars: int) -> str:
    if intensity != "build":
        return intensity
    third = bar_idx * 3 // max(1, bars)
    return ("light", "normal", "full")[min(2, third)]


_KEEP_HAT_STYLES = ("hiphop",)


def _apply_drum_intensity(bar: List[Optional[list]], style: str, grid: str, level: str,
                          keep_hat: bool = False) -> List[Optional[list]]:
    """'light': via i colpi di tempo in levare e le note fantasma, tutto un po'
    piu' piano; 'full': charleston chiuso -> ride, tutto un po' piu' forte."""
    if level == "normal":
        return bar
    per_beat = _slots_per_pulse(style, grid)
    out = []
    for i, hits in enumerate(bar):
        if not hits:
            out.append(None)
            continue
        new = []
        for name, vel in hits:
            if level == "light":
                if name in _TIMEKEEPERS and i % per_beat != 0:
                    continue
                if name == "snare" and vel < 50:
                    continue
                new.append((name, max(1, vel - 18)))
            else:
                # (l'hip hop tiene il charleston: il ride nel boom bap non si usa, la spinta la danno cassa e rullante)
                new.append(("ride" if name == "hihat" and style not in _KEEP_HAT_STYLES and not keep_hat else name,
                            min(127, vel + 10)))
        # niente doppioni (es. charleston diventato ride accanto a un ride)
        seen, unique = set(), []
        for name, vel in new:
            if name not in seen:
                seen.add(name)
                unique.append((name, vel))
        out.append(unique or None)
    return out


def _ending_bar(length: int) -> List[Optional[list]]:
    """Chiusura: colpo finale di piatto e cassa sul primo tempo, poi silenzio."""
    return [[("crash", 110), ("kick", 110)]] + [None] * (length - 1)


# Peso del groove (vedi generate_drum_pattern, kick_accents) da cui un
# accento della ripresa porta la cassa.
KICK_ACCENT = 0.6
KICK_ACCENT_VELOCITY = 100


def _kick_on_accents(bar: List[Optional[list]], grid: str, accents: List[float]) -> List[Optional[list]]:
    """La cassa anche sugli accenti forti della ripresa (un peso per
    sedicesimo), dove la griglia dello stile ha uno slot e non c'e' gia' il
    rullante (il backbeat resta com'e')."""
    m = re.match(r"(\d+)(T?):", grid)
    if not m:
        return bar
    slot_quarters = 4.0 / int(m.group(1)) * (2.0 / 3.0 if m.group(2) else 1.0)
    bar = list(bar)
    for i, weight in enumerate(accents):
        if weight < KICK_ACCENT:
            continue
        pos = (i / 4.0) / slot_quarters
        j = int(round(pos))
        if abs(pos - j) > 0.01 or not 0 <= j < len(bar):
            continue
        hits = bar[j] or []
        names = {name for name, _vel in hits}
        if "kick" in names or "snare" in names:
            continue
        bar[j] = hits + [("kick", KICK_ACCENT_VELOCITY)]
    return bar


def _with_crash(bar: List[Optional[list]]) -> List[Optional[list]]:
    bar = list(bar)
    existing = bar[0] or []
    if not any(name == "crash" for name, _ in existing):
        bar[0] = existing + [("crash", 100)]
    return bar


def generate_drum_pattern(style: str, bars: int, fill_every: int = 4,
                          variability=0.0, seed: Optional[int] = None,
                          intensity: str = "normal", phrase_fills: bool = False,
                          ending: bool = False, kick_accents: Optional[List[float]] = None,
                          section_fill_bars=(), crash_first: bool = False, keep_hat: bool = False) -> str:
    """Genera 'bars' battute di batteria nello stile scelto (vedi
    DRUM_STYLES), ripetendo il giro base e sostituendolo ogni 'fill_every'
    battute con un fill (0 o un numero <=0 disabilita i fill: solo il giro
    base ripetuto). Aggiunge un crash all'inizio della battuta subito dopo
    ogni fill, per il classico "rientro" accentato. Solleva ValueError se lo
    stile non e' tra DRUM_STYLES, 'bars' non e' positivo o l'intensita' non
    e' fra INTENSITIES.

    'variability' (0-1, 0 = nessuna: sempre lo stesso risultato) aggiunge
    variazione, decisa dal generatore casuale inizializzato con 'seed'
    (stesso seme = stesso testo; None = seme casuale): all'inizio di ogni
    gruppo di battute il giro puo' passare a uno dei giri alternativi dello
    stile (DRUM_ALTS), i fill si scelgono fra quelli disponibili (vedi
    _style_fills) e possono essere a meta' o sull'ultimo beat, e in ogni
    battuta colpi di tempo che saltano, cassa extra e rullanti fantasma (vedi
    DRUM_VARIATION) e velocity leggermente diverse. 'variability' puo' anche
    essere una Variability, con un valore per aspetto: ritmo (giri, fill,
    colpi che saltano, cassa extra), note (rullanti fantasma) e dinamica
    (velocity). 'style' puo' essere uno stile personale 'user:<nome>' (vedi
    core.user_styles), con i suoi giri alternativi e il suo fill.

    Struttura: 'intensity' (vedi INTENSITIES) alleggerisce o riempie la
    parte ('full' passa al ride e apre ogni gruppo di battute con un crash);
    'phrase_fills' fa fill piccoli (solo l'ultimo beat) ogni 'fill_every'
    battute e completi ogni 2*'fill_every'; 'ending' chiude l'ultima battuta
    con un colpo finale.

    'kick_accents': il groove di una ripresa (core.groove, un peso 0-1 per
    sedicesimo della battuta): nelle battute senza fill la cassa va anche
    dove la ripresa ha gli accenti forti (vedi _kick_on_accents).

    'section_fill_bars': le battute (da 0) che chiudono una sezione del
    brano (vedi section_end_bars): li' c'e' sempre un fill completo, oltre
    a quelli ogni 'fill_every', e la battuta dopo rientra con il crash.

    'crash_first': la prima battuta si apre con il crash (una sezione che arriva dopo il fill di quella prima, il ritornello)."""
    spec = _drum_spec(style)
    if bars <= 0:
        raise ValueError(tr("Il numero di battute deve essere positivo"))
    if intensity not in INTENSITIES:
        raise ValueError(tr("Intensita' sconosciuta: '{intensity}' (valide: {0})", ', '.join(INTENSITIES), intensity=intensity))

    main = spec["main"]
    grid = spec.get("grid", DEFAULT_GRID)
    amount = _variability(variability)
    rng = random.Random(seed)
    grooves = [main] + (spec.get("alts") or DRUM_ALTS.get(style, []))
    fills = _style_fills(style)
    block = fill_every if fill_every > 0 else 4
    section_ends = {b for b in section_fill_bars if 0 <= b < bars}

    def fill_at(idx: int) -> bool:
        return idx in section_ends or (fill_every > 0 and (idx + 1) % fill_every == 0 and idx != bars - 1)

    slots: List[Optional[list]] = []
    groove = main
    for bar_idx in range(bars):
        level = _intensity_at(intensity, bar_idx, bars)
        is_last = bar_idx == bars - 1
        if bar_idx > 0 and bar_idx % block == 0 and amount.rhythm > 0 and len(grooves) > 1:
            groove = rng.choices(grooves, weights=[1.0] + [amount.rhythm] * (len(grooves) - 1))[0]
        is_fill_bar = fill_at(bar_idx)
        if ending and is_last and bars > 1:
            slots.extend(_ending_bar(len(main)))
            continue
        if is_fill_bar:
            fill = fills[0]
            if amount.rhythm > 0 and len(fills) > 1:
                fill = rng.choices(fills, weights=[1.0] + [amount.rhythm] * (len(fills) - 1))[0]
            big = (not phrase_fills or bar_idx in section_ends
                   or (fill_every > 0 and (bar_idx + 1) % (2 * fill_every) == 0))
            if not big:
                cut = (len(groove) * 3) // 4
                bar = list(groove[:cut]) + list(fill[cut:])
            elif amount.rhythm > 0:
                bar = _vary_fill(groove, fill, amount.rhythm, rng)
            else:
                bar = list(fill)
        else:
            bar = list(groove)
        if amount.any():
            bar = _vary_drum_bar(bar, style, grid, amount, rng, allow_additions=not is_fill_bar)
        bar = _apply_drum_intensity(bar, style, grid, level, keep_hat)     # keep_hat: il charleston resta anche pieno
        if kick_accents and not is_fill_bar and not (ending and is_last):
            bar = _kick_on_accents(bar, grid, kick_accents)
        if bar_idx == 0 and crash_first:
            bar = _with_crash(bar)
        if bar_idx > 0:
            prev_was_fill = (bar_idx - 1) in section_ends or (
                fill_every > 0 and bar_idx % fill_every == 0 and bar_idx != 1)
            if prev_was_fill or (level == "full" and bar_idx % block == 0):
                bar = _with_crash(bar)
        slots.extend(bar)

    return " ".join(_slots_to_tokens(slots, grid))


# ---------------------------------------------------------------------------
# Basso
# ---------------------------------------------------------------------------

class ChordSpan(NamedTuple):
    start_beat: float
    duration_beats: float
    root_pc: int
    has_fifth: bool
    # Intervallo (in semitoni sopra la fondamentale) della terza (3 minore, 4
    # maggiore; None se l'accordo non ne ha, es. sus4 o quinta vuota) e della
    # settima (10 o 11; None se assente): servono agli stili che camminano
    # sui gradi dell'accordo (walking, blues) per non suonare una terza
    # maggiore su un accordo minore. Il default 4/None e' quello di una
    # triade maggiore.
    third: Optional[int] = 4
    seventh: Optional[int] = None
    # La nota di basso di un accordo rivoltato (C/E: 4): il basso suona questa al posto della fondamentale. None = la fondamentale.
    bass_pc: Optional[int] = None


def _third_and_seventh(intervals) -> Tuple[Optional[int], Optional[int]]:
    ivs = set(intervals)
    third = 3 if 3 in ivs else 4 if 4 in ivs else None
    seventh = 10 if 10 in ivs else 11 if 11 in ivs else None
    return third, seventh


def _chord_span_from_block(ev) -> Optional[ChordSpan]:
    """Accordo di un blocco esplicito [c*4 e*4 g*4] (cosi' l'import MIDI e le
    tracce scritte a mano rappresentano gli accordi senza un simbolo):
    riconosciuto come qualita' nota, altrimenti la fondamentale e' la nota
    piu' bassa. None se il blocco ha meno di due note intonate."""
    midi_notes = sorted(pitch_to_midi(it["letter"], it["octave"])
                        for it in ev.items or [] if it.get("kind") == "note")
    if len({n % 12 for n in midi_notes}) < 2:
        return None
    lowest_pc = midi_notes[0] % 12
    relative = {(n - midi_notes[0]) % 12 for n in midi_notes}
    # Un basso segue la nota piu' bassa: se le note formano una qualita' nota
    # a partire da essa (stato fondamentale) e' quella la fondamentale. Serve
    # a distinguere gli accordi che hanno le stesse note (La-Do-Mi-Sol e'
    # Am7, non C6); solo se non c'e' si ricade sul riconoscitore, che
    # gestisce i rivolti (es. Mi-Sol-Do = C/E).
    root_position = next((q for q, ivs in CHORD_QUALITIES.items() if set(ivs) == relative), None)
    if root_position is not None:
        root_pc, intervals = lowest_pc, CHORD_QUALITIES[root_position]
    else:
        recognized = recognize_chord(midi_notes)
        if recognized is not None:
            root_pc, quality, _octave = recognized
            intervals = CHORD_QUALITIES[quality]
        else:
            root_pc, intervals = lowest_pc, relative
    third, seventh = _third_and_seventh(intervals)
    return ChordSpan(start_beat=ev.start, duration_beats=ev.duration, root_pc=root_pc,
                     has_fifth=7 in intervals, third=third, seventh=seventh)


def _pc_of_name(name) -> Optional[int]:
    """La classe di altezza di un nome di nota (E, F#, Bb), o None."""
    if not name:
        return None
    letter = re.match(r"^([A-Ga-g][#b]?)", str(name))
    if not letter:
        return None
    name = letter.group(1)[0].upper() + letter.group(1)[1:]
    for table in (_SHARP_ROOTS, _FLAT_ROOTS):
        if name in table:
            return table.index(name)
    return None


def extract_chords_from_track(text: str, patterns: Dict[str, Pattern],
                               default_octave: int = 4, midi_dir: Optional[str] = None) -> List[ChordSpan]:
    """Estrae la sequenza di accordi da una traccia esistente, ignorando note
    singole/percussioni/pause: e' l'armonia di riferimento su cui far
    camminare il basso (vedi generate_bass_from_chords). Conta sia un accordo
    scritto come simbolo (kind='chord', es. Cmaj7, vedi core.notation.Event)
    sia un blocco esplicito [...] di almeno due note (come li scrive l'import
    MIDI). Ritorna [] se la traccia non contiene nessuno dei due."""
    events = parse_track_text(text, patterns, default_octave=default_octave, midi_dir=midi_dir)
    spans = []
    for ev in events:
        if ev.kind == "chord":
            chord = parse_chord_symbol(ev.symbol)
            third, seventh = _third_and_seventh(chord.intervals)
            spans.append(ChordSpan(
                start_beat=ev.start, duration_beats=ev.duration,
                root_pc=chord.root_pc, has_fifth=7 in chord.intervals,
                third=third, seventh=seventh, bass_pc=_pc_of_name(ev.bass),
            ))
        elif ev.kind == "block":
            span = _chord_span_from_block(ev)
            if span is not None:
                spans.append(span)
    return spans


BASS_STYLES = ("root", "root_fifth", "walking", "pedal", "two_feel", "octaves", "blues", "polka",
               "eighths", "reggae", "bossa", "shuffle", "waltz", "tumbao", "boogie", "funk16", "walk_up", "motown",
               "riff8")


def _note_token(pc: int, octave: int) -> str:
    return f"{pc_to_letter(pc)}*{octave}"


def _beats_in_span(span: ChordSpan) -> List[float]:
    """Istanti (in beat, relativi all'inizio dell'accordo) su cui il basso
    attacca una nuova nota per quell'accordo: uno per ogni quarto intero
    contenuto nella durata dell'accordo (l'eventuale resto viene coperto
    tenendo l'ultima nota)."""
    beats = []
    b = 0.0
    while b < span.duration_beats - 1e-6:
        beats.append(b)
        b += 1.0
    return beats or [0.0]


def _bass_notes_for_span(span: ChordSpan, style: str, octave: int, variant: bool,
                          next_root_pc: Optional[int]) -> List[Tuple[int, int]]:
    """(classe di altezza, scarto d'ottava rispetto a 'octave') per ogni
    attacco (vedi _beats_in_span) di un accordo, nello stile scelto.
    'variant' alterna un trattamento leggermente diverso ogni
    variation_every accordi (vedi generate_bass_from_chords), per evitare la
    ripetizione meccanica dello stesso disegno per tutto il brano."""
    root = span.bass_pc if span.bass_pc is not None else span.root_pc          # accordo rivoltato: il basso suona la sua nota di basso
    fifth = (span.root_pc + 7) % 12 if span.has_fifth else root
    n_beats = len(_beats_in_span(span))

    if style == "root":
        if not variant or n_beats < 2:
            return [(root, 0)] * n_beats
        # variante: salto d'ottava alternato invece della nota ripetuta ferma
        return [(root, 0 if i % 2 == 0 else 1) for i in range(n_beats)]

    if style == "root_fifth":
        base = [(root, 0), (fifth, 0), (root, 0), (fifth, 0)]
        if variant:
            base = [(root, 0), (root, 1), (fifth, 0), (fifth, 0)]
        return [base[i % 4] for i in range(n_beats)]

    if style == "walking":
        # Un quarto per battito, una battuta alla volta: sul primo tempo una nota dell'accordo (la fondamentale; nella
        # battuta dopo, sullo stesso accordo, la terza), poi le note dell'accordo che salgono, e sull'ultimo tempo la nota
        # di avvicinamento cromatico a quella che viene (un semitono sotto, nella variante sopra). Prima, su un accordo di
        # due battute, la seconda era la fondamentale ripetuta quattro volte.
        third = (span.root_pc + span.third) % 12 if span.third is not None else fifth
        seventh = (span.root_pc + span.seventh) % 12 if span.seventh is not None else (span.root_pc + 9) % 12
        tones = [root, third, fifth, seventh]
        notes = []
        n_bars = max(1, (n_beats + 3) // 4)
        for k in range(n_bars):
            beats = min(4, n_beats - 4 * k)
            last = k == n_bars - 1
            start = tones[0] if k % 2 == 0 else tones[1]
            target_pc = (next_root_pc if next_root_pc is not None else root) if last else (tones[1] if k % 2 == 0 else root)
            approach = (target_pc + (1 if variant else -1)) % 12
            # la variante sale per terza e settima (a, c, g su Am7), quella di sempre per terza e quinta
            line = ([start, tones[1], tones[3]] if variant and start == root
                    else [start] + [tones[(tones.index(start) + i) % 4] for i in range(1, 3)])
            bar = line[:max(1, beats - 1)] + ([approach] if beats >= 2 else [])
            notes += [(pc, 0) for pc in bar[:beats]]
        return notes[:n_beats]

    raise ValueError(tr("Stile di basso sconosciuto: '{style}' (validi: {0})", ', '.join(BASS_STYLES), style=style))


def _expand_chords_to_cover(chords: List[ChordSpan], min_total_beats: float) -> List[ChordSpan]:
    """Ripete ciclicamente 'chords' (stessa progressione, non un trattamento
    diverso) finche' la durata totale non raggiunge almeno 'min_total_beats':
    usato per far seguire al basso l'intera estensione del brano anche
    quando la traccia di accordi sorgente e' piu' corta delle altre tracce
    gia' scritte nel progetto (vedi generate_bass_from_chords/
    tracks_duration_beats); l'ultima ripetizione si tronca a min_total_beats.
    Nessun effetto (ritorna 'chords' invariata) se gia' abbastanza lunga o
    se min_total_beats non e' positivo."""
    if not chords or min_total_beats <= 0:
        return chords
    last_end = chords[-1].start_beat + chords[-1].duration_beats
    period = last_end - chords[0].start_beat
    if period <= 1e-6:
        return chords
    expanded = list(chords)
    rep = 1
    while last_end + (rep - 1) * period < min_total_beats - 1e-6:
        offset = rep * period
        expanded.extend(
            span._replace(start_beat=span.start_beat + offset) for span in chords
        )
        rep += 1
    # l'ultima ripetizione si ferma a 'min_total_beats': ripetere tutta la
    # progressione andava oltre (una traccia audio di 32 beat con accordi
    # riconosciuti fino al 28 dava un basso di 56)
    if rep > 1:
        end = min_total_beats
        expanded = [span if span.start_beat + span.duration_beats <= end + 1e-6
                    else span._replace(duration_beats=end - span.start_beat)
                    for span in expanded if span.start_beat < end - 1e-6]
    return expanded


# Stili "a disegno": ogni stile dichiara la griglia (un attacco al massimo per
# unita') e il disegno di UNA battuta di 4 beat come [(posizione in beat,
# ruolo), ...]; il disegno si ripete battuta per battuta sulla durata
# dell'accordo (troncato dove l'accordo finisce). Ruoli: root, root_hi
# (ottava sopra), fifth, third, sixth, flat7, seventh, approach (mezzo tono
# sotto la fondamentale dell'accordo successivo; solo nell'ultima battuta
# dell'accordo, altrove diventa root) e rest (pausa). Gli stili 'root',
# 'root_fifth' e 'walking' restano gestiti da _bass_notes_for_span.
# 'variant' e' il disegno alternativo usato ogni variation_every accordi.
_T = 1.0 / 3.0  # una terzina di ottavo, in beat (griglia 8T:)

BASS_PATTERNS: Dict[str, dict] = {
    # Una sola nota lunga per accordo: ballate.
    "pedal": {"grid": "4:", "tile": False, "bar": [(0.0, "root")], "variant": None},
    # "Two-feel": fondamentale sul 1, quinta sul 3 (jazz lento, country).
    "two_feel": {"grid": "4:", "bar": [(0.0, "root"), (2.0, "fifth")],
                 "variant": [(0.0, "root"), (2.0, "fifth"), (3.0, "approach")]},
    # Fondamentale e ottava alternate (disco/funk semplice).
    "octaves": {"grid": "4:", "bar": [(0.0, "root"), (1.0, "root_hi"), (2.0, "root"), (3.0, "root_hi")],
                "variant": [(0.0, "root"), (1.0, "root_hi"), (2.0, "fifth"), (3.0, "root_hi")]},
    # Blues/boogie 1-3-5-6 (variante 1-3-5-b7), con la terza vera dell'accordo.
    "blues": {"grid": "4:", "bar": [(0.0, "root"), (1.0, "third"), (2.0, "fifth"), (3.0, "sixth")],
              "variant": [(0.0, "root"), (1.0, "third"), (2.0, "fifth"), (3.0, "flat7")]},
    # Ottavi sulla fondamentale (rock, pop, punk).
    # Il riff melodico della new wave (il basso che porta il tema): ottavi su fondamentale, quinta, ottava e terza
    "riff8": {"grid": "8:", "bar": [(0.0, "root"), (0.5, "root"), (1.0, "fifth_up"), (1.5, "root_hi"), (2.0, "third_hi"),
                                    (2.5, "root_hi"), (3.0, "fifth_up"), (3.5, "root")],
              "variant": [(0.0, "root"), (0.5, "root_hi"), (1.0, "fifth_up"), (1.5, "root_hi"), (2.0, "root"),
                          (2.5, "fifth_up"), (3.0, "third_up"), (3.5, "approach")]},
    "eighths": {"grid": "8:", "bar": [(0.5 * i, "root") for i in range(8)],
                "variant": [(0.5 * i, "root") for i in range(6)] + [(3.0, "fifth"), (3.5, "root")]},
    # Reggae: il primo tempo resta vuoto, fondamentale lunga dal 2, quinta sul
    # "e" del 3, fondamentale sul 4.
    # Polka (liscio): l'«um» staccato, la fondamentale sull'1 e la quinta sul 3; il «pa» lo fa la chitarra sul 2 e sul 4.
    "polka": {"grid": "4:", "bar": [(0.0, "root"), (1.0, "rest"), (2.0, "fifth"), (3.0, "rest")],
              "variant": [(0.0, "root"), (1.0, "rest"), (2.0, "fifth"), (3.0, "approach")]},
    "reggae": {"grid": "8:", "bar": [(0.0, "rest"), (1.0, "root"), (2.5, "fifth"), (3.0, "root")],
               "variant": [(0.0, "rest"), (1.0, "root"), (2.5, "fifth"), (3.0, "fifth")]},
    # Bossa nova: fondamentale sul 1 e sul 3, quinta sul "e" del 2 e del 4.
    "bossa": {"grid": "8:", "bar": [(0.0, "root"), (1.5, "fifth"), (2.0, "root"), (3.5, "fifth")],
              "variant": [(0.0, "root"), (1.5, "fifth"), (2.0, "root"), (3.5, "approach")]},
    # Shuffle blues a terzine: 1-3-5-6-b7-6-5-3 in ottavi "dondolanti" (lunga-breve).
    # Tumbao (cha cha, salsa, son): il primo tempo vuoto, la fondamentale sul "e" del 2 (anticipa il tempo forte che segue) e la quinta
    # sul 4, che nell'ultima battuta dell'accordo si lega al cambio.
    "tumbao": {"grid": "8:", "bar": [(0.0, "rest"), (1.5, "root"), (3.0, "fifth")],
               "variant": [(0.0, "rest"), (1.5, "root"), (3.0, "fifth"), (3.5, "approach")]},
    # Boogie (rock'n'roll, blues): 1-3-5-6-b7-6-5-3 a ottavi, da suonare in swing; la variante chiude sull'avvicinamento.
    "boogie": {"grid": "8:", "bar": [(0.0, "root"), (0.5, "third"), (1.0, "fifth"), (1.5, "sixth"),
                                     (2.0, "flat7"), (2.5, "sixth"), (3.0, "fifth"), (3.5, "third")],
               "variant": [(0.0, "root"), (0.5, "third"), (1.0, "fifth"), (1.5, "sixth"),
                           (2.0, "flat7"), (2.5, "sixth"), (3.0, "fifth"), (3.5, "approach")]},
    # Funk a sedicesimi (slap): la fondamentale sull'"uno" e subito dopo, l'ottava e la settima di passaggio in sincope; la variante
    # chiude sull'avvicinamento all'accordo che segue.
    "funk16": {"grid": "16:", "bar": [(0.0, "root"), (0.5, "rest"), (0.75, "root"), (1.0, "rest"), (1.5, "root_hi"), (1.75, "flat7"),
                                      (2.0, "root"), (2.5, "rest"), (2.75, "root"), (3.0, "rest"), (3.5, "fifth"), (3.75, "flat7")],
               "variant": [(0.0, "root"), (0.5, "rest"), (0.75, "root"), (1.0, "rest"), (1.5, "root_hi"), (1.75, "flat7"),
                           (2.0, "root"), (2.5, "rest"), (2.75, "fifth"), (3.0, "flat7"), (3.5, "fifth"), (3.75, "approach")]},
    # Country: fondamentale e quinta sui quarti (boom), con l'avvicinamento cromatico all'accordo che segue sull'ultimo quarto.
    "walk_up": {"grid": "4:", "bar": [(0.0, "root"), (1.0, "fifth"), (2.0, "root"), (3.0, "fifth")],
                "variant": [(0.0, "root"), (1.0, "fifth"), (2.0, "root"), (3.0, "approach")]},
    # Motown (soul): la fondamentale sull'uno e sul "levare" dopo, quinta e ottava in sincope, e una nota di passaggio sull'ultimo ottavo;
    # la variante chiude sull'avvicinamento all'accordo che segue.
    "motown": {"grid": "16:", "bar": [(0.0, "root"), (0.75, "root"), (1.5, "fifth"), (2.0, "root_hi"), (2.5, "fifth"), (3.0, "sixth"), (3.5, "fifth")],
               "variant": [(0.0, "root"), (0.75, "root"), (1.5, "fifth"), (2.0, "root_hi"), (2.5, "flat7"), (3.0, "fifth"), (3.5, "approach")]},
    "waltz": {"grid": "4:", "bar": [(0.0, "root"), (1.0, "rest")],
              "variant": [(0.0, "root"), (1.0, "rest"), (2.0, "fifth")]},
    "shuffle": {"grid": "8T:", "bar": [(0.0, "root"), (2 * _T, "third"), (1.0, "fifth"), (1 + 2 * _T, "sixth"),
                                       (2.0, "flat7"), (2 + 2 * _T, "sixth"), (3.0, "fifth"), (3 + 2 * _T, "third")],
                "variant": [(0.0, "root"), (2 * _T, "third"), (1.0, "fifth"), (1 + 2 * _T, "sixth"),
                            (2.0, "flat7"), (2 + 2 * _T, "sixth"), (3.0, "fifth"), (3 + 2 * _T, "approach")]},
}

# Griglia (in beat) di ciascuna dichiarazione "N:" / "NT:".
_GRID_UNIT_BEATS = {"4:": 1.0, "8:": 0.5, "8T:": _T, "16:": 0.25}
BEATS_PER_BAR = 4.0


# Note di avvicinamento alla fondamentale dell'accordo successivo (semitoni
# rispetto a quella): mezzo tono sotto (il classico cromatismo), mezzo tono
# sopra, un tono sotto (passo di scala) o la sua quinta (avvicinamento "di
# dominante"). Le ultime tre si usano come note di passaggio aggiunte dalla
# variabilita' (vedi _add_passing_note).
_APPROACH_STEPS = {"approach": -1, "approach_above": 1, "approach_step": -2, "approach_fifth": 7}


def _resolve_learned_role(role: str, span: ChordSpan) -> Tuple[int, int]:
    """Ruolo di uno stile personale (vedi core.style_learn): 'L:<grado>:<k>',
    il grado dell'accordo (root, third, fifth, sixth, flat7, seventh o
    'iN', N semitoni sopra la fondamentale) nella k-esima ottava sopra la
    fondamentale; terza, quinta e settima seguono l'accordo corrente."""
    _prefix, degree, k = role.split(":")
    if degree == "root":
        interval = 0
    elif degree == "third":
        interval = span.third if span.third is not None else 7
    elif degree == "fifth":
        interval = 7 if span.has_fifth else 0
    elif degree == "sixth":
        interval = 9
    elif degree == "flat7":
        interval = 10
    elif degree == "seventh":
        interval = span.seventh if span.seventh is not None else 10
    elif degree.startswith("i"):
        interval = int(degree[1:])
    else:
        raise ValueError(tr("Ruolo sconosciuto: '{role}'", role=role))
    absolute = span.root_pc + interval + 12 * int(k)
    return absolute % 12, absolute // 12


def _resolve_role(role, span: ChordSpan, next_root_pc: Optional[int], bass: bool = False) -> Optional[Tuple[int, int]]:
    """(classe di altezza, scarto d'ottava) per un ruolo; None per una pausa. Col basso ('bass') l'accordo rivoltato («C/E»)
    suona la sua nota di basso al posto della fondamentale (la quinta resta quella della fondamentale vera).
    Un ruolo gia' risolto (tupla) passa invariato: e' cosi' che gli stili
    storici (_bass_notes_for_span) usano lo stesso emettitore."""
    if isinstance(role, tuple):
        return role
    if role.startswith("L:next:"):
        # stile personale: nota di avvicinamento, in semitoni dalla fondamentale
        # dell'accordo successivo (nell'ottava di riferimento)
        absolute = (next_root_pc if next_root_pc is not None else span.root_pc) + int(role[7:])
        return absolute % 12, absolute // 12
    if role.startswith("L:"):
        return _resolve_learned_role(role, span)
    root = span.root_pc
    fifth = (root + 7) % 12 if span.has_fifth else root
    if role == "rest":
        return None
    if role.endswith("_hi") and role[:-3] in ("third", "fifth", "sixth", "flat7", "seventh"):
        # l'ottava sopra la nota sopra la fondamentale (l'arpeggio del preludio, l'accordo dello stride)
        pc, offset = _resolve_role(role[:-3] + "_up" if role[:-3] != "seventh" else "seventh", span, next_root_pc, bass)
        return pc, offset + 1
    if role.endswith("_up") and role[:-3] in ("third", "fifth", "sixth", "flat7"):
        # la nota sopra la fondamentale, non sotto (la quinta e la sesta della chitarra rock'n'roll: do sopra il fa, non sotto)
        pc, offset = _resolve_role(role[:-3], span, next_root_pc, bass)
        return pc, offset + (1 if pc < root else 0)
    if role == "root":
        return (span.bass_pc if bass and span.bass_pc is not None else root, 0)
    if role == "root_hi":
        return (span.bass_pc if bass and span.bass_pc is not None else root, 1)
    if role == "fifth":
        return (fifth, 0)
    if role == "third":
        return (((root + span.third) % 12) if span.third is not None else fifth, 0)
    if role == "sixth":
        return ((root + 9) % 12, 0)
    if role == "ninth":
        # la nona maggiore (sopra la fondamentale): gli accordi senza fondamentale del jazz e della fusion (terza, settima, nona)
        return ((root + 2) % 12, 1 if (root + 2) % 12 < root else 0)
    if role == "flat7":
        # la settima dell'accordo se ce l'ha (la maggiore sotto un maj7, niente si b sotto Cmaj7); su una triade la settima minore,
        # che e' il suono del boogie, del blues e del funk
        return ((root + (span.seventh if span.seventh is not None else 10)) % 12, 0)
    if role == "seventh":
        return (((root + span.seventh) % 12) if span.seventh is not None else root, 0 if span.seventh is not None else 1)
    if role in _APPROACH_STEPS:
        target = next_root_pc if next_root_pc is not None else root
        pc = (target + _APPROACH_STEPS[role]) % 12
        if role == "approach_step":
            # un tono sotto: se sfrega con l'accordo che suona ancora (do sotto la maj7, che ha il do#) si arriva per semitono
            chord = {root, fifth} | ({(root + span.third) % 12} if span.third is not None else set()) \
                | ({(root + span.seventh) % 12} if span.seventh is not None else set())
            if pc not in chord and any((pc - c) % 12 in (1, 11) for c in chord):
                pc = (target - 1) % 12
        return (pc, 0)
    raise ValueError(tr("Ruolo di basso sconosciuto: '{role}'", role=role))


def _pattern_events(pattern: dict, span: ChordSpan, variant: bool,
                    bar_beats: float = BEATS_PER_BAR, bar_for=None) -> list:
    """[(posizione in beat dall'inizio dell'accordo, ruolo), ...] di un
    accordo per uno stile di BASS_PATTERNS/MELODIC_PATTERNS, ripetendo il
    disegno ogni 'bar_beats' beat (la durata della battuta nella metrica del
    brano, vedi meter_beats): gli attacchi del disegno che cadono oltre una
    battuta piu' corta di quella per cui e' scritto vengono tralasciati.
    'bar_for' (vedi _bar_picker), se dato, sceglie battuta per battuta il
    disegno da usare (quello base o uno dei PATTERN_ALTS)."""
    base = pattern["variant"] if (variant and pattern["variant"]) else pattern["bar"]

    def fit(bar):
        return [(offset, role) for offset, role in bar if offset < bar_beats - 1e-6]

    if not pattern.get("tile", True):
        return fit(base)
    n_bars = max(1, int(-(-span.duration_beats // bar_beats)))
    events = []
    for k in range(n_bars):
        bar = fit(bar_for(k) if bar_for is not None else base)
        for offset, role in bar:
            t = k * bar_beats + offset
            if t >= span.duration_beats - 1e-6:
                continue
            if role == "approach" and k != n_bars - 1:
                role = "root"  # l'avvicinamento cromatico solo alla fine dell'accordo
            events.append((t, role))
    return events


def _legacy_events(span: ChordSpan, style: str, octave: int, variant: bool,
                   next_root_pc: Optional[int]) -> list:
    """Gli stili storici (root/root_fifth/walking): un attacco per quarto."""
    notes = _bass_notes_for_span(span, style, octave, variant, next_root_pc)
    return [(beat, note) for beat, note in zip(_beats_in_span(span), notes)]


# Probabilita' (moltiplicate per 'variability', 0-1) delle variazioni casuali
# condivise da basso e melodia/accompagnamento (vedi _vary_events e
# generate_bass_from_chords/generate_melodic_line).
_VARY_MERGE_P = 0.20    # l'attacco si unisce al precedente (nota piu' lunga)
_VARY_REST_P = 0.50     # soglia cumulativa: fra MERGE e REST l'attacco diventa pausa
_VARY_OCTAVE_P = 0.25   # solo basso: la fondamentale sale d'ottava
_VARY_VARIANT_P = 0.6   # il trattamento alternativo scatta fuori da variation_every


def _vary_events(starts: list, amount: Variability, rng: random.Random,
                 octave_jumps: bool = False) -> list:
    """Variazione degli attacchi di un accordo. Restano sempre: tutto fino al
    primo attacco che suona (compreso: la nota/accordo che dichiara
    l'armonia, anche quando il disegno si apre con una pausa, es. il basso
    reggae), le note di avvicinamento e le pause del disegno (che non vanno
    riempite allungando la nota precedente, es. funk_stab). Gli altri
    attacchi possono unirsi al precedente (nota o accordo piu' lungo),
    diventare pausa o, con 'octave_jumps' (basso: ha senso per una
    fondamentale singola, non per un accordo di piu' note), salire di
    un'ottava. Le pause consecutive vengono fuse in una sola."""
    first = next((i for i, (_, role) in enumerate(starts) if role != "rest"), len(starts) - 1)
    out = list(starts[:first + 1])
    for u, role in starts[first + 1:]:
        if role == "rest":
            if out[-1][1] != "rest":
                out.append((u, role))
            continue
        if role != "approach":
            r = rng.random()
            if r < _VARY_MERGE_P * amount.rhythm:
                continue  # unita' alla nota/accordo precedente: dura di piu'
            if r < _VARY_REST_P * amount.rhythm:
                if out[-1][1] != "rest":
                    out.append((u, "rest"))
                continue
        if octave_jumps and rng.random() < _VARY_OCTAVE_P * amount.notes:
            if role == "root":
                role = "root_hi"
            elif isinstance(role, tuple) and role[1] == 0:
                role = (role[0], 1)
        out.append((u, role))
    return out


def _quantize_starts(events: list, unit: float, total_units: int, amount: Variability,
                     rng: Optional[random.Random], octave_jumps: bool) -> list:
    """[(unita' di griglia, ruolo), ...] degli attacchi di un accordo (uno al
    massimo per unita', entro la durata), variati se ritmo o note > 0 (vedi
    _vary_events). Se il disegno inizia in levare (nessun attacco sul primo
    movimento) apre con una pausa: altrimenti la prima nota scivolerebbe
    all'indietro fino a occupare anche lo spazio prima del suo vero attacco."""
    starts = []
    for t, role in events:
        u = round(t / unit)
        if u < total_units and (not starts or u > starts[-1][0]):
            starts.append((u, role))
    if (amount.rhythm > 0 or amount.notes > 0) and rng is not None and starts:
        starts = _vary_events(starts, amount, rng, octave_jumps)
    if starts and starts[0][0] > 0:
        starts.insert(0, (0, "rest"))
    return starts


def _span_units(span: ChordSpan, unit: float) -> Tuple[int, int]:
    """(prima unita', unita' di fine) di un accordo sulla griglia 'unit',
    arrotondando le posizioni ASSOLUTE e non la durata: arrotondare la
    durata di ogni accordo separatamente accumula l'errore (es. accordi di
    1.5 beat su una griglia di quarti: 2 + 2 unita' per 3 beat), e la linea
    generata scivolerebbe fuori tempo rispetto agli accordi."""
    start_u = round(span.start_beat / unit)
    end_u = round((span.start_beat + span.duration_beats) / unit)
    return start_u, max(start_u + 1, end_u)


# Disegni alternativi (oltre a 'bar' e 'variant') di alcuni stili di basso,
# accompagnamento e riff: con la variabilita', un accordo puo' usare uno di
# questi invece del disegno base (vedi _bar_picker). Stesso formato di
# 'bar' in BASS_PATTERNS/MELODIC_PATTERNS.
_CHORD = ["root", "third", "fifth", "seventh"]    # la settima c'e' solo se l'accordo ce l'ha (_resolve_roles): maj7, m7 e 7 si sentono nei comping
PATTERN_ALTS: Dict[str, List[list]] = {
    # basso
    "two_feel": [[(0.0, "root"), (2.0, "third")], [(0.0, "root"), (2.0, "root_hi")]],
    "octaves": [[(0.0, "root"), (1.0, "root_hi"), (2.0, "root"), (3.0, "approach")],
                [(0.0, "root"), (1.0, "root_hi"), (2.0, "root_hi"), (3.0, "root")]],
    "blues": [[(0.0, "root"), (1.0, "fifth"), (2.0, "sixth"), (3.0, "fifth")],
              [(0.0, "root"), (1.0, "third"), (2.0, "fifth"), (3.0, "third")]],
    "eighths": [[(0.5 * i, "root") for i in range(6)] + [(3.0, "root_hi"), (3.5, "root")],
                [(0.0, "root"), (0.5, "root"), (1.0, "fifth"), (1.5, "root"),
                 (2.0, "root"), (2.5, "root"), (3.0, "fifth"), (3.5, "approach")]],
    "reggae": [[(0.0, "rest"), (1.0, "root"), (1.5, "root"), (2.5, "fifth"), (3.5, "root_hi")],
               [(0.0, "rest"), (1.0, "root"), (2.0, "root"), (3.0, "fifth")]],
    "bossa": [[(0.0, "root"), (1.5, "root"), (2.0, "fifth"), (3.5, "fifth")],
              [(0.0, "root"), (1.5, "fifth"), (2.0, "fifth"), (3.5, "root")]],
    "funk16": [[(0.0, "root"), (0.5, "rest"), (0.75, "flat7"), (1.0, "root"), (1.5, "rest"), (1.75, "root_hi"),
                (2.0, "rest"), (2.25, "root"), (2.5, "flat7"), (3.0, "root"), (3.5, "fifth"), (3.75, "flat7")],
               [(0.0, "root"), (0.25, "rest"), (0.5, "root"), (1.0, "rest"), (1.5, "fifth"), (1.75, "root"),
                (2.0, "root_hi"), (2.5, "rest"), (2.75, "flat7"), (3.0, "fifth"), (3.5, "root"), (3.75, "approach")]],
    "motown": [[(0.0, "root"), (0.75, "root"), (1.0, "third"), (1.5, "fifth"), (2.0, "sixth"), (2.5, "fifth"), (3.0, "third"), (3.5, "approach")],
               [(0.0, "root"), (0.5, "rest"), (0.75, "root"), (1.5, "root_hi"), (2.0, "fifth"), (2.75, "fifth"), (3.0, "flat7"), (3.5, "fifth")]],
    "walk_up": [[(0.0, "root"), (1.0, "third"), (2.0, "fifth"), (3.0, "approach")],
                [(0.0, "root"), (1.0, "fifth"), (2.0, "root_hi"), (3.0, "fifth")]],
    "tumbao": [[(0.0, "rest"), (1.5, "root"), (2.5, "root"), (3.0, "fifth")],
               [(0.0, "rest"), (1.5, "root"), (3.0, "fifth"), (3.5, "fifth")]],
    "boogie": [[(0.0, "root"), (0.5, "root"), (1.0, "fifth"), (1.5, "fifth"), (2.0, "sixth"), (2.5, "sixth"), (3.0, "flat7"), (3.5, "sixth")],
               [(0.0, "root"), (0.5, "fifth"), (1.0, "root"), (1.5, "sixth"), (2.0, "root"), (2.5, "flat7"), (3.0, "root"), (3.5, "sixth")]],
    "shuffle": [[(0.0, "root"), (2 * _T, "root"), (1.0, "third"), (1 + 2 * _T, "fifth"),
                 (2.0, "sixth"), (2 + 2 * _T, "fifth"), (3.0, "third"), (3 + 2 * _T, "approach")],
                [(0.0, "root"), (2 * _T, "root_hi"), (1.0, "root"), (1 + 2 * _T, "root_hi"),
                 (2.0, "root"), (2 + 2 * _T, "root_hi"), (3.0, "fifth"), (3 + 2 * _T, "sixth")]],
    # accompagnamento
    "block_chords": [[(0.0, _CHORD), (1.0, _CHORD), (3.0, _CHORD)],
                     [(0.0, _CHORD), (2.0, _CHORD), (3.0, _CHORD)],
                     [(0.0, _CHORD), (1.0, _CHORD), (2.0, _CHORD)]],
    "arpeggio_up": [[(0.0, "root"), (0.5, "fifth"), (1.0, "root_hi"), (1.5, "fifth"),
                     (2.0, "third"), (2.5, "fifth"), (3.0, "root_hi"), (3.5, "fifth")],
                    [(0.0, "root"), (0.5, "third"), (1.0, "fifth"), (1.5, "third"),
                     (2.0, "root"), (2.5, "third"), (3.0, "fifth"), (3.5, "root_hi")]],
    "quarter_chords": [[(0.0, _CHORD), (1.0, "rest"), (2.0, _CHORD), (3.0, _CHORD)],
                       [(0.0, _CHORD), (1.0, _CHORD), (2.0, _CHORD), (3.0, "rest")]],
    "bossa_comp": [[(0.0, _CHORD), (1.5, _CHORD), (2.5, _CHORD), (3.5, _CHORD)],
                   [(0.0, _CHORD), (1.0, _CHORD), (2.5, _CHORD), (3.0, _CHORD)]],
    "funk_stab": [[(0.0, _CHORD), (0.5, "rest"), (1.5, _CHORD), (2.0, "rest"), (3.5, _CHORD)],
                  [(0.5, _CHORD), (1.0, "rest"), (2.5, _CHORD), (3.0, "rest")]],
    "skank_chords": [[(0.5, _CHORD), (1.0, "rest"), (1.5, _CHORD), (2.0, "rest"), (2.5, _CHORD), (3.0, "rest"), (3.5, _CHORD)]],
    "montuno": [[(0.0, ["root", "fifth"]), (0.5, ["third", "fifth"]), (1.5, ["root_hi", "third"]),
                 (2.0, ["root", "fifth"]), (3.0, ["third", "fifth"]), (3.5, ["root_hi", "third"])]],
    # riff/melodia
    "riff_short": [[(0.0, "root"), (0.5, "fifth"), (1.0, "root_hi"), (2.0, "fifth"), (2.5, "third"), (3.0, "root")],
                   [(0.0, "root"), (1.0, "third"), (1.5, "fifth"), (2.5, "root_hi"), (3.0, "fifth")]],
    "blues_lick": [[(0.0, "root_hi"), (2 * _T, "flat7"), (1.0, "fifth"), (2.0, "third"),
                    (2 + 2 * _T, "fifth"), (3.0, "root"), (3 + 2 * _T, "approach")]],
    "guide_tones": [[(0.0, "third"), (1.0, "fifth"), (2.0, "seventh")]],
    "call_response": [[(0.0, "rest"), (2.0, "root"), (2.5, "third"), (3.0, "fifth"), (3.5, "root_hi")]],
    "scale_run": [[(0.0, "root_hi"), (0.5, "s7"), (1.0, "s6"), (1.5, "fifth"),
                   (2.0, "s4"), (2.5, "third"), (3.0, "s2"), (3.5, "approach")],
                  [(0.0, "third"), (0.5, "s4"), (1.0, "fifth"), (1.5, "s6"),
                   (2.0, "fifth"), (3.0, "third"), (3.5, "approach")]],
    "arpeggio_updown": [[(0.0, "root_hi"), (0.5, "fifth"), (1.0, "third"), (1.5, "root"),
                         (2.0, "third"), (2.5, "fifth"), (3.0, "root_hi"), (3.5, "approach")]],
    "pedal_riff": [[(0.0, "root"), (0.5, "root"), (1.0, "root_hi"), (1.5, "root"),
                    (2.0, "root"), (2.5, "root"), (3.0, "root_hi"), (3.5, "root")]],
}
_ALT_P = 0.35   # probabilita' (x variabilita') che un accordo usi un disegno alternativo


def _bar_picker(style: str, pattern: dict, variant: bool, variability: float,
                rng: random.Random):
    """Scelta del disegno battuta per battuta (per _pattern_events): con la
    variabilita', ogni battuta dell'accordo puo' usare uno dei disegni
    alternativi dello stile invece di quello base (mai al posto della
    variante, che ha gia' il suo ritmo). None = sempre il disegno base. Il
    generatore casuale si consulta solo con variabilita' > 0: a variabilita'
    0 il risultato non dipende dal seme."""
    alts = pattern.get("alts") or PATTERN_ALTS.get(style)
    if variant or not alts or variability <= 0:
        return None
    chosen = {}

    def bar_for(k):
        if k not in chosen:
            chosen[k] = rng.choice(alts) if rng.random() < _ALT_P * variability else pattern["bar"]
        return chosen[k]
    return bar_for


# Variabilita' "che aggiunge" (oltre a quella che toglie, vedi _vary_events):
_PASSING_P = 0.45      # (x variabilita') basso/riff: nota di passaggio verso l'accordo successivo
_ANTICIPATE_P = 0.30   # (x variabilita') l'accordo successivo anticipa di un ottavo (sincope)
_PASSING_ROLES = tuple(_APPROACH_STEPS)


def _add_passing_note(starts: list, total_units: int, next_root_pc: Optional[int],
                      variability: float, rng: random.Random) -> list:
    """Basso e riff: con la variabilita', a fine accordo una nota di
    passaggio verso la fondamentale dell'accordo successivo (vedi
    _APPROACH_STEPS). Se l'ultima nota dura almeno due unita' la nota si
    aggiunge nella sua ultima unita' (una nota in piu'), altrimenti prende
    il posto dell'ultima nota (mai della prima che suona, ne' di una pausa
    del disegno)."""
    if next_root_pc is None or not starts or rng.random() >= _PASSING_P * variability:
        return starts
    role = rng.choice(_PASSING_ROLES)
    last_u, last_role = starts[-1]
    if last_role == "rest" or last_role in _PASSING_ROLES:
        return starts
    if total_units - last_u >= 2:
        return starts + [(total_units - 1, role)]
    first_sound = next(i for i, (_u, r) in enumerate(starts) if r != "rest")
    if len(starts) - 1 > first_sound:
        return starts[:-1] + [(last_u, role)]
    return starts


def _line_events(chords: List[ChordSpan], unit: float, span_starts, variability: float,
                 rng: random.Random, anticipate: bool) -> Tuple[list, int]:
    """Gli attacchi di tutta la linea (basso, accompagnamento, riff) come
    [(unita' assoluta, ruolo, accordo, fondamentale successiva), ...] e
    l'unita' di fine. 'span_starts(idx, span, next_root, total_units, level)'
    da' gli attacchi di un accordo in unita' relative. I buchi fra accordi
    diventano pause.

    Con 'anticipate' e variabilita' > 0, a un cambio d'accordo il primo
    attacco dell'accordo successivo puo' arrivare un'unita' (un ottavo)
    prima, legato oltre il cambio: la sincope tipica di pop, rock e latin."""
    blocks = []
    cursor_u = 0
    for idx, span in enumerate(chords):
        start_u, end_u = _span_units(span, unit)
        start_u = max(start_u, cursor_u)
        end_u = max(end_u, start_u + 1)
        next_root = chords[idx + 1].root_pc if idx + 1 < len(chords) else None
        starts = [(u, role, span, next_root)
                  for u, role in span_starts(idx, span, next_root, end_u - start_u)]
        blocks.append([start_u, end_u, cursor_u, starts])
        cursor_u = end_u

    if anticipate and variability > 0:
        for a, b in zip(blocks, blocks[1:]):
            total = a[1] - a[0]
            if b[0] != a[1] or total < 2 or not b[3] or b[3][0][0] != 0 or b[3][0][1] == "rest":
                continue
            kept = [ev for ev in a[3] if ev[0] < total - 1]
            if not any(ev[1] != "rest" for ev in kept) or rng.random() >= _ANTICIPATE_P * variability:
                continue
            _u, role, span, next_root = b[3][0]
            a[3] = kept + [(total - 1, role, span, next_root)]
            b[3] = b[3][1:]   # l'attacco anticipato continua oltre il cambio d'accordo

    line = []
    for start_u, _end_u, gap_from, starts in blocks:
        if start_u > gap_from:
            line.append((gap_from, "rest", None, None))
        line.extend((start_u + u, role, span, next_root) for u, role, span, next_root in starts)
    return line, (blocks[-1][1] if blocks else 0)


def _emit_line(line: list, end_u: int, render, velocity_at=None) -> List[str]:
    """Token di una linea (vedi _line_events): ogni attacco dura fino al
    successivo; 'render(ruolo, accordo, fondamentale successiva)' da' il
    corpo del token (None = pausa), preceduto dal moltiplicatore di durata.
    'velocity_at(unita')', se dato, da' la velocity di ogni attacco: si
    scrive 'N@' solo quando cambia."""
    tokens = []
    current_velocity = None
    for i, (u, role, span, next_root) in enumerate(line):
        mult = (line[i + 1][0] if i + 1 < len(line) else end_u) - u
        body = None if role == "rest" else render(role, span, next_root)
        if body is None:
            tokens.append(f"{mult}r" if mult > 1 else "r")
            continue
        if velocity_at is not None:
            velocity = velocity_at(u)
            if velocity != current_velocity:
                tokens.append(f"{velocity}@")
                current_velocity = velocity
        tokens.append((f"{mult}" if mult > 1 else "") + body)
    return tokens


_LINE_VELOCITY = 88   # velocity di base di basso/accompagnamento/riff con la dinamica


def _line_velocity(unit: float, bar_beats: float, amount: float, rng: random.Random):
    """Velocity degli attacchi con la dinamica (vedi _emit_line): accento
    sul primo tempo della battuta, un po' sui tempi, meno sui levare, piu'
    una piccola oscillazione; tutto in proporzione a 'amount'."""
    def velocity_at(u: int) -> int:
        pos = (u * unit) % bar_beats
        accent = 14 if abs(pos) < 1e-6 else 4 if abs(pos - round(pos)) < 1e-6 else -8
        return max(1, min(127, _LINE_VELOCITY + round(amount * (accent + rng.randint(-8, 8)))))
    return velocity_at


_LEVEL_VELOCITY = {"light": -14, "full": 8}     # l'intensita' sposta anche la velocity di basso, accompagnamento e riff


def _with_level_velocity(velocity_at, intensity: str):
    """La velocity di ogni attacco spostata dal livello: leggera piu' piano, piena un po' piu' forte (anche per gli stili che
    non cambiano disegno con l'intensita'); normale resta com'e'."""
    offset = _LEVEL_VELOCITY.get(intensity)
    if not offset:
        return velocity_at
    base = velocity_at or (lambda u: _LINE_VELOCITY)
    return lambda u: max(1, min(127, base(u) + offset))


def _apply_line_intensity(events: list, level: str, fuller_chords: bool, octave_lift: bool) -> list:
    """Intensita' di basso/accompagnamento/riff (vedi INTENSITIES).
    'light': restano il primo attacco, le pause del disegno e gli attacchi
    sul 1 e sul 3 (le note rimaste durano di piu'); 'full': gli accordi
    prendono anche l'ottava sopra ('fuller_chords') e il basso sale d'ottava
    sull'ultimo attacco dell'accordo ('octave_lift')."""
    if level == "light":
        # restano i colpi nella stessa posizione del primo, ogni due battiti: il primo e il terzo tempo per un disegno che parte
        # sul tempo, il levare del due e del quattro per uno in levare (lo skank, il basso reggae: prima diventavano una nota
        # tenuta per tutta la battuta)
        first_sound = next((i for i, (_t, role) in enumerate(events) if role != "rest"), 0)
        phase = events[first_sound][0] % 2.0 if events else 0.0
        kept = [(t, role) for i, (t, role) in enumerate(events)
                if i <= first_sound or role == "rest" or abs((t - phase) % 2.0) < 1e-6 or abs((t - phase) % 2.0 - 2.0) < 1e-6]
        # niente pause di fila: la seconda allungherebbe solo il silenzio
        out = []
        for t, role in kept:
            if role == "rest" and out and out[-1][1] == "rest":
                continue
            out.append((t, role))
        return out
    if level == "full":
        out = []
        for t, role in events:
            if fuller_chords and isinstance(role, list) and "root_hi" not in role:
                role = role + ["root_hi"]
            out.append((t, role))
        if octave_lift and len(out) >= 3:
            t, role = out[-1]
            if role == "root":
                out[-1] = (t, "root_hi")
            elif isinstance(role, tuple) and role == out[0][1] and role[1] == 0:
                out[-1] = (t, (role[0], 1))   # stili storici: (classe di altezza, ottava)
        return out
    return events


def _line_level(intensity: str, idx: int, count: int) -> str:
    if intensity not in INTENSITIES:
        raise ValueError(tr("Intensita' sconosciuta: '{intensity}' (valide: {0})", ', '.join(INTENSITIES), intensity=intensity))
    return _intensity_at(intensity, idx, count)


KICK_NAMES = ("kick", "kick2")


def kick_beats_of_track(project: Project, track, start_beat: float = 0.0,
                        midi_dir: Optional[str] = None) -> List[float]:
    """I colpi di cassa di una traccia di batteria, in beat da start_beat
    (quelli prima si scartano): per il basso agganciato alla cassa."""
    out = set()
    for ev in track.parsed_events(project.patterns, midi_dir=midi_dir, meter=project.meter()):
        names = [ev.name] if ev.kind == "percussion" else [
            item.get("name") for item in (ev.items or []) if item.get("kind") == "percussion"]
        if any(n in KICK_NAMES for n in names) and ev.start >= start_beat - 1e-9:
            out.add(round(ev.start - start_beat, 6))
    return sorted(out)


def _kick_grid(kick_beats: List[float], grid: str) -> str:
    """La griglia piu' larga che contiene sia lo stile sia i colpi di cassa."""
    for candidate in ("4:", "8:", "16:"):
        unit = _GRID_UNIT_BEATS[candidate]
        if unit <= _GRID_UNIT_BEATS.get(grid, 1.0) + 1e-9 and \
                all(abs(b / unit - round(b / unit)) < 1e-6 for b in kick_beats):
            return candidate
    return "16:"


def _events_on_kicks(events: list, kicks: List[float]) -> list:
    """Gli attacchi di un accordo spostati sui colpi di cassa (posizioni
    dall'inizio dell'accordo): ogni colpo suona la nota che lo stile suona
    in quel punto; sull'inizio dell'accordo c'e' sempre una nota, anche
    senza cassa, perche' il cambio d'accordo si senta."""
    sounding = [(t, role) for t, role in events if role != "rest"]
    if not sounding:
        return events
    positions = sorted(set([0.0] + list(kicks)))
    out = []
    for pos in positions:
        role = next((r for t, r in reversed(sounding) if t <= pos + 1e-9), sounding[0][1])
        out.append((pos, role))
    return out


def generate_bass_from_chords(chords: List[ChordSpan], style: str, octave: int = 2,
                               variation_every: int = 4, min_total_beats: float = 0.0,
                               variability=0.0, seed: Optional[int] = None,
                               bar_beats: float = BEATS_PER_BAR, intensity: str = "normal",
                               kick_beats: Optional[List[float]] = None, ending: bool = False) -> str:
    """Genera una linea di basso che segue 'chords' (vedi
    extract_chords_from_track), nello stile scelto (vedi BASS_STYLES),
    all'ottava indicata. Ogni 'variation_every' accordi (0 disabilita le
    variazioni) usa un trattamento leggermente diverso dello stesso accordo
    invece di ripetere identico il disegno - vedi _bass_notes_for_span e
    BASS_PATTERNS. Ogni stile scrive la sua griglia ('4:', '8:' o '8T:').
    Se 'min_total_beats' e' dato e supera la durata di 'chords', la
    progressione viene ripetuta ciclicamente (vedi _expand_chords_to_cover)
    finche' non la raggiunge, cosi' il basso copre l'intera estensione delle
    altre tracce del progetto invece di fermarsi alla fine della sola
    traccia di accordi sorgente.

    'variability' (0-1, 0 = nessuna: sempre lo stesso risultato) varia il
    disegno con un generatore casuale inizializzato con 'seed' (stesso seme =
    stesso testo; None = seme casuale): il trattamento alternativo (note di
    avvicinamento, terza/settima...) scatta anche fuori dal ritmo di
    'variation_every', e le note non iniziali di un accordo possono
    allungarsi, tacere o salire d'ottava. 'variability' puo' anche essere
    una Variability (ritmo, note, dinamica: con la dinamica le note hanno
    accenti e velocity diverse). 'style' puo' essere uno stile personale
    'user:<nome>' (vedi core.user_styles). Solleva ValueError se 'chords'
    e' vuota o lo stile non e' valido.

    'kick_beats' (vedi kick_beats_of_track): il basso agganciato alla cassa,
    gli attacchi cadono sui colpi di cassa (con le note dello stile); il
    ritmo non si varia piu' e la griglia si stringe se la cassa lo chiede.

    'ending': il brano finisce qui; l'ultima battuta e' la fondamentale dell'ultimo accordo sul primo tempo, tenuta (col colpo
    finale della batteria), invece del disegno che continua a camminare."""
    if not chords:
        raise ValueError(tr("Nessun accordo da seguire: la traccia sorgente non ne contiene."))
    user = user_styles.get_user_style("bass", style)
    if style not in BASS_STYLES and user is None:
        raise ValueError(tr("Stile di basso sconosciuto: '{style}' (validi: {0})", ', '.join(BASS_STYLES), style=style))
    chords = _expand_chords_to_cover(chords, min_total_beats)
    amount = _variability(variability)
    rng = random.Random(seed)

    pattern = user or BASS_PATTERNS.get(style)
    grid = pattern["grid"] if pattern else "4:"  # gli stili storici: un attacco per quarto
    if kick_beats:
        grid = _kick_grid(kick_beats, grid)
        amount = amount._replace(rhythm=0.0)
    unit = _GRID_UNIT_BEATS[grid]
    _line_level(intensity, 0, 1)   # intensita' valida?
    # il walking e il boogie sono linee continue: niente note tolte, allungate, aggiunte o anticipate (nel boogie la variabilita'
    # del ritmo apriva buchi di mezza battuta e l'anticipo spezzava la figura)
    walking = style in ("walking", "boogie", "riff8")

    def span_starts(idx, span, next_root, total_units):
        level = _line_level(intensity, idx, len(chords))
        variant = variation_every > 0 and (idx + 1) % variation_every == 0
        if amount.notes > 0 and rng.random() < _VARY_VARIANT_P * amount.notes:
            variant = True  # il trattamento alternativo scatta anche fuori dal ritmo fisso
        if pattern:
            events = _pattern_events(pattern, span, variant, bar_beats,
                                     _bar_picker(style, pattern, variant, amount.rhythm, rng))
        else:
            events = _legacy_events(span, style, octave, variant, next_root)
        # il boogie leggero resta la figura intera (diradato perdeva la sesta e la settima, cioe' il boogie): e' solo piu' piano
        events = _apply_line_intensity(events, "normal" if style in ("boogie", "riff8") and level == "light" else level,
                                       fuller_chords=False, octave_lift=True)
        if kick_beats:
            begin = span.start_beat           # la linea parte dal beat 0 degli accordi
            events = _events_on_kicks(events, [b - begin for b in kick_beats
                                               if begin - 1e-9 <= b < begin + span.duration_beats - 1e-9])
        # il walking resta un quarto per battito: niente note tolte, allungate o aggiunte (ha gia' la sua nota di passaggio)
        starts = _quantize_starts(events, unit, total_units, amount._replace(rhythm=0.0, notes=0.0) if walking else amount,
                                  rng, octave_jumps=True)
        if amount.notes > 0 and level != "light" and not kick_beats and not walking:
            starts = _add_passing_note(starts, total_units, next_root, amount.notes, rng)
        return starts

    def render(role, span, next_root):
        resolved = _resolve_role(role, span, next_root, bass=True)
        return None if resolved is None else _note_token(resolved[0], octave + resolved[1])

    line, end_u = _line_events(chords, unit, span_starts, amount.rhythm, rng,
                               anticipate=unit <= 0.5 and intensity != "light" and not kick_beats and not walking)
    bar_u = int(round(bar_beats / unit))
    if ending and abs(bar_beats / unit - bar_u) < 1e-6 and end_u >= 2 * bar_u:
        last_u = end_u - bar_u
        last_span = next((c for c in reversed(chords) if c.start_beat <= last_u * unit + 1e-6), chords[-1])
        line = [ev for ev in line if ev[0] < last_u] + [(last_u, "root", last_span, None)]
    velocity_at = _line_velocity(unit, bar_beats, amount.dynamics, rng) if amount.dynamics > 0 else None
    velocity_at = _with_level_velocity(velocity_at, intensity)
    return " ".join([grid] + _emit_line(line, end_u, render, velocity_at))


# ---------------------------------------------------------------------------
# Melodia (strumenti monofonici) e accompagnamento (strumenti polifonici)
# ---------------------------------------------------------------------------

# Come BASS_PATTERNS (stesso formato bar/variant/tile, vedi il commento
# sopra), con una differenza: il ruolo di un attacco puo' essere una LISTA di
# nomi (invece di un singolo nome/tupla) per suonare piu' note dell'accordo
# insieme (accompagnamento) - vedi _resolve_roles e generate_melodic_line.
# 'polyphonic' seleziona il vocabolario giusto per lo strumento di
# destinazione (vedi generate_melodic_line/COMPING_STYLES/RIFF_STYLES) ed e'
# solo un controllo di compatibilita', non influenza la generazione.
MELODIC_PATTERNS: Dict[str, dict] = {
    # --- Accompagnamento (chitarra, piano, organo, archi/pad, ensemble...) ---
    # Accordo battuto sul 1 e sul 3 (comping semplice, stile chitarra/piano).
    "block_chords": {"grid": "4:", "polyphonic": True,
                      "bar": [(0.0, _CHORD), (2.0, _CHORD)],
                      "variant": [(0.0, _CHORD), (2.0, ["root", "third", "seventh"])]},
    # Note dell'accordo in sequenza ascendente, in ottavi (arpeggio classico).
    # L'ostinato dell'organo psichedelico: l'arpeggio a ottavi con la settima dell'accordo, su e giu'
    "organ_ostinato": {"grid": "8:", "polyphonic": True,
                       "bar": [(0.0, "root"), (0.5, "third"), (1.0, "fifth"), (1.5, "seventh"),
                               (2.0, "root_hi"), (2.5, "seventh"), (3.0, "fifth"), (3.5, "third")],
                       "variant": [(0.0, "root"), (0.5, "fifth"), (1.0, "seventh"), (1.5, "root_hi"),
                                   (2.0, "third_hi"), (2.5, "root_hi"), (3.0, "seventh"), (3.5, "fifth")]},
    "arpeggio_up": {"grid": "8:",
                     "bar": [(0.0, "root"), (0.5, "third"), (1.0, "fifth"), (1.5, "root_hi"),
                             (2.0, "root"), (2.5, "third"), (3.0, "fifth"), (3.5, "root_hi")],
                     "variant": [(0.0, "root"), (0.5, "third"), (1.0, "fifth"), (1.5, "seventh"),
                                 (2.0, "root"), (2.5, "fifth"), (3.0, "third"), (3.5, "root_hi")],
                     "polyphonic": True},
    # Basso-alto alternati (stile Alberti): fondamentale sola, poi terza+quinta.
    "broken_chord": {"grid": "8:", "polyphonic": True, "variant": None,
                      "bar": [(0.0, "root"), (0.5, ["third", "fifth"]), (1.0, "root_hi"), (1.5, ["third", "fifth"]),
                              (2.0, "root"), (2.5, ["third", "fifth"]), (3.0, "root_hi"), (3.5, ["third", "fifth"])]},
    # Un solo accordo lungo per l'intera durata (pad, archi, organo sostenuto).
    "sustained": {"grid": "4:", "polyphonic": True, "tile": False,
                  "bar": [(0.0, ["root", "third", "fifth", "seventh"])],
                  "variant": [(0.0, ["root", "third", "seventh"])]},
    # Montuno latin/piano: ottavi sincopati a due note.
    "montuno": {"grid": "8:", "polyphonic": True,
                "bar": [(0.0, ["root", "fifth"]), (1.0, ["third", "fifth"]), (1.5, ["root_hi", "third"]),
                        (2.5, ["root", "fifth"]), (3.0, ["third", "fifth"]), (3.5, ["root_hi", "third"])],
                "variant": [(0.0, ["root", "fifth"]), (1.0, ["third", "seventh"]), (1.5, ["root_hi", "third"]),
                            (2.5, ["root", "fifth"]), (3.0, ["third", "seventh"]), (3.5, ["root_hi", "third"])]},
    # Skank reggae/ska: accordo solo in levare (il "e" di ogni beat), come
    # chitarra/tastiera offbeat - vedi reggae_skank fra i RIFF_STYLES.
    # (lo skank e' un colpo corto: dopo ogni accordo una pausa, prima gli accordi si toccavano)
    "skank_chords": {"grid": "8:", "polyphonic": True,
                     "bar": [(0.5, _CHORD), (1.0, "rest"), (1.5, _CHORD), (2.0, "rest"),
                             (2.5, _CHORD), (3.0, "rest"), (3.5, _CHORD)],
                     "variant": [(0.5, _CHORD), (1.0, "rest"), (1.5, ["root", "third", "seventh"]), (2.0, "rest"),
                                 (2.5, _CHORD), (3.0, "rest"), (3.5, ["root", "third", "seventh"])]},
    # Accordo su ogni quarto (comping semplice e regolare: pop/rock).
    "quarter_chords": {"grid": "4:", "polyphonic": True,
                       "bar": [(0.0, _CHORD), (1.0, _CHORD),
                               (2.0, _CHORD), (3.0, _CHORD)],
                       "variant": [(0.0, _CHORD), (1.0, _CHORD),
                                   (2.0, _CHORD), (3.0, ["root", "third", "seventh"])]},
    # Bossa nova: accordo su 1, sul "e" del 2, sul 3 e sul "e" del 4 - stesso
    # profilo ritmico del basso "bossa" gia' esistente, per coerenza fra le parti.
    "bossa_comp": {"grid": "8:", "polyphonic": True,
                   "bar": [(0.0, _CHORD), (1.5, _CHORD),
                           (2.0, _CHORD), (3.5, _CHORD)],
                   "variant": [(0.0, ["root", "third", "seventh"]), (1.5, _CHORD),
                               (2.0, ["root", "third", "seventh"]), (3.5, _CHORD)]},
    # Stop-time funk: due colpi brevi e staccati (mezzo ottavo ciascuno),
    # silenzio nel resto della battuta - punteggiatura della sezione ritmica,
    # non un giro continuo.
    "waltz_comp": {"grid": "4:", "polyphonic": True,
                   "bar": [(0.0, "rest"), (1.0, _CHORD), (2.0, _CHORD)],
                   "variant": [(0.0, "rest"), (1.0, _CHORD), (2.0, ["third", "fifth", "seventh"])]},
    "arpeggio_68": {"grid": "8:", "polyphonic": True,
                    "bar": [(0.0, "root"), (0.5, "fifth"), (1.0, "root_hi"), (1.5, "third"), (2.0, "fifth"), (2.5, "third")],
                    "variant": [(0.0, "root"), (0.5, "fifth"), (1.0, "seventh"), (1.5, "third"), (2.0, "fifth"), (2.5, "root_hi")]},
    "funk_stab": {"grid": "8:", "polyphonic": True,
                  "bar": [(0.0, _CHORD), (0.5, "rest"),
                          (2.5, _CHORD), (3.0, "rest")],
                  "variant": [(0.0, ["root", "third", "seventh"]), (0.5, "rest"),
                              (2.5, _CHORD), (3.0, "rest")]},

    # --- Accompagnamenti per genere (8.8.2) ---
    # Scratch (chitarra funk): sedicesimi mutati con la terza, la settima di dominante e la fondamentale sopra, in sincope; il resto silenzio.
    "scratch": {"grid": "16:", "polyphonic": True,
                "bar": [(i * 0.25, ["third", "flat7", "root_hi"] if c == "x" else "rest") for i, c in enumerate("x.xx.xx.x.xx.xx.")],
                "variant": [(i * 0.25, ["third", "flat7", "root_hi"] if c == "x" else "rest") for i, c in enumerate("x.x.xx.xx.x.xx.x")]},
    # Comping del soul (pianoforte elettrico, organo): accordi con la settima e la nona, rilegati in sincope (uno, "e" del 2, 3, "e" del 4);
    # la fondamentale la suona il basso. La variante anticipa il quarto tempo.
    "soul_comp": {"grid": "16:", "polyphonic": True,
                  "bar": [(0.0, ["third", "fifth", "seventh"]), (0.75, ["third", "fifth", "seventh"]), (1.25, ["third", "fifth", "seventh"]),
                          (2.0, ["third", "fifth", "seventh"]), (2.75, ["third", "fifth", "seventh"]), (3.25, ["third", "fifth", "seventh"])],
                  "variant": [(0.0, ["third", "fifth", "seventh"]), (1.0, ["third", "fifth", "seventh"]), (1.75, ["third", "fifth", "seventh"]),
                              (2.5, ["third", "fifth", "seventh"]), (3.0, "rest"), (3.5, ["third", "fifth", "seventh"])]},
    # Accordi senza fondamentale (jazz, fusion): terza, settima e nona, la fondamentale la suona il basso; il ritmo del comping
    # soul, in sincope.
    "rootless": {"grid": "16:", "polyphonic": True,
                 "bar": [(0.0, ["third", "seventh", "ninth"]), (0.75, ["third", "seventh", "ninth"]), (1.25, "rest"),
                         (2.0, ["third", "seventh", "ninth"]), (2.75, ["third", "seventh", "ninth"]), (3.25, "rest")],
                 "variant": [(0.0, ["seventh", "ninth", "third_up"]), (1.0, "rest"), (1.75, ["third", "seventh", "ninth"]),
                             (2.5, ["third", "seventh", "ninth"]), (3.0, "rest"), (3.5, ["seventh", "ninth", "third_up"])]},
    # Il pianoforte della big band: pochi accordi corti in levare (terza, settima, nona), dove la chitarra batte i quattro quarti e
    # i fiati suonano il tema; un intervento a battuta, a volte due, il resto silenzio.
    "piano_fills": {"grid": "8:", "polyphonic": True,
                    "bar": [(1.5, ["third", "seventh", "ninth"]), (2.0, "rest")],
                    "variant": [(2.5, ["seventh", "ninth", "third_up"]), (3.0, "rest"), (3.5, ["third", "seventh", "ninth"])]},
    # Rullo di banjo (country): otto note per battuta in gruppi di tre, tre e due (fondamentale, terza, quinta).
    "banjo_roll": {"grid": "8:", "polyphonic": True,
                   "bar": [(0.0, "root"), (0.5, "third"), (1.0, "fifth"), (1.5, "root"), (2.0, "third"), (2.5, "fifth"),
                           (3.0, "root_hi"), (3.5, "fifth")],
                   "variant": [(0.0, "root"), (0.5, "fifth"), (1.0, "third"), (1.5, "root"), (2.0, "fifth"), (2.5, "third"),
                               (3.0, "fifth"), (3.5, "third")]},
    # Pianoforte boogie-woogie (rock'n'roll, blues): la mano sinistra a ottavi (1-5-1-6-1-b7-1-6), la destra batte l'accordo sul 2 e sul 4,
    # tutto in una traccia; la variante porta la settima nell'accordo.
    "boogie_piano": {"grid": "8:", "polyphonic": True,
                     "bar": [(0.0, "root"), (0.5, "fifth"), (1.0, _CHORD), (1.5, "sixth"),
                             (2.0, "root"), (2.5, "flat7"), (3.0, _CHORD), (3.5, "sixth")],
                     "variant": [(0.0, "root"), (0.5, "fifth"), (1.0, ["root", "third", "seventh"]), (1.5, "sixth"),
                                 (2.0, "root"), (2.5, "flat7"), (3.0, ["root", "third", "seventh"]), (3.5, "sixth")]},
    # La chitarra del rock'n'roll: a ottavi, fondamentale con la quinta e poi con la sesta (due ottavi ciascuna), il boogie
    # della chitarra ritmica; la variante porta la settima minore sul terzo tempo.
    "chuck_guitar": {"grid": "8:", "polyphonic": True,
                     "bar": [(0.0, ["root", "fifth_up"]), (0.5, ["root", "fifth_up"]), (1.0, ["root", "sixth_up"]), (1.5, ["root", "sixth_up"]),
                             (2.0, ["root", "fifth_up"]), (2.5, ["root", "fifth_up"]), (3.0, ["root", "sixth_up"]), (3.5, ["root", "sixth_up"])],
                     "variant": [(0.0, ["root", "fifth_up"]), (0.5, ["root", "fifth_up"]), (1.0, ["root", "sixth_up"]), (1.5, ["root", "sixth_up"]),
                                 (2.0, ["root", "flat7_up"]), (2.5, ["root", "flat7_up"]), (3.0, ["root", "sixth_up"]), (3.5, ["root", "sixth_up"])]},
    # Corale (a quattro voci): un accordo su ogni tempo, le voci interne legate (con voice leading); il soprano e il basso sono
    # le loro parti.
    "chorale": {"grid": "4:", "polyphonic": True,
                "bar": [(0.0, ["third", "fifth"]), (1.0, ["third", "fifth"]), (2.0, ["third", "fifth"]), (3.0, ["third", "fifth"])],
                "variant": [(0.0, ["third", "fifth"]), (1.0, ["third", "seventh"]), (2.0, ["third", "fifth"]), (3.0, ["root_hi", "third"])]},
    # Basso albertino (la mano sinistra del classico): a ottavi, grave-acuta-media-acuta (do sol mi sol).
    "alberti": {"grid": "8:", "polyphonic": True,
                "bar": [(0.5 * i, ("root", "fifth_up", "third_up", "fifth_up")[i % 4]) for i in range(8)],
                "variant": [(0.5 * i, ("root", "fifth_up", "third_up", "fifth_up", "root", "sixth_up", "third_up", "sixth_up")[i]) for i in range(8)]},
    # Stride (pianoforte jazz e ragtime): la fondamentale grave sull'1 e la quinta sul 3, l'accordo un'ottava sopra sul 2 e sul 4.
    "stride": {"grid": "4:", "polyphonic": True,
               "bar": [(0.0, "root"), (1.0, ["root_hi", "third_hi", "fifth_hi"]), (2.0, "fifth"), (3.0, ["root_hi", "third_hi", "fifth_hi"])],
               "variant": [(0.0, "root"), (1.0, ["third_hi", "fifth_hi", "seventh_hi"]), (2.0, "fifth"),
                           (3.0, ["root_hi", "third_hi", "fifth_hi"])]},
    # Fingerpicking (chitarra sola, alla Travis): il pollice alterna fondamentale e quinta sui tempi, le dita prendono le note
    # alte dell'accordo in levare.
    "travis": {"grid": "8:", "polyphonic": True,
               "bar": [(0.0, "root"), (0.5, "third_hi"), (1.0, "fifth"), (1.5, "root_hi"),
                       (2.0, "root"), (2.5, "fifth_hi"), (3.0, "fifth"), (3.5, "third_hi")],
               "variant": [(0.0, "root"), (0.5, "root_hi"), (1.0, "fifth"), (1.5, "third_hi"),
                           (2.0, "root"), (2.5, ["third_hi", "fifth_hi"]), (3.0, "fifth"), (3.5, "root_hi")]},
    # L'arpeggio del preludio (alla Bach): a sedicesimi, ogni mezza battuta la fondamentale grave e l'accordo che sale e ripete.
    "prelude_arpeggio": {"grid": "16:", "polyphonic": True,
                         "bar": [(0.25 * i, ("root", "third_up", "fifth_up", "root_hi", "third_hi", "fifth_up", "root_hi", "third_hi")[i % 8])
                                 for i in range(16)],
                         "variant": [(0.25 * i, ("root", "fifth_up", "root_hi", "third_hi", "fifth_hi", "root_hi", "third_hi", "fifth_hi")[i % 8])
                                     for i in range(16)]},
    # Power chord (fondamentale e quinta) a ottavi: rock e punk.
    # (la quinta sempre sopra la fondamentale: sotto era una quarta, un power chord rovesciato)
    "power_chords": {"grid": "8:", "polyphonic": True,
                     "bar": [(0.5 * i, ["root", "fifth_up"]) for i in range(8)],
                     "variant": [(0.5 * i, ["root", "fifth_up"]) for i in range(7)] + [(3.5, ["root", "fifth_up", "root_hi"])]},
    # Galoppo del metal: un ottavo e due sedicesimi su ogni quarto, sempre su fondamentale e quinta.
    "metal_gallop": {"grid": "16:", "polyphonic": True,
                     "bar": [(b + o, ["root", "fifth_up"]) for b in range(4) for o in (0.0, 0.5, 0.75)],
                     "variant": [(b + o, ["root", "fifth_up"]) for b in range(3) for o in (0.0, 0.5, 0.75)]
                     + [(3.0, ["root", "fifth_up"]), (3.5, ["root", "fifth_up"])]},
    # Boom-chick (country, marcia): il basso dell'accordo sul tempo, l'accordo in levare.
    "boom_chick": {"grid": "4:", "polyphonic": True,
                   "bar": [(0.0, "root"), (1.0, ["third", "fifth"]), (2.0, "fifth"), (3.0, ["third", "fifth"])],
                   "variant": [(0.0, "root"), (1.0, ["third", "fifth"]), (2.0, "root"), (3.0, ["third", "seventh"])]},
    # Organo "bubble" del reggae: due sedicesimi in levare di ogni quarto, il resto silenzio.
    "organ_bubble": {"grid": "16:", "polyphonic": True,
                     "bar": [x for b in range(4) for x in ((float(b), "rest"), (b + 0.5, _CHORD),
                                                           (b + 0.75, _CHORD))],
                     "variant": [x for b in range(4) for x in ((float(b), "rest"), (b + 0.5, ["root", "third", "seventh"]),
                                                               (b + 0.75, _CHORD))]},
    # Colpi brevi dei fiati sugli accenti (1, "e" del 2, "e" del 4): funk, soul, swing, disco.
    "horn_stabs": {"grid": "8:", "polyphonic": True,
                   "bar": [(0.0, _CHORD), (0.5, "rest"), (1.5, _CHORD),
                           (2.0, "rest"), (3.5, _CHORD)],
                   "variant": [(0.0, ["root", "third", "seventh"]), (0.5, "rest"), (1.5, ["third", "fifth", "seventh"]),
                               (2.0, "rest"), (3.5, ["root", "third", "seventh"])]},

    # --- Melodia/riff (fiati, ottoni, archi soli, synth lead...) ---
    # Motivo breve sulle note dell'accordo, ripetuto a ogni accordo.
    "riff_short": {"grid": "8:", "polyphonic": False,
                   "bar": [(0.0, "root"), (0.5, "third"), (1.0, "fifth"), (2.0, "root_hi"), (3.0, "fifth")],
                   "variant": [(0.0, "root"), (0.5, "fifth"), (1.0, "third"), (2.0, "root_hi"), (3.0, "third")]},
    # Frase nella prima meta' della battuta, silenzio nella seconda ("botta e risposta").
    "call_response": {"grid": "8:", "polyphonic": False,
                       "bar": [(0.0, "root"), (0.5, "third"), (1.0, "fifth"), (1.5, "root_hi"), (2.0, "rest")],
                       "variant": [(0.0, "fifth"), (0.5, "third"), (1.0, "root"), (2.0, "rest")]},
    # Melodia lunga sulle note guida (terza/settima): jazz, ballad.
    "guide_tones": {"grid": "4:", "polyphonic": False,
                     "bar": [(0.0, "third"), (2.0, "seventh")],
                     "variant": [(0.0, "seventh"), (2.0, "third")]},
    # Passaggio scalare: i gradi della scala ("s2" = il secondo sopra la fondamentale) che salgono e portano all'accordo successivo.
    "scale_run": {"grid": "8:", "polyphonic": False,
                  "bar": [(0.0, "root"), (0.5, "s2"), (1.0, "third"), (1.5, "s4"),
                          (2.0, "fifth"), (3.0, "third"), (3.5, "approach")],
                  "variant": [(0.0, "fifth"), (0.5, "s4"), (1.0, "third"), (1.5, "s2"),
                              (2.0, "root"), (3.0, "rest")]},
    # Lick blues a terzine, stile chorus/sax/armonica.
    "blues_lick": {"grid": "8T:", "polyphonic": False,
                   "bar": [(0.0, "root"), (2 * _T, "flat7"), (1.0, "fifth"), (1 + 2 * _T, "flat7"),
                           (2.0, "third"), (2 + 2 * _T, "root"), (3.0, "fifth"), (3 + 2 * _T, "approach")],
                   "variant": [(0.0, "flat7"), (2 * _T, "fifth"), (1.0, "third"), (1 + 2 * _T, "root"),
                               (2.0, "fifth"), (2 + 2 * _T, "third"), (3.0, "root"), (3 + 2 * _T, "rest")]},
    # Arpeggio su e giu' (salita poi discesa sulle note dell'accordo).
    "arpeggio_updown": {"grid": "8:", "polyphonic": False,
                        "bar": [(0.0, "root"), (0.5, "third"), (1.0, "fifth"), (1.5, "root_hi"),
                                (2.0, "fifth"), (2.5, "third"), (3.0, "root"), (3.5, "approach")],
                        "variant": [(0.0, "root"), (0.5, "fifth"), (1.0, "third"), (1.5, "root_hi"),
                                    (2.0, "third"), (2.5, "fifth"), (3.0, "root"), (3.5, "approach")]},
    # Skank reggae/ska: solo in levare (il "e" di ogni beat), come fiati/chitarra offbeat.
    "reggae_skank": {"grid": "8:", "polyphonic": False,
                     "bar": [(0.5, "third"), (1.5, "fifth"), (2.5, "third"), (3.5, "root_hi")],
                     "variant": [(0.5, "fifth"), (1.5, "third"), (2.5, "root_hi"), (3.5, "fifth")]},
    # Nota ribattuta (drone ritmico sotto l'armonia che cambia: rock/minimalista).
    "pedal_riff": {"grid": "8:", "polyphonic": False,
                   "bar": [(0.5 * i, "root") for i in range(8)],
                   "variant": [(0.5 * i, "root") for i in range(6)] + [(3.0, "fifth"), (3.5, "root")]},
    # Una sola nota lunga per accordo (melodia sostenuta: ballad, sezione fiati).
    "held_note": {"grid": "4:", "polyphonic": False, "tile": False,
                  "bar": [(0.0, "root")], "variant": [(0.0, "fifth")]},
}

# Melodie a frasi (vedi core.melody_generate): forma come [(frase, cadenza)]
# ('open' = domanda, 'closed' = risposta sulla tonica), densita' ritmica di A
# e di B (0 calma, 1 media, 2 mossa), altezza dell'arco e quanto sale B, in
# semitoni. Strumenti monofonici: sono fra i RIFF_STYLES.
MELODY_STYLES: Dict[str, dict] = {
    "melody_aaba": {"form": [("A", "open"), ("A'", "closed"), ("B", "open"), ("A", "closed")],
                    "density": 1, "b_density": 2, "height": 5, "b_lift": 3, "b_bars": 4},
    "melody_period": {"form": [("A", "open"), ("A'", "closed")],
                      "density": 1, "b_density": 2, "height": 5, "b_lift": 3},
    "melody_ballad": {"form": [("A", "open"), ("A'", "closed"), ("B", "open"), ("A", "closed")],
                      "density": 0, "b_density": 1, "height": 4, "b_lift": 4, "b_bars": 4},
    "melody_lively": {"form": [("A", "open"), ("A'", "closed"), ("B", "open"), ("A", "closed")],
                      "density": 2, "b_density": 1, "height": 6, "b_lift": 3},
    # riff a botta e risposta (la strofa del sax nel rock'n'roll, nel blues e nello swing): una battuta di riff e la nota d'arrivo,
    # poi la band risponde; il riff torna uguale, cambia solo l'arrivo
    "melody_riff": {"form": [("A", "open"), ("A'", "open"), ("A", "open"), ("A'", "closed")],
                    "density": 2, "b_density": 2, "height": 4, "b_lift": 0, "space": 1},
    # la melodia del blues: il verso di quattro battute (due cantate, la nota d'arrivo e la risposta della band), ripetuto sul
    # IV, poi la risposta (A A B: dodici battute)
    "melody_blues": {"form": [("A", "open"), ("A", "open"), ("B", "closed")],
                     "density": 1, "b_density": 2, "height": 5, "b_lift": 2, "phrase_bars": 4, "space": 2},
}

COMPING_STYLES = tuple(name for name, p in MELODIC_PATTERNS.items() if p["polyphonic"])
RIFF_STYLES = tuple(name for name, p in MELODIC_PATTERNS.items() if not p["polyphonic"]) + tuple(MELODY_STYLES)


def _resolve_roles(role, span: ChordSpan, next_root_pc: Optional[int]) -> List[Tuple[int, int]]:
    """Come _resolve_role, ma 'role' puo' essere anche una lista di nomi (le
    note simultanee di un accordo di accompagnamento, vedi MELODIC_PATTERNS):
    risolve ciascun nome e scarta le pause. Un nome singolo (str o tupla
    pre-risolta) si comporta come _resolve_role. Accompagnamenti e linee
    melodiche: la settima che l'accordo non ha diventa la quinta. In un
    accordo, con l'ottava gia' presente, la stessa nota sarebbe uscita due
    volte e la quinta sarebbe mancata ([g*4 b*4 g*5 g*5] su un Sol); in una
    linea (note guida, riff) l'ottava sopra la fondamentale faceva salti di
    due ottave (c*4 a*5 sul La minore). Il basso (_resolve_role) tiene
    l'ottava. Le note uguali si scrivono una volta sola."""
    names = role if isinstance(role, list) else [role]
    if span.seventh is None:
        names = ["fifth" if name == "seventh" else name for name in names]
    if span.third == 3:
        # la nona sugli accordi minori sta un semitono sotto la terza minore, la nota su cui la melodia si posa piu' spesso:
        # al suo posto la quinta (gli accordi senza fondamentale tengono la nona sui maggiori e sulle dominanti)
        # (sull'accordo minore senza settima la fondamentale: terza e quinta da sole erano due note sole)
        names = [("fifth" if span.seventh is not None else "root") if name == "ninth" else name for name in names]
    out: List[Tuple[int, int]] = []
    for name in names:
        resolved = _resolve_role(name, span, next_root_pc)
        if resolved is not None and resolved not in out:
            out.append(resolved)
    return out


# Le linee a note singole: le note dell'accordo si contano sopra la fondamentale. Ognuna nella stessa ottava, su La minore e Fa
# l'arpeggio saliva a meta' (la*4 do*4 mi*4 la*5: giu' di una sesta, poi su di un'undicesima).
_LINEAR_STYLES = ("riff_short", "call_response", "guide_tones", "scale_run", "blues_lick", "arpeggio_updown",
                  "arpeggio_up", "arpeggio_68", "organ_ostinato", "banjo_roll", "broken_chord")
_SCALE_ROLES = {"s2": (1, 2), "s4": (5, 6), "s6": (8, 9), "s7": (10, 11)}      # semitoni possibili sopra la fondamentale


def _scale_interval(role: str, span: ChordSpan, scale) -> int:
    """I semitoni sopra la fondamentale di un grado della scala: quello della tonalita' (la settima dell'accordo se ce l'ha)."""
    if role == "s7" and span.seventh is not None:
        return span.seventh
    low, high = _SCALE_ROLES[role]
    inside = [i for i in (low, high) if (span.root_pc + i) % 12 in scale]
    natural = low if role in ("s4", "s7") else high
    return natural if natural in inside or not inside else inside[0]


def _line_roots(chords: List[ChordSpan], octave: int, low: int, high: int, top: int) -> List[int]:
    """La fondamentale (nota MIDI) di ogni accordo per le linee a note singole, sopra cui si contano le altre note: nel registro
    dello strumento con le 'top' note sopra, vicina a quella dell'accordo prima e al centro del registro chiesto."""
    center = max(low, min(high - top, midi_note(0, octave)))
    roots: List[int] = []
    for span in chords:
        options = [n for n in range(span.root_pc, 128, 12) if low <= n <= high]
        if not options:
            options = [midi_note(span.root_pc, octave)]
        prev = roots[-1] if roots else center
        roots.append(min(options, key=lambda n: (max(0, n + top - high) * 10 + abs(n - center) + 0.5 * abs(n - prev), n)))
    return roots


_STRICT_STYLES = ("prelude_arpeggio", "alberti", "travis", "chorale", "boom_chick")


def generate_melodic_line(chords: List[ChordSpan], style: str, octave: int,
                           range_low: int, range_high: int, polyphonic: bool,
                           variation_every: int = 4, min_total_beats: float = 0.0,
                           variability=0.0, seed: Optional[int] = None,
                           bar_beats: float = BEATS_PER_BAR, intensity: str = "normal",
                           voice_leading: bool = False, key: Optional[str] = None,
                           meter: Optional[str] = None, repeats=(), scale_kind: str = "", figure: str = "",
                           syncopation: Optional[float] = None, appoggiatura: Optional[float] = None,
                           bass_notes=(), comfort_high: Optional[int] = None, lift: int = 0, role: str = "", character: str = "",
                           lift_degrees: int = 0, reprise: int = 0, theme: str = "") -> str:
    """Genera una linea melodica (strumenti monofonici, vedi RIFF_STYLES) o un
    accompagnamento (strumenti polifonici, vedi COMPING_STYLES) che segue
    'chords' (vedi extract_chords_from_track), nello stile scelto -
    interfaccia e comportamento di variation_every/min_total_beats/
    variability/seed identici a generate_bass_from_chords. A differenza del
    basso, le altezze generate vengono riportate nel registro
    [range_low, range_high] dello strumento di destinazione (spostandole di
    ottava intera): 'octave' e' solo il punto di partenza, non basta
    da solo a restare nell'estensione di uno strumento qualsiasi. Solleva
    ValueError se 'chords' e' vuota, lo stile non esiste, o non e'
    compatibile con 'polyphonic' (es. uno stile di RIFF_STYLES scelto per
    una traccia polifonica).

    Con 'voice_leading' gli accordi di tre o piu' note (accompagnamento)
    scelgono il rivolto piu' vicino all'accordo precedente (vedi
    _voice_lead), invece di stare sempre in posizione fondamentale e
    saltare da una posizione all'altra.

    Gli stili di MELODY_STYLES scrivono una vera melodia a frasi (vedi
    core.melody_generate) nella tonalita' 'key' (None = ricavata dagli
    accordi) e nella metrica 'meter' (per le metriche composte, 6/8...);
    'variation_every' e 'voice_leading' non li riguardano."""
    if not chords:
        raise ValueError(tr("Nessun accordo da seguire: la traccia sorgente non ne contiene."))
    if style in MELODY_STYLES:
        if polyphonic:
            raise ValueError(tr("Lo stile '{style}' e' per strumenti monofonici.", style=style))
        from .melody_generate import generate_phrase_melody   # import locale: evita il ciclo
        return generate_phrase_melody(chords, style, octave, range_low, range_high, key=key,
                                      min_total_beats=min_total_beats, variability=variability, seed=seed,
                                      bar_beats=bar_beats, meter=meter, intensity=intensity,
                                      repeats=repeats, scale_kind=scale_kind, figure=figure,
                                      bass_notes=bass_notes, comfort_high=comfort_high, lift=lift, role=role, character=character,
                                      lift_degrees=lift_degrees, reprise=reprise, theme=theme,
                                      **{k: v for k, v in (("syncopation", syncopation), ("appoggiatura", appoggiatura))
                                         if v is not None})
    pattern = (MELODIC_PATTERNS.get(style) or user_styles.get_user_style("comping", style)
               or user_styles.get_user_style("riff", style))
    if pattern is None:
        raise ValueError(tr("Stile melodico sconosciuto: '{style}' (validi: {0})", ', '.join(MELODIC_PATTERNS), style=style))
    if pattern["polyphonic"] != polyphonic:
        wanted = "polifonici" if pattern["polyphonic"] else "monofonici"
        raise ValueError(tr("Lo stile '{style}' e' per strumenti {wanted}.", style=style, wanted=wanted))

    chords = _expand_chords_to_cover(chords, min_total_beats)
    amount = _variability(variability)
    rng = random.Random(seed)

    grid = pattern["grid"]
    unit = _GRID_UNIT_BEATS[grid]
    # la battuta di 7/8 (tre quarti e mezzo) o un accordo che cambia a meta' quarto non stanno sulla griglia di quarti: gli
    # accordi duravano mezzo tempo di troppo o di meno e cambiavano dopo la battuta (la melodia gia' sul nuovo). In ottavi.
    if grid == "4:" and any(abs(x / unit - round(x / unit)) > 1e-6
                            for x in [bar_beats] + [c.start_beat for c in chords] + [c.duration_beats for c in chords]):
        grid, unit = "8:", _GRID_UNIT_BEATS["8:"]
    _line_level(intensity, 0, 1)   # intensita' valida?

    def span_starts(idx, span, next_root, total_units):
        level = _line_level(intensity, idx, len(chords))
        variant = variation_every > 0 and (idx + 1) % variation_every == 0
        if amount.notes > 0 and rng.random() < _VARY_VARIANT_P * amount.notes:
            variant = True
        events = _pattern_events(pattern, span, variant, bar_beats,
                                 _bar_picker(style, pattern, variant, amount.rhythm, rng))
        # gli accordi senza fondamentale restano senza: l'intensita' piena non aggiunge l'ottava della fondamentale
        events = _apply_line_intensity(events, level, fuller_chords=polyphonic and style != "rootless", octave_lift=False)
        # i disegni regolari (l'arpeggio del preludio, l'albertino, il fingerpicking) non perdono ne' uniscono note
        starts = _quantize_starts(events, unit, total_units,
                                  amount._replace(rhythm=0.0, notes=0.0) if style in _STRICT_STYLES else amount, rng, octave_jumps=False)
        if amount.notes > 0 and not polyphonic and level != "light":
            starts = _add_passing_note(starts, total_units, next_root, amount.notes, rng)
        return starts

    def octave_in_range(pc: int, octave_offset: int) -> int:
        midi = midi_note(pc, octave + octave_offset)
        while midi < range_low and midi + 12 <= range_high:
            midi += 12
        while midi > range_high and midi - 12 >= range_low:
            midi -= 12
        return midi

    voicing = {"prev": None, "anchor": None}
    linear = style in _LINEAR_STYLES
    if linear:
        # quanto sale il disegno sopra la fondamentale: l'ottava, o la decima dei disegni che hanno "third_hi"
        used = [r for events in [pattern["bar"], pattern["variant"] or []] + list(PATTERN_ALTS.get(style, ())) for _t, r in events]
        top = 16 if any("third_hi" in r for r in used) else 19 if any("fifth_hi" in r for r in used) else 12
        roots = _line_roots(chords, octave, range_low, range_high, top)
        root_of = {id(span): n for span, n in zip(chords, roots)}
        next_of = {id(span): n for span, n in zip(chords, roots[1:])}
        if key:
            tonic, mode, _flats = parse_key(key)
        else:
            from .melody_generate import estimate_key         # import locale: evita il ciclo
            tonic, mode = estimate_key(chords)
        scale = {(tonic + i) % 12 for i in ((0, 2, 3, 5, 7, 8, 10) if mode == "minor" else (0, 2, 4, 5, 7, 9, 11))}

    def in_line(name, span, next_root) -> Optional[int]:
        """La nota di un ruolo in una linea a note singole, contata sopra la fondamentale dell'accordo."""
        base = root_of[id(span)]
        if name in _SCALE_ROLES:
            midi = base + _scale_interval(name, span, scale)
        else:
            resolved = _resolve_roles(name, span, next_root)
            if not resolved:
                return None
            pc = resolved[0][0]
            if name in _APPROACH_STEPS:
                target = next_of.get(id(span), base)
                midi = min((n for n in range(pc, 128, 12)), key=lambda n: abs(n - target))
            else:
                midi = base + (pc - span.root_pc) % 12
                if name.endswith("_hi"):
                    midi += 12
        while midi > range_high and midi - 12 >= range_low:
            midi -= 12
        while midi < range_low and midi + 12 <= range_high:
            midi += 12
        return midi

    def render(role, span, next_root):
        if linear:
            line_notes = [in_line(name, span, next_root) for name in (role if isinstance(role, list) else [role])]
            line_notes = sorted({n for n in line_notes if n is not None})
            if not line_notes:
                return None
            names = [_note_token(n % 12, n // 12 - 1) for n in line_notes]
            return names[0] if len(names) == 1 else "[" + " ".join(names) + "]"
        resolved = _resolve_roles(role, span, next_root)
        if not resolved:
            return None
        # una nota sola volta: l'ottava sopra aggiunta dall'intensita' piena, se non sta nel registro, ricadeva sulla fondamentale
        notes = list(dict.fromkeys(octave_in_range(pc, off) for pc, off in resolved))
        if isinstance(role, list) and any(isinstance(r, str) and r.endswith("_up") for r in role) and role[0] == "root":
            # le note "_up" stanno sopra la fondamentale: se il registro le ha riportate sotto, scende la fondamentale
            while any(n < notes[0] for n in notes[1:]) and notes[0] - 12 >= range_low:
                notes[0] -= 12
            # la fondamentale non puo' scendere (sotto c'e' il basso): salgono le altre, se c'e' posto
            notes = [n + 12 if i and n < notes[0] and n + 12 <= range_high else n for i, n in enumerate(notes)]
        if voice_leading and len({n % 12 for n in notes}) >= 3:
            if voicing["prev"] is None:
                voicing["anchor"] = sum(notes) / len(notes)   # il primo accordo resta com'e'
            else:
                notes = _voice_lead([pc for pc, _off in resolved], voicing["prev"],
                                    range_low, range_high, voicing["anchor"]) or notes
            voicing["prev"] = sorted(notes)
        tokens = [_note_token(n % 12, n // 12 - 1) for n in notes]
        return tokens[0] if len(tokens) == 1 else "[" + " ".join(tokens) + "]"

    line, end_u = _line_events(chords, unit, span_starts, amount.rhythm, rng,
                               anticipate=unit <= 0.5 and intensity != "light" and style not in _STRICT_STYLES)
    velocity_at = _line_velocity(unit, bar_beats, amount.dynamics, rng) if amount.dynamics > 0 else None
    velocity_at = _with_level_velocity(velocity_at, intensity)
    return " ".join([grid] + _emit_line(line, end_u, render, velocity_at))


def _voice_lead(pcs: List[int], prev: List[int], low: int, high: int, anchor: float) -> Optional[List[int]]:
    """Il rivolto dell'accordo 'pcs' (classi di altezza; i doppioni, come
    l'ottava sopra dell'intensita' piena, diventano l'ottava della nota piu'
    bassa) in posizione stretta dentro [low, high] che si muove di meno
    rispetto all'accordo precedente 'prev' (note MIDI), senza allontanarsi
    troppo dal registro di partenza 'anchor'. None se nessun rivolto entra
    nell'estensione."""
    distinct = list(dict.fromkeys(pcs))
    extra = len(pcs) - len(distinct)
    candidates = []
    for k in range(len(distinct)):
        order = distinct[k:] + distinct[:k]
        for base_octave in range(-1, 10):
            notes = [midi_note(order[0], base_octave)]
            for pc in order[1:]:
                notes.append(notes[-1] + ((pc - notes[-1]) % 12 or 12))
            notes += [notes[j] + 12 for j in range(extra)]
            if notes[0] >= low and max(notes) <= high:
                candidates.append(sorted(notes))
    if not candidates:
        return None

    def cost(chord):
        movement = (sum(min(abs(x - y) for y in prev) for x in chord)
                    + sum(min(abs(x - y) for x in chord) for y in prev))
        return movement + 0.5 * abs(sum(chord) / len(chord) - anchor)
    return min(candidates, key=cost)


# ---------------------------------------------------------------------------
# Giro armonico: la progressione di accordi da cui partire quando il brano
# non ne ha ancora una (basso e accompagnamento hanno bisogno di accordi da
# seguire). Scrive simboli di accordo (Am7, G...) che il motore voca da solo
# per lo strumento della traccia.
# ---------------------------------------------------------------------------

# Ogni stile: modo della tonalita' e sequenza di accordi come (semitoni sopra
# la tonica, qualita' di core.chords.CHORD_QUALITIES, durata in battute).
# Progressioni generiche di genere, come i pattern di batteria qui sopra.
_HALF = Fraction(1, 2)      # mezza battuta
PROGRESSION_STYLES: Dict[str, dict] = {
    "pop": {"mode": "major", "chords": [(0, "", 1), (7, "", 1), (9, "m", 1), (5, "", 1)]},        # I-V-vi-IV
    "doo_wop": {"mode": "major", "chords": [(0, "", 1), (9, "m", 1), (5, "", 1), (7, "", 1)]},    # I-vi-IV-V
    "rock": {"mode": "major", "chords": [(0, "", 1), (5, "", 1), (0, "", 1), (7, "", 1)]},       # I-IV-I-V
    "canon": {"mode": "major", "chords": [(0, "", 1), (7, "", 1), (9, "m", 1), (4, "m", 1),     # Pachelbel
                                          (5, "", 1), (0, "", 1), (5, "", 1), (7, "", 1)]},
    "blues_12": {"mode": "major", "blues": True, "chords": [(0, "7", 4), (5, "7", 2), (0, "7", 2),
                                             (7, "7", 1), (5, "7", 1), (0, "7", 1), (7, "7", 1)]},
    "jazz_251": {"mode": "major", "chords": [(2, "m7", 1), (7, "7", 1), (0, "maj7", 2)]},
    "turnaround": {"mode": "major", "chords": [(0, "maj7", 1), (9, "m7", 1), (2, "m7", 1), (7, "7", 1)]},
    "minor_pop": {"mode": "minor", "chords": [(0, "m", 1), (8, "", 1), (3, "", 1), (10, "", 1)]},  # i-VI-III-VII
    "andalusian": {"mode": "minor", "chords": [(0, "m", 1), (10, "", 1), (8, "", 1), (7, "", 1)]},  # i-VII-VI-V
    "minor_rock": {"mode": "minor", "chords": [(0, "m", 1), (10, "", 1), (8, "", 1), (10, "", 1)]},  # i-VII-VI-VII
    "minor_cadence": {"mode": "minor", "chords": [(0, "m", 1), (5, "m", 1), (0, "m", 1), (7, "7", 1)]},  # i-iv-i-V7
    "minor_251": {"mode": "minor", "chords": [(2, "m7b5", 1), (7, "7", 1), (0, "m7", 2)]},
    "minor_blues_12": {"mode": "minor", "blues": True, "chords": [(0, "m7", 4), (5, "m7", 2), (0, "m7", 2),
                                                   (8, "7", 1), (7, "7", 1), (0, "m7", 1), (7, "7", 1)]},
    # --- aggiunte: maggiore ---
    "three_chord": {"mode": "major", "chords": [(0, "", 1), (5, "", 1), (7, "", 1), (0, "", 1)]},      # I-IV-V-I
    "ballad": {"mode": "major", "chords": [(0, "", 1), (4, "m", 1), (5, "", 1), (7, "", 1)]},          # I-iii-IV-V
    "royal_road": {"mode": "major", "chords": [(5, "maj7", 1), (7, "7", 1), (4, "m7", 1), (9, "m", 1),  # IV-V-iii-vi
                                               (2, "m7", 1), (7, "7", 1), (0, "maj7", 2)]},                  # ii-V-I
    "mixolydian": {"mode": "major", "flats": True, "chords": [(0, "", 1), (10, "", 1), (5, "", 1), (0, "", 1)]},      # I-bVII-IV-I
    "gospel": {"mode": "major", "chords": [(0, "", 1), (0, "7", 1), (5, "", 1), (5, "m", 1)]},        # I-I7-IV-iv
    "circle": {"mode": "major", "chords": [(0, "maj7", 1), (5, "maj7", 1), (11, "m7b5", 1), (4, "m7", 1),
                                           (9, "m7", 1), (2, "m7", 1), (7, "7", 1), (0, "maj7", 1)]},
    "rhythm_changes": {"mode": "major", "chords": [(0, "maj7", Fraction(1, 2)), (9, "m7", Fraction(1, 2)),
                                                   (2, "m7", Fraction(1, 2)), (7, "7", Fraction(1, 2)),
                                                   (4, "m7", Fraction(1, 2)), (9, "7", Fraction(1, 2)),
                                                   (2, "m7", Fraction(1, 2)), (7, "7", Fraction(1, 2))]},
    "jazz_blues": {"mode": "major", "chords": [(0, "7", 1), (5, "7", 1), (0, "7", 2), (5, "7", 2), (0, "7", 1),
                                               (9, "7", 1), (2, "m7", 1), (7, "7", 1), (0, "7", 1), (7, "7", 1)]},
    # --- aggiunte: minore ---
    "minor_three": {"mode": "minor", "chords": [(0, "m", 1), (5, "m", 1), (7, "m", 1), (0, "m", 1)]},  # i-iv-v-i
    "minor_epic": {"mode": "minor", "chords": [(0, "m", 1), (8, "", 1), (10, "", 1), (0, "m", 1)]},    # i-VI-VII-i
    "dorian_vamp": {"mode": "minor", "chords": [(0, "m7", 2), (5, "7", 2)]},                           # i7-IV7
    # funk: accordi di nona e di settima di dominante (non triadi), sul vamp
    # soul: accordi di settima maggiore, di minore e di dominante (non triadi)
    "soul_turn": {"mode": "major", "chords": [(0, "maj7", 1), (9, "m7", 1), (2, "m7", 1), (7, "7", 1)]},          # Imaj7-vi7-ii7-V7
    "soul_plagal": {"mode": "major", "chords": [(0, "maj7", 1), (5, "maj7", 1), (5, "m7", 1), (0, "maj7", 1)]},  # I-IV-iv-I, la cadenza plagale del gospel
    "soul_minor": {"mode": "minor", "chords": [(0, "m7", 1), (5, "m7", 1), (10, "maj7", 1), (7, "7", 1)]},        # i7-iv7-bVIImaj7-V7
    "funk_vamp": {"mode": "major", "chords": [(0, "9", 2), (5, "9", 2)]},                                 # I9-IV9
    "funk_walk": {"mode": "major", "flats": True, "chords": [(0, "9", 2), (10, "9", 1), (5, "9", 1)]},     # I9-bVII9-IV9
    "funk_minor": {"mode": "minor", "flats": True, "chords": [(0, "m9", 2), (5, "9", 1), (10, "9", 1)]},  # i9-IV9-bVII9
    "line_cliche": {"mode": "minor", "chords": [(0, "m", 1), (0, "mMaj7", 1), (0, "m7", 1), (0, "m6", 1)]},
    "minor_circle": {"mode": "minor", "chords": [(0, "m7", 1), (5, "m7", 1), (10, "7", 1), (3, "maj7", 1),
                                                 (8, "maj7", 1), (2, "m7b5", 1), (7, "7", 1), (0, "m7", 1)]},
    "phrygian": {"mode": "minor", "flats": True, "chords": [(0, "m", 2), (1, "", 2)]},                                 # i-bII
    # --- cadenze diverse e accordi in prestito (8.5) ---
    "deceptive": {"mode": "major", "chords": [(0, "", 1), (5, "", 1), (7, "", 1), (9, "m", 1)]},       # I-IV-V-vi: cadenza d'inganno
    "plagal": {"mode": "major", "chords": [(0, "", 1), (9, "m", 1), (5, "", 1), (0, "", 1)]},          # I-vi-IV-I: cadenza plagale
    "half_cadence": {"mode": "major", "chords": [(0, "", 1), (9, "m", 1), (2, "m", 1), (7, "", 1)]},   # I-vi-ii-V: sospesa sulla dominante
    "borrowed_iv": {"mode": "major", "chords": [(0, "", 1), (5, "", 1), (5, "m", 1), (0, "", 1)]},     # I-IV-iv-I: il iv minore in prestito
    "borrowed_flat6": {"mode": "major", "flats": True, "chords": [(0, "", 1), (8, "", 1), (10, "", 1), (0, "", 1)]},  # I-bVI-bVII-I
    "minor_deceptive": {"mode": "minor", "chords": [(0, "m", 1), (5, "m", 1), (7, "", 1), (8, "", 1)]},  # i-iv-V-VI
    "minor_plagal": {"mode": "minor", "chords": [(0, "m", 1), (8, "", 1), (5, "m", 1), (0, "m", 1)]},   # i-VI-iv-i
    # --- il rock psichedelico: giri modali, senza la sensibile ---
    # --- il reggae: pochi accordi che girano ---
    "reggae_two": {"mode": "major", "chords": [(0, "", 1), (5, "", 1)]},                                           # I-IV
    "reggae_sun": {"mode": "major", "chords": [(0, "", 2), (5, "", 1), (7, "", 1)]},                               # I-I-IV-V
    "reggae_ii": {"mode": "major", "chords": [(0, "", 2), (2, "m", 2)]},                                           # I-ii
    "reggae_roots": {"mode": "major", "chords": [(0, "", 1), (7, "", 1), (9, "m", 1), (5, "", 1)]},                 # I-V-vi-IV
    "reggae_turn": {"mode": "major", "chords": [(0, "", 1), (5, "", 1), (0, "", 1), (7, "", 1)]},                   # I-IV-I-V
    "reggae_minor_two": {"mode": "minor", "chords": [(0, "m", 2), (5, "m", 2)]},                                   # i-iv
    "reggae_minor_seven": {"mode": "minor", "flats": True, "chords": [(0, "m", 2), (10, "", 1), (0, "m", 1)]},      # i-bVII-i
    "reggae_minor_roots": {"mode": "minor", "chords": [(0, "m", 1), (5, "m", 1), (0, "m", 1), (7, "m", 1)]},        # i-iv-i-v
    "reggae_minor_fall": {"mode": "minor", "flats": True, "chords": [(0, "m", 1), (10, "", 1), (8, "", 1), (0, "m", 1)]},      # i-bVII-bVI-i
    # --- l'hip hop: il campione di due accordi e i giri del ritornello ---
    "hip_night": {"mode": "minor", "chords": [(0, "m9", 1), (5, "m7", 1)]},                                        # i9-iv7
    "hip_dark": {"mode": "minor", "flats": True, "chords": [(0, "m7", 1), (8, "maj7", 1)]},                         # i7-bVImaj7
    "hip_tense": {"mode": "minor", "flats": True, "chords": [(0, "m7", 1), (1, "maj7", 1)]},                        # i7-bIImaj7
    "hip_fall": {"mode": "minor", "flats": True, "chords": [(0, "m7", 1), (10, "", 1), (8, "maj7", 1), (0, "m7", 1)]},    # i7-bVII-bVImaj7-i7
    "hip_street": {"mode": "minor", "chords": [(0, "m7", 1), (5, "m7", 1), (8, "maj7", 1), (7, "7", 1)]},           # i7-iv7-VImaj7-V7
    "hip_warm": {"mode": "major", "chords": [(0, "maj7", 1), (5, "maj7", 1)]},                                     # Imaj7-IVmaj7
    "hip_gold": {"mode": "major", "chords": [(0, "maj7", 1), (9, "m7", 1), (5, "maj7", 1), (7, "7", 1)]},          # Imaj7-vi7-IVmaj7-V7
    "hip_sun": {"mode": "major", "chords": [(0, "maj7", 1), (2, "m7", 1), (9, "m7", 1), (7, "7", 1)]},             # Imaj7-ii7-vi7-V7
    "psych_flat3": {"mode": "major", "flats": True, "chords": [(0, "", 1), (3, "", 1), (5, "", 1), (0, "", 1)]},       # I-bIII-IV-I
    "psych_climb": {"mode": "major", "flats": True, "chords": [(0, "", 2), (10, "", 1), (5, "", 1)]},                  # I-I-bVII-IV
    "psych_dorian": {"mode": "minor", "flats": True, "chords": [(0, "m", 1), (10, "", 1), (5, "", 1), (0, "m", 1)]},   # i-bVII-IV-i
    # --- la new wave cupa: il minore che non si risolve ---
    "wave_dark": {"mode": "minor", "flats": True, "chords": [(0, "m", 2), (8, "", 1), (10, "", 1)]},                   # i-i-VI-VII
    "wave_fall": {"mode": "minor", "flats": True, "chords": [(0, "m", 1), (10, "", 1), (8, "", 2)]},                   # i-VII-VI-VI
    # --- il son e il cha-cha-cha: tonica, sottodominante, settima di dominante ---
    "guajira": {"mode": "major", "chords": [(0, "", 1), (5, "", 1), (7, "7", 1), (5, "", 1)]},                # I-IV-V7-IV
    "son_vamp": {"mode": "major", "chords": [(0, "", Fraction(1, 2)), (5, "", Fraction(1, 2)), (7, "7", 1)]},                      # I IV | V7
    "son_minor": {"mode": "minor", "chords": [(0, "m", 1), (5, "m", 1), (7, "7", 1), (0, "m", 1)]},          # i-iv-V7-i
    "son_vamp_minor": {"mode": "minor", "chords": [(0, "m", Fraction(1, 2)), (5, "m", Fraction(1, 2)), (7, "7", 1)]},              # i iv | V7
    # --- il liscio: tonica e settima di dominante, otto battute che chiudono ---
    "liscio_long": {"mode": "major", "chords": [(0, "", 2), (7, "7", 4), (0, "", 2)]},                       # I I V7 V7 V7 V7 I I
    "liscio_short": {"mode": "major", "chords": [(0, "", 1), (7, "7", 2), (0, "", 1)]},                      # I V7 V7 I
    "liscio_fourth": {"mode": "major", "chords": [(0, "", 2), (5, "", 1), (0, "", 1), (7, "7", 2), (0, "", 2)]},      # I I IV I V7 V7 I I
    "liscio_second": {"mode": "major", "chords": [(0, "", 2), (2, "m", 1), (7, "7", 1), (0, "", 1), (5, "", 1),      # I I ii V7 I IV V7 I
                                                 (7, "7", 1), (0, "", 1)]},
    "liscio_minor": {"mode": "minor", "chords": [(0, "m", 2), (7, "7", 4), (0, "m", 2)]},                    # i i V7 V7 V7 V7 i i
    "liscio_minor_short": {"mode": "minor", "chords": [(0, "m", 1), (7, "7", 2), (0, "m", 1)]},              # i V7 V7 i
    "liscio_minor_fourth": {"mode": "minor", "chords": [(0, "m", 2), (5, "m", 1), (0, "m", 1), (7, "7", 2), (0, "m", 2)]},
    # --- le A e i ponti degli standard: otto battute, i II-V incatenati ---
    "standard_chain": {"mode": "major", "chords": [(2, "m7", 1), (7, "7", 1), (0, "maj7", 1), (5, "maj7", 1),     # ii-V-I-IV, iii-VI-ii-V-I
                                                  (4, "m7", 1), (9, "7", 1), (2, "m7", Fraction(1, 2)), (7, "7", Fraction(1, 2)),
                                                  (0, "maj7", 1)]},
    "standard_turn": {"mode": "major", "chords": [(0, "maj7", 1), (9, "m7", 1), (2, "m7", 1), (7, "7", 1),        # I-vi-ii-V, iii-VI-ii-V
                                                 (4, "m7", 1), (9, "7", 1), (2, "m7", 1), (7, "7", 1)]},
    "standard_fourth": {"mode": "major", "chords": [(0, "maj7", 1), (0, "7", 1), (5, "maj7", 1), (5, "m7", 1),    # I-I7-IV-iv, iii-VI-ii-V
                                                   (4, "m7", 1), (9, "7", 1), (2, "m7", 1), (7, "7", 1)]},
    "bridge_fourth": {"mode": "major", "chords": [(7, "m7", 1), (0, "7", 1), (5, "maj7", 2),                      # ponte: al IV, poi al V
                                                 (9, "m7", 1), (2, "7", 1), (2, "m7", 1), (7, "7", 1)]},
    "bridge_dominants": {"mode": "major", "chords": [(4, "7", 2), (9, "7", 2), (2, "7", 2), (7, "7", 2)]},        # ponte: le dominanti in fila
    "standard_descent": {"mode": "minor", "chords": [(0, "m", 1), (0, "mMaj7", 1), (0, "m7", 1), (5, "7", 1),    # la voce che scende, iiø-V
                                                    (8, "maj7", 1), (5, "m7", 1), (2, "m7b5", 1), (7, "7", 1)]},
    "standard_minor": {"mode": "minor", "chords": [(0, "m7", 1), (2, "m7b5", Fraction(1, 2)), (7, "7", Fraction(1, 2)), (0, "m7", 1),
                                                  (0, "7", 1), (5, "m7", 1), (10, "7", 1), (2, "m7b5", 1), (7, "7", 1)]},
    "bridge_relative": {"mode": "minor", "chords": [(5, "m7", 1), (10, "7", 1), (3, "maj7", 1), (8, "maj7", 1),   # ponte: alla relativa maggiore
                                                   (5, "m7", 1), (10, "7", 1), (2, "m7b5", 1), (7, "7", 1)]},
    # i power chord che scivolano del grunge: I-IV-bIII-bVI
    "grunge_chromatic": {"mode": "major", "flats": True, "chords": [(0, "", 1), (5, "", 1), (3, "", 1), (8, "", 1)]},
    # lo stesso giro in minore (i-iv-III-VI): i power chord del grunge nelle atmosfere scure
    "minor_grunge": {"mode": "minor", "chords": [(0, "m", 1), (5, "m", 1), (3, "", 1), (8, "", 1)]},
    "grunge_crawl": {"mode": "minor", "flats": True, "chords": [(0, "m", 2), (3, "", 1), (1, "", 1)]},                 # i-i-III-bII
    "grunge_drop": {"mode": "minor", "chords": [(0, "m", 1), (3, "", 1), (10, "", 1), (5, "m", 1)]},                  # i-III-VII-iv
    # il riff resta sulla tonica e si muove solo in fondo; la ballata rock che scende
    "rock_stay": {"mode": "minor", "chords": [(0, "m", 3), (10, "", 1)]},                                             # i-i-i-VII
    "rock_climb": {"mode": "minor", "chords": [(0, "m", 2), (3, "", 1), (10, "", 1)]},                                # i-i-III-VII
    "rock_descent": {"mode": "minor", "chords": [(0, "m", 1), (10, "", 1), (8, "", 1), (7, "m", 1)]},                 # i-VII-VI-v
    # il metal: i riff sulla tonica che toccano la seconda bemolle (bII) e la quinta diminuita (bV), la caduta, il giro neoclassico
    "metal_phrygian": {"mode": "minor", "flats": True, "chords": [(0, "m", 3), (1, "", 1)]},
    "metal_tritone": {"mode": "minor", "flats": True, "chords": [(0, "m", 2), (6, "", 1), (1, "", 1)]},
    "metal_doom": {"mode": "minor", "flats": True, "chords": [(0, "m", 1), (3, "", 1), (1, "", 1), (0, "m", 1)]},
    "metal_crawl": {"mode": "minor", "flats": True, "chords": [(0, "m", 2), (8, "", 1), (1, "", 1)]},
    "metal_fall": {"mode": "minor", "flats": True, "chords": [(0, "m", 1), (10, "", 1), (8, "", 1), (7, "", 1)]},
    "metal_neoclassic": {"mode": "minor", "flats": True, "chords": [(0, "m", 1), (5, "m", 1), (8, "", 1), (7, "", 1)]},
    # la fusion: i vamp della strofa, poi i giri che escono dalla tonalita' (bVIImaj9, bVImaj9, bIImaj9)
    "fusion_groove": {"mode": "major", "flats": True, "chords": [(0, "13", 2), (3, "maj9", 1), (5, "13", 1)]},
    "fusion_float": {"mode": "major", "flats": True, "chords": [(0, "maj9", 2), (10, "maj9", 2)]},
    "fusion_sunny": {"mode": "major", "flats": True, "chords": [(5, "maj9", 1), (4, "m7", 1), (9, "m9", 1), (0, "13", 1),
                                                                 (5, "maj9", 1), (10, "13", 1), (0, "maj9", 1), (7, "9sus4", 1)]},
    "fusion_climb": {"mode": "major", "flats": True, "chords": [(2, "m9", 1), (4, "m7", 1), (5, "maj9", 1), (7, "9sus4", 1),
                                                                 (8, "maj9", 1), (10, "13", 1), (0, "maj9", 2)]},
    "fusion_dorian": {"mode": "minor", "flats": True, "chords": [(0, "m9", 2), (3, "maj9", 1), (5, "13", 1)]},
    "fusion_steps": {"mode": "minor", "flats": True, "chords": [(0, "m9", 2), (1, "maj9", 1), (10, "13", 1)]},
    "fusion_flight": {"mode": "minor", "flats": True, "chords": [(8, "maj9", 1), (10, "13", 1), (0, "m9", 2), (5, "m9", 1), (10, "13", 1),
                                                                  (3, "maj9", 1), (7, "7#9", 1)]},
    "fusion_night": {"mode": "minor", "flats": True, "chords": [(5, "m9", 1), (10, "13", 1), (3, "maj9", 1), (8, "maj9", 1),
                                                                 (2, "m7b5", 1), (7, "7#9", 1), (0, "m9", 2)]},
    # la chitarra sola: giri di otto battute col basso che scende per gradi, se prende terze e quinte (core.chitarra)
    "guitar_lament": {"mode": "minor", "chords": [(0, "m", 1), (7, "m", 1), (8, "", 1), (3, "", 1), (5, "m", 1), (0, "m", 1),
                                                   (2, "m7b5", 1), (7, "7", 1)]},
    "guitar_nocturne": {"mode": "minor", "chords": [(0, "m", 1), (5, "m", 1), (10, "7", 1), (3, "maj7", 1), (8, "maj7", 1), (2, "m7b5", 1),
                                                     (7, "7", 1), (0, "m", 1)]},
    "guitar_farewell": {"mode": "minor", "chords": [(0, "m", 1), (8, "", 1), (3, "", 1), (10, "", 1), (0, "m", 1), (5, "m", 1), (7, "7", 1),
                                                     (0, "m", 1)]},
    "guitar_descent": {"mode": "major", "chords": [(0, "", 1), (7, "", 1), (9, "m", 1), (4, "m", 1), (5, "", 1), (0, "", 1), (2, "m7", 1),
                                                    (7, "7", 1)]},
    "guitar_serenade": {"mode": "major", "chords": [(0, "", 1), (9, "m", 1), (2, "m7", 1), (7, "7", 1), (0, "", 1), (5, "", 1), (7, "7", 1),
                                                     (0, "", 1)]},
    "guitar_morning": {"mode": "major", "chords": [(0, "maj7", 1), (4, "m", 1), (5, "", 1), (5, "m", 1), (0, "", 1), (9, "m", 1), (2, "m7", 1),
                                                    (7, "7", 1)]},
    "guitar_shadow": {"mode": "major", "chords": [(9, "m", 1), (4, "m", 1), (5, "", 1), (0, "", 1), (9, "m", 1), (2, "m7", 1), (7, "7sus4", 1),
                                                   (7, "7", 1)]},
    # il balcanico: la frigia di dominante (I, bII, iv, bvii) e la minore armonica (core.balcanico)
    "balkan_hijaz": {"mode": "major", "flats": True, "chords": [(0, "", 2), (1, "", 1), (0, "", 1), (0, "", 1), (10, "m", 1), (1, "", 1), (0, "", 1)]},
    "balkan_brass": {"mode": "major", "flats": True, "chords": [(0, "", 2), (5, "m", 2), (0, "", 1), (1, "", 1), (0, "", 2)]},
    "balkan_fall": {"mode": "major", "flats": True, "chords": [(0, "", 1), (5, "m", 1), (0, "", 2), (5, "m", 1), (10, "m", 1), (1, "", 1), (0, "", 1)]},
    "balkan_vamp": {"mode": "major", "flats": True, "chords": [(0, "", 3), (1, "", 1)]},
    "balkan_sirba": {"mode": "minor", "flats": True, "chords": [(0, "m", 2), (5, "m", 1), (0, "m", 1), (5, "m", 1), (0, "m", 1), (7, "7", 1), (0, "m", 1)]},
    "balkan_kolo": {"mode": "minor", "flats": True, "chords": [(0, "m", 1), (7, "7", 1), (0, "m", 2), (5, "m", 1), (0, "m", 1), (7, "7", 1), (0, "m", 1)]},
    "balkan_dance": {"mode": "minor", "flats": True, "chords": [(0, "m", 1), (10, "", 1), (3, "", 1), (7, "7", 1), (0, "m", 1), (5, "m", 1), (7, "7", 1),
                                                                 (0, "m", 1)]},
    "balkan_vamp_minor": {"mode": "minor", "flats": True, "chords": [(0, "m", 3), (7, "7", 1)]},
    # gli accordi sospesi: Isus4-I-IV-Vsus4
    "sus_rock": {"mode": "major", "chords": [(0, "sus4", 1), (0, "", 1), (5, "", 1), (7, "sus4", 1)]},
    # il jazz modale: un accordo che sta fermo, o che si sposta di un grado e torna
    "modal_dorian": {"mode": "minor", "chords": [(0, "m7", 8)]},
    "modal_dorian_step": {"mode": "minor", "chords": [(0, "m7", 4), (2, "m7", 2), (0, "m7", 2)]},
    "modal_dorian_fall": {"mode": "minor", "chords": [(0, "m7", 4), (10, "maj7", 2), (0, "m7", 2)]},
    "modal_lydian": {"mode": "major", "chords": [(0, "maj7", 4), (2, "", 2), (0, "maj7", 2)]},
    "modal_lydian_still": {"mode": "major", "chords": [(0, "maj7", 8)]},
    # il blues acustico: i giri di dodici e di otto battute, anche con le dominanti in fila del ragtime
    "delta_twelve": {"mode": "major", "chords": [(0, "7", 4), (5, "7", 2), (0, "7", 2), (7, "7", 1), (5, "7", 1), (0, "7", 2)]},
    "delta_quick": {"mode": "major", "chords": [(0, "7", 1), (5, "7", 1), (0, "7", 2), (5, "7", 2), (0, "7", 2), (7, "7", 1), (5, "7", 1), (0, "7", 2)]},
    "delta_still": {"mode": "major", "chords": [(0, "7", 4), (5, "7", 1), (0, "7", 3), (7, "7", 2), (0, "7", 2)]},
    "delta_eight": {"mode": "major", "chords": [(0, "7", 1), (7, "7", 1), (5, "7", 2), (0, "7", 1), (7, "7", 1), (0, "7", 2)]},
    "delta_turn": {"mode": "major", "chords": [(0, "7", 4)]},
    "delta_minor_twelve": {"mode": "minor", "chords": [(0, "m7", 4), (5, "m7", 2), (0, "m7", 2), (8, "7", 1), (7, "7", 1), (0, "m7", 2)]},
    "delta_minor_eight": {"mode": "minor", "chords": [(0, "m7", 2), (5, "m7", 2), (0, "m7", 1), (7, "7", 1), (0, "m7", 2)]},
    "delta_minor_turn": {"mode": "minor", "chords": [(0, "m7", 4)]},
    "country_twelve": {"mode": "major", "chords": [(0, "", 3), (0, "7", 1), (5, "7", 2), (0, "", 2), (7, "7", 1), (5, "7", 1), (0, "", 2)]},
    "ragtime_twelve": {"mode": "major", "chords": [(0, "", 3), (0, "7", 1), (5, "", 2), (0, "", 1), (9, "7", 1), (2, "7", 1), (7, "7", 1), (0, "", 2)]},
    "country_eight": {"mode": "major", "chords": [(0, "", 1), (7, "7", 1), (5, "7", 2), (0, "", 1), (7, "7", 1), (0, "", 2)]},
    "ragtime_eight": {"mode": "major", "chords": [(0, "", 2), (9, "7", 1), (2, "7", 1), (7, "7", 2), (0, "", 2)]},
    "country_turn": {"mode": "major", "chords": [(0, "", 1), (5, "7", 1), (0, "", 1), (7, "7", 1)]},
    "minor_twelve": {"mode": "minor", "chords": [(0, "m", 4), (5, "m", 2), (0, "m", 2), (7, "7", 1), (5, "m", 1), (0, "m", 2)]},
    "minor_eight": {"mode": "minor", "chords": [(0, "m", 2), (5, "m", 2), (0, "m", 1), (7, "7", 1), (0, "m", 2)]},
    "minor_turn": {"mode": "minor", "chords": [(0, "m", 1), (5, "m", 1), (0, "m", 1), (7, "7", 1)]},
    # il folk: le ballate di tradizione, col settimo grado abbassato
    "folk_ballad": {"mode": "major", "chords": [(0, "", 2), (5, "", 1), (0, "", 1), (0, "", 1), (9, "m", 1), (7, "", 1), (0, "", 1)]},
    "folk_walk": {"mode": "major", "chords": [(0, "", 1), (4, "m", 1), (5, "", 1), (0, "", 1), (9, "m", 1), (5, "", 1), (7, "", 1), (0, "", 1)]},
    "folk_mixolydian": {"mode": "major", "flats": True, "chords": [(0, "", 2), (10, "", 1), (0, "", 1), (0, "", 1), (5, "", 1), (7, "", 1), (0, "", 1)]},
    "folk_refrain": {"mode": "major", "chords": [(5, "", 1), (0, "", 1), (7, "", 1), (0, "", 1), (5, "", 1), (0, "", 1), (7, "", 1), (0, "", 1)]},
    "folk_open_refrain": {"mode": "major", "chords": [(0, "", 1), (5, "", 1), (0, "", 1), (7, "", 1), (9, "m", 1), (5, "", 1), (7, "", 1), (0, "", 1)]},
    "folk_dorian": {"mode": "minor", "chords": [(0, "m", 2), (10, "", 1), (0, "m", 1), (3, "", 1), (10, "", 1), (7, "m", 1), (0, "m", 1)]},
    "folk_lament": {"mode": "minor", "chords": [(0, "m", 1), (8, "", 1), (10, "", 1), (0, "m", 1), (5, "m", 1), (0, "m", 1), (10, "", 1), (0, "m", 1)]},
    "folk_road": {"mode": "minor", "chords": [(0, "m", 1), (10, "", 1), (0, "m", 2), (3, "", 1), (10, "", 1), (0, "m", 2)]},
    "folk_dark_refrain": {"mode": "minor", "chords": [(3, "", 1), (10, "", 1), (0, "m", 2), (8, "", 1), (10, "", 1), (0, "m", 2)]},
    "folk_light_refrain": {"mode": "minor", "chords": [(0, "m", 1), (3, "", 1), (10, "", 1), (0, "m", 1), (8, "", 1), (3, "", 1), (7, "m", 1), (0, "m", 1)]},
    # la sinfonica classica: i periodi di otto battute, la progressione per quinte e il pedale dello sviluppo, le cadenze della coda
    "symph_period": {"mode": "major", "chords": [(0, "", 2), (7, "7", 2), (0, "", 1), (5, "", 1), (7, "7", 1), (0, "", 1)]},
    "symph_gallant": {"mode": "major", "chords": [(0, "", 1), (7, "7", 1), (0, "", 1), (5, "", 1), (0, "", 1), (2, "m", 1), (7, "7", 1), (0, "", 1)]},
    "symph_hymn": {"mode": "major", "chords": [(0, "", 1), (5, "", 1), (7, "7", 1), (0, "", 1), (9, "m", 1), (2, "m", 1), (7, "7", 1), (0, "", 1)]},
    "symph_song": {"mode": "major", "chords": [(0, "", 1), (5, "", 1), (7, "7", 1), (0, "", 1), (0, "", 1), (2, "m", 1), (7, "7", 1), (0, "", 1)]},
    "symph_answer": {"mode": "major", "chords": [(0, "", 1), (2, "m", 1), (7, "7", 1), (0, "", 1), (5, "", 1), (0, "", 1), (7, "7", 1), (0, "", 1)]},
    "symph_storm": {"mode": "minor", "chords": [(0, "m", 2), (7, "7", 2), (0, "m", 1), (5, "m", 1), (7, "7", 1), (0, "m", 1)]},
    "symph_sigh": {"mode": "minor", "chords": [(0, "m", 1), (5, "m", 1), (7, "7", 1), (0, "m", 1), (8, "", 1), (5, "m", 1), (7, "7", 1), (0, "m", 1)]},
    "symph_sequence": {"mode": "minor", "chords": [(0, "m", 1), (5, "m", 1), (10, "7", 1), (3, "", 1), (8, "", 1), (5, "m", 1), (7, "7", 2)]},
    "symph_pedal": {"mode": "minor", "chords": [(0, "m", 1), (7, "7", 1), (0, "m", 1), (8, "", 1), (5, "m", 1), (0, "m", 1), (7, "7", 2)]},
    "symph_call": {"mode": "major", "chords": [(0, "", 2), (7, "7", 2)]},
    "symph_call_minor": {"mode": "minor", "chords": [(0, "m", 2), (7, "7", 2)]},
    # le scene del cinema muto (core.scene)
    "scene_chase": {"mode": "minor", "chords": [(0, "m", 2), (5, "m", 1), (7, "7", 1), (0, "m", 1), (8, "", 1), (7, "7", 1), (0, "m", 1)]},
    "scene_mystery": {"mode": "minor", "flats": True, "chords": [(0, "m", 2), (1, "", 1), (0, "m", 1), (5, "m", 1), (0, "m", 1), (7, "7", 1), (0, "m", 1)]},
    "scene_storm": {"mode": "minor", "chords": [(0, "m", 1), (11, "dim7", 1), (0, "m", 1), (7, "7", 1), (8, "", 1), (5, "m", 1), (7, "7", 1), (0, "m", 1)]},
    "scene_love": {"mode": "major", "chords": [(0, "", 1), (9, "m", 1), (5, "", 1), (5, "m", 1), (0, "", 1), (2, "m7", 1), (7, "7", 1), (0, "", 1)]},
    "scene_triumph": {"mode": "major", "chords": [(0, "", 1), (5, "", 1), (0, "", 1), (7, "", 1), (9, "m", 1), (5, "", 1), (7, "7", 1), (0, "", 1)]},
    "symph_coda": {"mode": "major", "chords": [(0, "", 1), (7, "7", 1), (0, "", 2)]},
    # il quartetto, il concerto barocco, il notturno (core.quartetto, core.concerto, core.notturno)
    "quartet_period": {"mode": "major", "chords": [(0, "", 1), (5, "", 1), (0, "", 1), (7, "7", 1), (0, "", 1), (2, "m", 1), (7, "7", 1), (0, "", 1)]},
    "quartet_gallant": {"mode": "major", "chords": [(0, "", 2), (7, "7", 1), (0, "", 1), (9, "m", 1), (5, "", 1), (7, "7", 1), (0, "", 1)]},
    "quartet_hunt": {"mode": "major", "chords": [(0, "", 2), (7, "7", 1), (0, "", 2), (2, "m", 1), (7, "7", 1), (0, "", 1)]},
    "quartet_shade": {"mode": "minor", "chords": [(0, "m", 2), (7, "7", 1), (0, "m", 1), (8, "", 1), (5, "m", 1), (7, "7", 1), (0, "m", 1)]},
    "quartet_sigh": {"mode": "minor", "chords": [(0, "m", 1), (5, "m", 1), (0, "m", 1), (7, "7", 1), (0, "m", 1), (8, "", 1), (7, "7", 1), (0, "m", 1)]},
    "quartet_song": {"mode": "major", "chords": [(0, "", 1), (9, "m", 1), (2, "m", 1), (7, "7", 1), (0, "", 1), (5, "", 1), (7, "7", 1), (0, "", 1)]},
    "quartet_grace": {"mode": "major", "chords": [(0, "", 1), (7, "7", 1), (9, "m", 1), (5, "", 1), (0, "", 1), (7, "7", 2), (0, "", 1)]},
    "quartet_talk": {"mode": "minor", "chords": [(0, "m", 1), (5, "m", 1), (7, "7", 1), (8, "", 1), (5, "m", 1), (0, "m", 1), (7, "7", 2)]},
    "quartet_close": {"mode": "minor", "chords": [(0, "m", 1), (7, "7", 1), (0, "m", 2)]},
    "concerto_tutti": {"mode": "major", "chords": [(0, "", 1), (7, "", 1), (0, "", 1), (5, "", 1), (7, "7", 1), (0, "", 1), (7, "7", 1), (0, "", 1)]},
    "concerto_steps": {"mode": "major", "chords": [(0, "", 1), (7, "", 1), (9, "m", 1), (4, "m", 1), (5, "", 1), (0, "", 1), (7, "7", 1), (0, "", 1)]},
    "concerto_solo": {"mode": "major", "chords": [(0, "", 2), (9, "m", 1), (2, "m", 1), (7, "7", 1), (0, "", 1), (7, "7", 1), (0, "", 1)]},
    "concerto_chain": {"mode": "major", "chords": [(0, "", 1), (5, "", 1), (11, "dim", 1), (4, "m", 1), (9, "m", 1), (2, "m", 1), (7, "7", 1), (0, "", 1)]},
    "concerto_light": {"mode": "major", "chords": [(0, "", 1), (5, "", 1), (7, "7", 1), (0, "", 1), (9, "m", 1), (2, "m", 1), (7, "", 1), (0, "", 1)]},
    "concerto_minor_tutti": {"mode": "minor", "chords": [(0, "m", 1), (7, "7", 1), (0, "m", 1), (5, "m", 1), (10, "", 1), (3, "", 1), (7, "7", 1), (0, "m", 1)]},
    "concerto_dark": {"mode": "minor", "chords": [(0, "m", 1), (10, "", 1), (8, "", 1), (7, "7", 1), (0, "m", 1), (5, "m", 1), (7, "7", 1), (0, "m", 1)]},
    "concerto_minor_solo": {"mode": "minor", "chords": [(0, "m", 2), (5, "m", 1), (7, "7", 1), (0, "m", 1), (8, "", 1), (7, "7", 1), (0, "m", 1)]},
    "concerto_dark_chain": {"mode": "minor", "chords": [(0, "m", 1), (5, "m", 1), (10, "", 1), (3, "", 1), (8, "", 1), (2, "dim", 1), (7, "7", 1), (0, "m", 1)]},
    "concerto_cadence": {"mode": "major", "chords": [(5, "", 1), (7, "7", 1), (0, "", 2)]},
    "concerto_minor_cadence": {"mode": "minor", "chords": [(5, "m", 1), (7, "7", 1), (0, "m", 2)]},
    "nocturne_song": {"mode": "major", "chords": [(0, "", 1), (9, "7", 1), (2, "m", 1), (7, "7", 1), (0, "", 1), (5, "", 1), (7, "7", 1), (0, "", 1)]},
    "nocturne_moon": {"mode": "major", "chords": [(0, "", 1), (7, "7", 1), (0, "", 1), (5, "", 1), (5, "m", 1), (0, "", 1), (7, "7", 1), (0, "", 1)]},
    "nocturne_lake": {"mode": "major", "chords": [(0, "", 1), (4, "m", 1), (5, "", 1), (0, "", 1), (9, "m", 1), (2, "m", 1), (7, "7", 1), (0, "", 1)]},
    "nocturne_night": {"mode": "minor", "chords": [(0, "m", 1), (5, "m", 1), (7, "7", 1), (0, "m", 1), (8, "", 1), (3, "", 1), (7, "7", 1), (0, "m", 1)]},
    "nocturne_shadow": {"mode": "minor", "flats": True, "chords": [(0, "m", 1), (8, "", 1), (1, "", 1), (7, "7", 1), (0, "m", 1), (5, "m", 1), (7, "7", 1), (0, "m", 1)]},
    "nocturne_veil": {"mode": "minor", "chords": [(0, "m", 1), (10, "7", 1), (3, "", 1), (7, "7", 1), (0, "m", 1), (5, "m", 1), (7, "7", 1), (0, "m", 1)]},
    "nocturne_dawn": {"mode": "major", "chords": [(0, "", 1), (5, "", 1), (0, "", 1), (7, "7", 1), (9, "m", 1), (5, "", 1), (7, "7", 1), (0, "", 1)]},
    "nocturne_close": {"mode": "major", "chords": [(0, "", 1), (5, "m", 1), (0, "", 2)]},
    # il reel, il tango, la canzone napoletana (core.reel, core.tango, core.napoletana)
    "reel_home": {"mode": "major", "chords": [(0, "", 3), (7, "", 1), (0, "", 1), (5, "", 1), (7, "", 1), (0, "", 1)]},
    "reel_swing": {"mode": "major", "chords": [(0, "", 1), (5, "", 1), (0, "", 1), (7, "", 1), (0, "", 1), (5, "", 1), (7, "", 1), (0, "", 1)]},
    "reel_down": {"mode": "major", "flats": True, "chords": [(0, "", 2), (10, "", 2), (0, "", 1), (5, "", 1), (10, "", 1), (0, "", 1)]},
    "reel_high": {"mode": "major", "chords": [(0, "", 1), (9, "m", 1), (5, "", 1), (7, "", 1), (0, "", 1), (5, "", 1), (7, "", 1), (0, "", 1)]},
    "reel_lift": {"mode": "major", "chords": [(0, "", 2), (2, "m", 1), (7, "", 1), (0, "", 1), (5, "", 1), (7, "", 1), (0, "", 1)]},
    "reel_dorian": {"mode": "minor", "chords": [(0, "m", 2), (10, "", 2), (0, "m", 2), (10, "", 1), (0, "m", 1)]},
    "reel_dark": {"mode": "minor", "chords": [(0, "m", 1), (10, "", 1), (0, "m", 1), (10, "", 1), (0, "m", 1), (3, "", 1), (10, "", 1), (0, "m", 1)]},
    "reel_minor_high": {"mode": "minor", "chords": [(0, "m", 1), (3, "", 2), (10, "", 1), (0, "m", 2), (10, "", 1), (0, "m", 1)]},
    "reel_close": {"mode": "major", "chords": [(0, "", 1), (5, "", 1), (7, "", 1), (0, "", 1)]},
    "reel_minor_close": {"mode": "minor", "chords": [(0, "m", 1), (10, "", 2), (0, "m", 1)]},
    "tango_first": {"mode": "minor", "chords": [(0, "m", 2), (7, "7", 2), (0, "7", 1), (5, "m", 1), (7, "7", 1), (0, "m", 1)]},
    "tango_descent": {"mode": "minor", "chords": [(0, "m", 1), (10, "7", 1), (8, "", 1), (7, "7", 1), (5, "m", 1), (0, "m", 1), (7, "7", 1), (0, "m", 1)]},
    "tango_song": {"mode": "minor", "chords": [(5, "m", 1), (0, "m", 1), (7, "7", 1), (0, "m", 1), (5, "m", 1), (0, "m", 1), (7, "7", 1), (0, "m", 1)]},
    "tango_light": {"mode": "minor", "chords": [(8, "", 1), (3, "", 1), (7, "7", 1), (0, "m", 1), (5, "m", 1), (0, "m", 1), (7, "7", 1), (0, "m", 1)]},
    "tango_trio": {"mode": "major", "chords": [(0, "", 2), (7, "7", 2), (2, "m", 1), (7, "7", 2), (0, "", 1)]},
    "tango_trio_soft": {"mode": "major", "chords": [(0, "", 1), (1, "dim7", 1), (2, "m", 1), (7, "7", 1), (0, "", 1), (9, "7", 1), (7, "7", 1), (0, "", 1)]},
    "tango_bright": {"mode": "major", "chords": [(0, "", 2), (7, "7", 2), (0, "7", 1), (5, "", 1), (7, "7", 1), (0, "", 1)]},
    "tango_bright_song": {"mode": "major", "chords": [(5, "", 1), (0, "", 1), (7, "7", 1), (0, "", 1), (5, "", 1), (5, "m", 1), (7, "7", 1), (0, "", 1)]},
    "tango_close": {"mode": "minor", "chords": [(0, "m", 1), (5, "m", 1), (7, "7", 1), (0, "m", 1)]},
    "tango_bright_close": {"mode": "major", "chords": [(0, "", 1), (5, "", 1), (7, "7", 1), (0, "", 1)]},
    "tango_fate": {"mode": "minor", "plain": True, "chords": [(0, "m", 1), (8, "7", 1), (7, "7", 1), (0, "m", 1), (5, "m", 1), (0, "m", 1), (2, "7", _HALF), (7, "7", _HALF), (0, "m", 1)]},
    "tango_shade": {"mode": "minor", "flats": True, "plain": True, "chords": [(0, "m", 1), (0, "7", 1), (5, "m", 1), (1, "", 1), (0, "m", 1), (5, "m", 1), (7, "7", 1), (0, "m", 1)]},
    "naples_serenade": {"mode": "major", "plain": True, "chords": [(0, "", 1), (9, "7", 1), (2, "m", 1), (7, "7", 1), (0, "", 1), (5, "m", 1), (0, "", _HALF), (7, "7", _HALF), (0, "", 1)]},
    "naples_high": {"mode": "major", "plain": True, "chords": [(5, "", 1), (5, "m", 1), (0, "", 1), (9, "7", 1), (2, "7", 1), (7, "7", 1), (0, "", 2)]},
    "naples_moon": {"mode": "minor", "flats": True, "plain": True, "chords": [(0, "m", 1), (5, "m", 1), (7, "7", 1), (0, "m", 1), (1, "", 1), (0, "m", 1), (7, "7", 1), (0, "m", 1)]},
    "flam_lament": {"mode": "minor", "plain": True, "chords": [(7, "", 1), (8, "", 2), (7, "", 1), (0, "m", 1), (10, "", 1), (8, "", 1), (7, "", 1)]},
    "naples_verse": {"mode": "minor", "chords": [(0, "m", 2), (5, "m", 1), (0, "m", 1), (5, "m", 1), (0, "m", 1), (7, "7", 1), (0, "m", 1)]},
    "naples_sigh": {"mode": "minor", "flats": True, "chords": [(0, "m", 2), (5, "m", 1), (0, "m", 1), (1, "", 1), (0, "m", 1), (7, "7", 1), (0, "m", 1)]},
    "naples_sea": {"mode": "major", "chords": [(0, "", 1), (7, "7", 2), (0, "", 1), (5, "", 1), (0, "", 1), (7, "7", 1), (0, "", 1)]},
    "naples_boat": {"mode": "major", "chords": [(0, "", 1), (2, "m", 1), (7, "7", 1), (0, "", 2), (5, "", 1), (7, "7", 1), (0, "", 1)]},
    "naples_refrain": {"mode": "major", "chords": [(0, "", 2), (5, "", 1), (5, "m", 1), (0, "", 1), (2, "m", 1), (7, "7", 1), (0, "", 1)]},
    "naples_open": {"mode": "major", "chords": [(0, "", 1), (7, "7", 1), (0, "", 2), (5, "", 1), (0, "", 1), (7, "7", 1), (0, "", 1)]},
    "naples_close": {"mode": "major", "chords": [(0, "", 1), (2, "m", 1), (7, "7", 1), (0, "", 1)]},
    "naples_minor_call": {"mode": "minor", "chords": [(5, "m", 1), (0, "m", 1), (7, "7", 1), (0, "m", 1)]},
    # ragtime, klezmer, gospel, flamenco, rumba, salsa (core.ragtime, core.klezmer, core.gospel, core.flamenco, core.salsa)
    "rag_home": {"mode": "major", "chords": [(0, "", 1), (5, "", 1), (0, "", 1), (7, "7", 1), (0, "", 1), (2, "7", 1), (7, "7", 1), (0, "", 1)]},
    "rag_circle": {"mode": "major", "chords": [(0, "", 2), (9, "7", 2), (2, "7", 2), (7, "7", 1), (0, "", 1)]},
    "rag_bright": {"mode": "major", "chords": [(0, "", 2), (7, "7", 2), (0, "", 1), (9, "7", 1), (2, "7", 1), (7, "7", 1)]},
    "rag_turn": {"mode": "major", "chords": [(7, "7", 2), (0, "", 2), (2, "7", 1), (7, "7", 2), (0, "", 1)]},
    "rag_dim": {"mode": "major", "chords": [(5, "", 1), (6, "dim7", 1), (0, "", 1), (9, "7", 1), (2, "7", 1), (7, "7", 1), (0, "", 2)]},
    "rag_trio": {"mode": "major", "chords": [(0, "", 2), (2, "m", 1), (7, "7", 1), (0, "", 1), (2, "7", 1), (7, "7", 1), (0, "", 1)]},
    "rag_trio_soft": {"mode": "major", "chords": [(0, "", 1), (0, "7", 1), (5, "", 1), (5, "m", 1), (0, "", 1), (9, "7", 1), (7, "7", 1), (0, "", 1)]},
    "rag_finish": {"mode": "major", "chords": [(5, "", 2), (0, "", 1), (9, "7", 1), (2, "7", 2), (7, "7", 1), (0, "", 1)]},
    "rag_minor": {"mode": "minor", "chords": [(0, "m", 2), (7, "7", 1), (0, "m", 1), (5, "m", 1), (0, "m", 1), (7, "7", 1), (0, "m", 1)]},
    "rag_minor_down": {"mode": "minor", "chords": [(0, "m", 1), (7, "7", 1), (0, "m", 1), (8, "", 1), (5, "m", 1), (0, "m", 1), (7, "7", 1), (0, "m", 1)]},
    "rag_minor_turn": {"mode": "minor", "chords": [(3, "", 1), (10, "7", 1), (3, "", 1), (7, "7", 1), (0, "m", 1), (5, "m", 1), (7, "7", 1), (0, "m", 1)]},
    "rag_close": {"mode": "major", "chords": [(0, "", 1), (2, "7", 1), (7, "7", 1), (0, "", 1)]},
    "klez_home": {"mode": "minor", "chords": [(7, "", 3), (0, "m", 1), (7, "", 2), (5, "m", 1), (7, "", 1)]},
    "klez_sway": {"mode": "minor", "chords": [(7, "", 2), (5, "m", 1), (7, "", 1), (0, "m", 1), (5, "m", 1), (7, "", 2)]},
    "klez_dance": {"mode": "minor", "chords": [(0, "m", 2), (5, "m", 1), (0, "m", 1), (7, "", 1), (0, "m", 1), (5, "m", 1), (7, "", 1)]},
    "klez_minor": {"mode": "minor", "chords": [(0, "m", 1), (5, "m", 1), (0, "m", 1), (7, "", 1), (0, "m", 1), (5, "m", 2), (7, "", 1)]},
    "klez_light": {"mode": "minor", "chords": [(3, "", 2), (10, "7", 1), (3, "", 1), (3, "", 1), (5, "m", 1), (0, "m", 1), (7, "", 1)]},
    "klez_close": {"mode": "minor", "chords": [(0, "m", 1), (5, "m", 1), (7, "", 2)]},
    "klez_bright": {"mode": "major", "chords": [(0, "", 3), (7, "7", 1), (0, "", 1), (5, "m", 1), (7, "7", 1), (0, "", 1)]},
    "klez_bright_dance": {"mode": "major", "chords": [(0, "", 2), (5, "m", 2), (0, "", 1), (5, "m", 1), (7, "7", 1), (0, "", 1)]},
    "klez_bright_third": {"mode": "major", "chords": [(9, "m", 2), (4, "7", 1), (9, "m", 1), (2, "m", 1), (9, "m", 1), (7, "7", 1), (0, "", 1)]},
    "gospel_walk": {"mode": "major", "chords": [(0, "", 1), (0, "7", 1), (5, "", 1), (6, "dim7", 1), (0, "", 1), (2, "7", 1), (7, "7", 1), (0, "", 1)]},
    "gospel_river": {"mode": "major", "chords": [(0, "", 2), (5, "", 1), (0, "", 1), (0, "", 1), (9, "m", 1), (7, "7", 1), (0, "", 1)]},
    "gospel_circle": {"mode": "major", "chords": [(0, "", 1), (4, "7", 1), (9, "m", 1), (0, "7", 1), (5, "", 1), (0, "", 1), (7, "7", 1), (0, "", 1)]},
    "gospel_lift": {"mode": "major", "chords": [(5, "", 2), (0, "", 1), (9, "7", 1), (2, "m7", 1), (7, "7", 1), (5, "", 1), (0, "", 1)]},
    "gospel_shout": {"mode": "major", "chords": [(0, "", 1), (5, "", 1), (0, "", 1), (0, "7", 1), (5, "", 1), (6, "dim7", 1), (7, "7", 1), (0, "", 1)]},
    "gospel_minor": {"mode": "minor", "chords": [(0, "m", 2), (5, "m", 1), (0, "m", 1), (0, "m", 1), (8, "", 1), (7, "7", 1), (0, "m", 1)]},
    "gospel_minor_river": {"mode": "minor", "chords": [(0, "m", 1), (5, "m", 1), (0, "m", 2), (5, "m", 1), (0, "m", 1), (7, "7", 1), (0, "m", 1)]},
    "gospel_minor_lift": {"mode": "minor", "chords": [(3, "", 1), (10, "", 1), (0, "m", 2), (5, "m", 1), (0, "m", 1), (7, "7", 1), (0, "m", 1)]},
    "gospel_amen": {"mode": "major", "chords": [(0, "", 1), (7, "7", 1), (5, "", 1), (0, "", 1)]},
    "gospel_minor_amen": {"mode": "minor", "chords": [(0, "m", 1), (7, "7", 1), (5, "m", 1), (0, "m", 1)]},
    "flam_home": {"mode": "minor", "chords": [(7, "", 2), (8, "", 1), (7, "", 1), (0, "m", 1), (10, "", 1), (8, "", 1), (7, "", 1)]},
    "flam_fall": {"mode": "minor", "chords": [(0, "m", 2), (10, "", 2), (8, "", 2), (7, "", 2)]},
    "flam_song": {"mode": "minor", "chords": [(10, "7", 1), (3, "", 1), (5, "m", 1), (0, "m", 1), (10, "7", 1), (3, "", 1), (8, "", 1), (7, "", 1)]},
    "flam_deep": {"mode": "minor", "chords": [(5, "m", 2), (0, "m", 2), (10, "", 1), (8, "", 1), (7, "", 2)]},
    "flam_close": {"mode": "minor", "chords": [(5, "m", 1), (0, "m", 1), (8, "", 1), (7, "", 1)]},
    "flam_joy": {"mode": "major", "chords": [(0, "", 2), (7, "7", 2), (7, "7", 2), (0, "", 2)]},
    "flam_joy_song": {"mode": "major", "chords": [(5, "", 1), (0, "", 1), (7, "7", 2), (5, "", 1), (0, "", 1), (7, "7", 1), (0, "", 1)]},
    "rumba_fall": {"mode": "minor", "chords": [(0, "m", 1), (10, "", 1), (8, "", 1), (7, "", 1), (0, "m", 2), (8, "", 1), (7, "", 1)]},
    "rumba_night": {"mode": "minor", "chords": [(0, "m", 1), (5, "m", 1), (10, "7", 1), (3, "", 1), (5, "m", 1), (0, "m", 1), (8, "", 1), (7, "", 1)]},
    "rumba_song": {"mode": "minor", "chords": [(5, "m", 1), (10, "7", 1), (3, "", 1), (8, "", 1), (5, "m", 1), (0, "m", 1), (8, "", 1), (7, "", 1)]},
    "rumba_open": {"mode": "minor", "chords": [(8, "", 1), (7, "", 1), (0, "m", 1), (3, "", 1), (5, "m", 1), (0, "m", 1), (8, "", 1), (7, "", 1)]},
    "rumba_sun": {"mode": "major", "chords": [(0, "", 1), (5, "", 1), (7, "7", 2), (0, "", 1), (5, "", 1), (7, "7", 1), (0, "", 1)]},
    "rumba_walk": {"mode": "major", "chords": [(0, "", 1), (9, "m", 1), (2, "m", 1), (7, "7", 1), (0, "", 1), (9, "m", 1), (7, "7", 1), (0, "", 1)]},
    "rumba_party": {"mode": "major", "chords": [(5, "", 1), (7, "7", 1), (0, "", 1), (9, "m", 1), (5, "", 1), (7, "7", 1), (0, "", 2)]},
    "salsa_sun": {"mode": "major", "chords": [(0, "", 2), (2, "m7", 2), (7, "7", 2), (0, "", 2)]},
    "salsa_garden": {"mode": "major", "chords": [(0, "", 1), (9, "7", 1), (2, "m7", 1), (7, "7", 1), (0, "", 1), (5, "", 1), (7, "7", 1), (0, "", 1)]},
    "salsa_coro": {"mode": "major", "chords": [(5, "", 1), (7, "7", 1), (0, "", 1), (9, "7", 1), (2, "m7", 1), (7, "7", 1), (0, "", 2)]},
    "salsa_close": {"mode": "major", "chords": [(0, "", 1), (2, "m7", 1), (7, "7", 1), (0, "", 1)]},
    "salsa_street": {"mode": "minor", "chords": [(0, "m7", 2), (5, "m7", 2), (7, "7", 2), (0, "m7", 2)]},
    "salsa_harbor": {"mode": "minor", "chords": [(0, "m7", 1), (5, "m7", 1), (10, "7", 1), (3, "maj7", 1), (8, "maj7", 1), (5, "m7", 1), (7, "7", 1), (0, "m7", 1)]},
    "salsa_minor_coro": {"mode": "minor", "chords": [(5, "m7", 1), (10, "7", 1), (3, "maj7", 1), (8, "maj7", 1), (5, "m7", 1), (7, "7", 1), (0, "m7", 2)]},
    "salsa_minor_vamp": {"mode": "minor", "chords": [(0, "m7", 1), (5, "m7", 1), (7, "7", 1), (5, "m7", 1)]},
    "salsa_minor_close": {"mode": "minor", "chords": [(0, "m7", 1), (5, "m7", 1), (7, "7", 1), (0, "m7", 1)]},
    # i giri col passo dei brani antichi, che cambiano accordo anche a meta' battuta
    "rag_stroll": {"mode": "major", "chords": [(0, "", 1), (7, "7", 1), (0, "", _HALF), (0, "7", _HALF), (5, "", 1), (0, "", _HALF), (9, "7", _HALF), (2, "7", _HALF), (7, "7", _HALF), (0, "", 2)]},
    "rag_answer": {"mode": "major", "chords": [(7, "7", 1), (0, "", 1), (7, "7", 1), (0, "", _HALF), (0, "7", _HALF), (5, "", _HALF), (6, "dim7", _HALF), (0, "", _HALF), (9, "7", _HALF), (2, "7", _HALF), (7, "7", _HALF), (0, "", 1)]},
    "rag_trio_song": {"mode": "major", "chords": [(0, "", 1), (0, "", _HALF), (0, "7", _HALF), (5, "", 1), (0, "", 1), (5, "", _HALF), (5, "m", _HALF), (0, "", _HALF), (9, "7", _HALF), (2, "7", _HALF), (7, "7", _HALF), (0, "", 1)]},
    "gospel_home": {"mode": "major", "chords": [(0, "", _HALF), (5, "", _HALF), (0, "", 1), (0, "", _HALF), (9, "m", _HALF), (7, "7", 1), (0, "", _HALF), (0, "7", _HALF), (5, "", _HALF), (6, "dim7", _HALF), (0, "", _HALF), (7, "7", _HALF), (0, "", 1)]},
    "gospel_plea": {"mode": "major", "chords": [(5, "", 1), (0, "", _HALF), (9, "m", _HALF), (5, "", 1), (0, "", 1), (5, "", _HALF), (6, "dim7", _HALF), (0, "", _HALF), (9, "7", _HALF), (2, "7", _HALF), (7, "7", _HALF), (0, "", 1)]},
    "gospel_minor_walk": {"mode": "minor", "chords": [(0, "m", _HALF), (5, "m", _HALF), (0, "m", 1), (5, "m", 1), (0, "m", 1), (8, "", _HALF), (5, "m", _HALF), (0, "m", 1), (7, "7", 1), (0, "m", 1)]},
    "klez_turns": {"mode": "minor", "chords": [(0, "m", 1), (7, "", 1), (0, "m", 1), (5, "m", 1), (0, "m", _HALF), (5, "m", _HALF), (0, "m", 1), (5, "m", _HALF), (0, "m", _HALF), (7, "", 1)]},
    "tango_corner": {"mode": "minor", "chords": [(0, "m", 1), (7, "7", 1), (0, "m", _HALF), (0, "7", _HALF), (5, "m", 1), (0, "m", 1), (10, "7", _HALF), (3, "", _HALF), (7, "7", 1), (0, "m", 1)]},
    "tango_smile": {"mode": "major", "chords": [(0, "", 1), (7, "7", 1), (0, "", 1), (7, "7", 1), (0, "", _HALF), (0, "7", _HALF), (5, "", _HALF), (5, "m", _HALF), (0, "", _HALF), (7, "7", _HALF), (0, "", 1)]},
    "naples_lull": {"mode": "major", "chords": [(0, "", 1), (7, "7", 1), (0, "", _HALF), (2, "m", _HALF), (0, "", _HALF), (7, "7", _HALF), (5, "", 1), (0, "", 1), (7, "7", 1), (0, "", 1)]},
    "naples_tide": {"mode": "minor", "chords": [(0, "m", 1), (5, "m", 1), (0, "m", 1), (5, "m", _HALF), (0, "m", _HALF), (10, "7", _HALF), (3, "", _HALF), (5, "m", _HALF), (0, "m", _HALF), (7, "7", 1), (0, "m", 1)]},
    "nocturne_longing": {"mode": "major", "chords": [(0, "", 1), (9, "7", 1), (2, "m", 1), (7, "7", 1), (4, "7", 1), (9, "m", 1), (2, "m", _HALF), (7, "7", _HALF), (0, "", 1)]},
    "nocturne_dusk": {"mode": "minor", "chords": [(0, "m", 1), (7, "7", 1), (0, "7", 1), (5, "m", 1), (3, "7", _HALF), (8, "", _HALF), (5, "m", 1), (7, "7", 1), (0, "m", 1)]},
    "concerto_spring": {"mode": "major", "chords": [(0, "", _HALF), (7, "", _HALF), (0, "", 1), (0, "", _HALF), (5, "", _HALF), (7, "", 1), (0, "7", _HALF), (5, "", _HALF), (2, "7", _HALF), (7, "", _HALF), (0, "", _HALF), (7, "7", _HALF), (0, "", 1)]},
    "concerto_winter": {"mode": "minor", "chords": [(0, "m", _HALF), (7, "7", _HALF), (0, "m", 1), (5, "m", _HALF), (10, "7", _HALF), (3, "", _HALF), (8, "", _HALF), (2, "dim", _HALF), (7, "7", _HALF), (0, "m", 1), (5, "m", _HALF), (7, "7", _HALF), (0, "m", 1)]},
    "quartet_dialogue": {"mode": "major", "chords": [(0, "", 1), (7, "7", 1), (0, "", 1), (7, "7", 1), (0, "", _HALF), (0, "7", _HALF), (5, "", _HALF), (2, "m", _HALF), (0, "", _HALF), (7, "7", _HALF), (0, "", 1)]},
    "quartet_veil": {"mode": "minor", "chords": [(0, "m", 1), (7, "7", 1), (0, "m", _HALF), (5, "m", _HALF), (7, "7", 1), (0, "m", 1), (8, "", _HALF), (5, "m", _HALF), (0, "m", _HALF), (7, "7", _HALF), (0, "m", 1)]},
    # contati sui pezzi per pianoforte e sui canti con pianoforte dell'Ottocento: dominanti di passaggio e cambi a mezza battuta
    "piano_album": {"mode": "major", "plain": True, "chords": [(0, "", 1), (7, "7", 1), (0, "", 1), (0, "7", _HALF), (5, "", _HALF), (2, "7", 1), (7, "7", 1), (5, "", _HALF), (7, "7", _HALF), (0, "", 1)]},
    "piano_evening": {"mode": "major", "plain": True, "chords": [(0, "", _HALF), (9, "7", _HALF), (2, "m", 1), (7, "7", 1), (0, "", 1), (5, "", _HALF), (5, "m", _HALF), (0, "", _HALF), (9, "7", _HALF), (2, "m", _HALF), (7, "7", _HALF), (0, "", 1)]},
    "piano_letter": {"mode": "minor", "plain": True, "chords": [(0, "m", 1), (5, "m", _HALF), (7, "7", _HALF), (0, "m", 1), (0, "7", _HALF), (5, "m", _HALF), (10, "7", 1), (3, "", 1), (5, "m", _HALF), (7, "7", _HALF), (0, "m", 1)]},
    "piano_rain": {"mode": "minor", "plain": True, "chords": [(0, "m", 1), (8, "", _HALF), (5, "m", _HALF), (0, "m", _HALF), (7, "7", _HALF), (0, "m", 1), (5, "m", 1), (10, "7", _HALF), (3, "", _HALF), (2, "m7b5", _HALF), (7, "7", _HALF), (0, "m", 1)]},
    "ballad_window": {"mode": "major", "plain": True, "chords": [(0, "", _HALF), (7, "", _HALF), (9, "m", _HALF), (0, "7", _HALF), (5, "", 1), (7, "7", 1), (4, "7", 1), (9, "m", 1), (2, "m", _HALF), (7, "7", _HALF), (0, "", 1)]},
    "ballad_promise": {"mode": "major", "plain": True, "chords": [(0, "", 1), (4, "7", 1), (9, "m", _HALF), (0, "7", _HALF), (5, "", 1), (5, "m", 1), (0, "", _HALF), (9, "7", _HALF), (2, "m", _HALF), (7, "7", _HALF), (0, "", 1)]},
    "ballad_harbour": {"mode": "minor", "plain": True, "chords": [(0, "m", 1), (7, "7", 1), (0, "m", _HALF), (0, "7", _HALF), (5, "m", 1), (10, "7", 1), (3, "", 1), (8, "", _HALF), (7, "7", _HALF), (0, "m", 1)]},
    "ballad_farewell": {"mode": "minor", "plain": True, "chords": [(0, "m", _HALF), (8, "", _HALF), (5, "m", 1), (7, "7", 1), (0, "m", 1), (0, "7", _HALF), (5, "m", _HALF), (10, "7", _HALF), (3, "", _HALF), (7, "7", 1), (0, "m", 1)]},
    # contati sui balli antichi, sulle marce e sulle canzoni tradizionali americane
    "country_dust": {"mode": "minor", "plain": True, "chords": [(0, "m", 1), (10, "", _HALF), (0, "m", _HALF), (0, "m", 1), (7, "7", 1), (0, "m", _HALF), (0, "7", _HALF), (5, "m", 1), (0, "m", _HALF), (7, "7", _HALF), (0, "m", 1)]},
    "country_porch": {"mode": "major", "plain": True, "chords": [(0, "", 1), (5, "", _HALF), (0, "", _HALF), (2, "7", 1), (7, "7", 1), (0, "", _HALF), (0, "7", _HALF), (5, "", 1), (0, "", _HALF), (7, "7", _HALF), (0, "", 1)]},
    "country_rails": {"mode": "major", "plain": True, "chords": [(0, "", 1), (0, "7", 1), (5, "", 1), (0, "", 1), (9, "7", 1), (2, "7", _HALF), (7, "7", _HALF), (0, "", _HALF), (5, "", _HALF), (0, "", 1)]},
    "march_dusk": {"mode": "minor", "plain": True, "chords": [(0, "m", 1), (7, "7", _HALF), (0, "m", _HALF), (5, "m", _HALF), (7, "7", _HALF), (0, "m", 1), (10, "7", 1), (3, "", 1), (5, "m", _HALF), (7, "7", _HALF), (0, "m", 1)]},
    "march_parade": {"mode": "major", "plain": True, "chords": [(0, "", 1), (5, "", _HALF), (0, "", _HALF), (7, "7", 1), (0, "", 1), (0, "7", _HALF), (5, "", _HALF), (2, "7", _HALF), (7, "7", _HALF), (0, "", _HALF), (7, "7", _HALF), (0, "", 1)]},
    "minuet_garden": {"mode": "major", "plain": True, "chords": [(0, "", 1), (7, "7", 1), (0, "", 1), (5, "", 1), (0, "", 1), (2, "7", 1), (7, "7", 1), (0, "", 1)]},
    "minuet_mirror": {"mode": "minor", "plain": True, "chords": [(0, "m", 1), (7, "7", 1), (0, "m", 1), (5, "m", 1), (10, "7", 1), (3, "", 1), (7, "7", 1), (0, "m", 1)]},
    "waltz_garland": {"mode": "major", "plain": True, "chords": [(0, "", 1), (0, "7", 1), (5, "", 1), (0, "", 1), (9, "7", 1), (2, "7", 1), (7, "7", 1), (0, "", 1)]},
    "waltz_lamp": {"mode": "major", "plain": True, "chords": [(0, "", 1), (7, "7", 1), (7, "7", 1), (0, "", 1), (0, "7", 1), (5, "", 1), (7, "7", 1), (0, "", 1)]},
    "waltz_river": {"mode": "minor", "plain": True, "chords": [(0, "m", 1), (10, "7", 1), (3, "", 1), (3, "7", 1), (8, "", 1), (5, "m", 1), (7, "7", 1), (0, "m", 1)]},
    "waltz_veil": {"mode": "minor", "plain": True, "chords": [(0, "m", 1), (7, "7", 1), (0, "m", 1), (0, "7", 1), (5, "m", 1), (0, "m", 1), (7, "7", 1), (0, "m", 1)]},
    # contati sulle danze balcaniche con gli accordi scritti (il VII grado, il V minore) e sulle tarantelle antiche
    "balkan_lantern": {"mode": "major", "plain": True, "flats": True, "chords": [(0, "", 2), (10, "m", 1), (0, "", 2), (5, "m", 1), (10, "m", 1), (0, "", 1)]},
    "balkan_bridge": {"mode": "major", "plain": True, "flats": True, "chords": [(0, "", 1), (10, "m", 1), (0, "", 1), (10, "m", 1), (5, "m", 2), (10, "m", 1), (0, "", 1)]},
    "balkan_well": {"mode": "major", "plain": True, "flats": True, "chords": [(5, "m", 1), (0, "", 1), (5, "m", 1), (0, "", 1), (10, "m", 2), (0, "", 2)]},
    "balkan_meadow": {"mode": "minor", "plain": True, "flats": True, "chords": [(0, "m", 2), (10, "", 1), (0, "m", 1), (5, "m", 1), (0, "m", 1), (10, "", 1), (0, "m", 1)]},
    "balkan_mill": {"mode": "minor", "plain": True, "flats": True, "chords": [(0, "m", 1), (7, "m", 1), (0, "m", 1), (7, "m", 1), (3, "", 1), (10, "", 1), (7, "7", 1), (0, "m", 1)]},
    "balkan_candle": {"mode": "minor", "plain": True, "flats": True, "chords": [(0, "m", 2), (0, "7", 1), (5, "m", 1), (7, "7", 2), (0, "m", 2)]},
    "taranta_sun": {"mode": "minor", "plain": True, "chords": [(0, "m", 2), (7, "7", 1), (0, "m", 1), (7, "7", 1), (0, "m", 1), (7, "7", 1), (0, "m", 1)]},
    "taranta_wharf": {"mode": "minor", "plain": True, "chords": [(0, "m", 1), (5, "m", 1), (7, "7", 1), (0, "m", 1), (3, "", 1), (10, "7", 1), (7, "7", 1), (0, "m", 1)]},
    "taranta_square": {"mode": "major", "plain": True, "chords": [(0, "", 2), (7, "7", 1), (0, "", 1), (5, "", 1), (0, "", 1), (7, "7", 1), (0, "", 1)]},
    "taranta_feast": {"mode": "major", "plain": True, "chords": [(0, "", 1), (7, "7", 1), (0, "", 1), (0, "7", 1), (5, "", 1), (0, "", 1), (7, "7", 1), (0, "", 1)]},
}

# Con la variabilita', un accordo puo' "colorarsi" (settima, nona, sus...)
# restando della stessa funzione; la triade maggiore sul quinto grado diventa
# una dominante.
_CHORD_COLORS = {
    "": ["maj7", "add9", "6", "sus2"],
    "m": ["m7", "m9"],
    "7": ["9", "13", "7sus4"],
    "m7": ["m9"],
    "maj7": ["maj9", "6"],
}
_DOMINANT_COLORS = ["7", "9", "7sus4"]
_COLOR_P = 0.5

# Armonia piu' ricca (con la variabilita'): probabilita' moltiplicate per
# 'variability', vedi _enrich_harmony.
_SECONDARY_P = 0.35   # dominante secondaria (o II-V) verso l'accordo successivo
_TRITONE_P = 0.40     # una dominante che scende di quinta -> sostituto di tritono (bII7)
_MINOR_IV_P = 0.50    # in maggiore, il IV prima del I prende in prestito la iv minore
_DOMINANTS = ("7", "9", "13")
_NOT_TARGETS = ("m7b5", "dim", "dim7")
# Gradi (semitoni sopra la tonica) che si preparano con la loro dominante:
# in maggiore I, ii, iii, IV, V, vi; in minore i, III, iv, v/V, VI.
_TONICIZABLE = {"major": (0, 2, 4, 5, 7, 9), "minor": (0, 3, 5, 7, 8)}

# Cadenze finali (vedi _final_cadence): (semitoni sopra la tonica, qualita',
# accordo cromatico da scrivere in bemolle). La prima e' quella usata senza
# variabilita'; le altre sono le alternative.
_CADENCES = {
    "major": [(7, "7", False),       # autentica: V7 - I
              (5, "", False),        # plagale: IV - I ("amen")
              (5, "m6", False),      # plagale minore: iv - I
              (10, "7", True),       # "backdoor": bVII7 - I
              (7, "7sus4", False)],  # V7sus4 - I
    "minor": [(7, "7", False),       # V7 - i
              (5, "m", False),       # iv - i
              (10, "", False)],      # VII - i (eolia)
}
# I giri che non partono dalla tonica (II-V-I, royal road) la affermano solo
# con la dominante: per loro la cadenza e' V7 o il suo sostituto di tritono.
_AUTHENTIC_CADENCES = [(7, "7", False), (1, "7", True)]

_SHARP_ROOTS = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
_FLAT_ROOTS = ["C", "Db", "D", "Eb", "E", "F", "Gb", "G", "Ab", "A", "Bb", "B"]
_FLAT_KEYS = {("F", "major"), ("D", "minor"), ("G", "minor"), ("C", "minor"), ("F", "minor")}


def parse_key(key: str) -> Tuple[int, str, bool]:
    """(tonica 0-11, 'major'/'minor', scrivere le alterazioni come bemolli)
    per una tonalita' come quella del progetto ('C', 'Am', 'F#', 'Bbm'). Do
    maggiore se vuota o illeggibile."""
    m = re.match(r"^\s*([A-Ga-g])([#b]?)\s*(m|min|minor)?\s*$", key or "")
    if not m:
        return 0, "major", False
    letter, accidental, minor = m.groups()
    mode = "minor" if minor else "major"
    tonic = (_SHARP_ROOTS.index(letter.upper()) + {"#": 1, "b": -1}.get(accidental, 0)) % 12
    flats = accidental == "b" or (not accidental and (letter.upper(), mode) in _FLAT_KEYS)
    return tonic, mode, flats


def project_has_chords(project: Project, midi_dir: Optional[str] = None,
                       exclude_track_name: Optional[str] = None, audio: bool = False) -> bool:
    """Vero se almeno una traccia del progetto (tranne 'exclude_track_name',
    se dato) contiene accordi che basso e accompagnamento possono seguire
    (vedi extract_chords_from_track). Con audio=True conta anche una traccia
    audio con delle clip: i suoi accordi si riconoscono solo quando la si
    sceglie come sorgente (vedi core.audio_track_notation), qui non si
    analizza niente."""
    if audio:
        from .audio_track_notation import audio_tracks_with_clips
        if audio_tracks_with_clips(project, exclude_track_name):
            return True
    for track in project.tracks:
        if track.is_audio:
            continue
        if track.instrument.is_percussion or track.name == exclude_track_name:
            continue
        try:
            if extract_chords_from_track(track.text, project.patterns,
                                         default_octave=track.instrument.default_octave,
                                         midi_dir=midi_dir):
                return True
        except (NotationError, ValueError):
            continue  # testo in corso di scrittura: non conta
    return False


def _enrich_harmony(seq: list, mode: str, bar: Fraction, variability: float, rng: random.Random) -> list:
    """Armonia piu' ricca: ogni accordo di 'seq' ([semitoni sopra la tonica,
    qualita', durata in beat, cromatico]) puo', con la variabilita':
    - se e' un IV maggiore seguito dal I, prendere in prestito la iv minore
      (per meta' della sua durata, o tutto se dura meno di una battuta);
    - se e' una dominante che scende di quinta (non la tonica, come il C7
      del blues), diventare il suo sostituto di tritono (Db7 al posto di G7
      in Do);
    - se dura almeno una battuta, lasciare la seconda meta' alla dominante
      secondaria dell'accordo successivo (A7 prima di Dm), o, se dura
      almeno due battute, la sua ultima battuta a un II-V verso di esso.
    Un accordo subisce al massimo una trasformazione."""
    out = []
    for i, (off, quality, dur, chromatic) in enumerate(seq):
        nxt = seq[i + 1] if i + 1 < len(seq) else None
        if (mode == "major" and off == 5 and quality in ("", "maj7", "6", "add9", "sus2")
                and nxt is not None and nxt[0] == 0 and rng.random() < _MINOR_IV_P * variability):
            if dur >= bar:
                out += [[off, quality, dur / 2, chromatic], [5, "m6", dur / 2, False]]
            else:
                out.append([5, "m6", dur, False])
            continue
        if (quality in _DOMINANTS and off != 0 and nxt is not None and (off - nxt[0]) % 12 == 7
                and rng.random() < _TRITONE_P * variability):
            out.append([(off + 6) % 12, "7", dur, True])
            continue
        # l'ultimo accordo si prepara con la sua dominante solo se e' la
        # tonica: un giro che finisce sul V preceduto dal V/V suonerebbe
        # come un cambio di tonalita'
        closing = i + 1 == len(seq) - 1 and nxt[0] != 0 if nxt is not None else False
        if (nxt is not None and not closing and dur >= bar and nxt[0] != off
                and nxt[0] in _TONICIZABLE[mode] and nxt[1] not in _NOT_TARGETS
                and (off - nxt[0]) % 12 != 7 and rng.random() < _SECONDARY_P * variability):
            target, target_minor = nxt[0], nxt[1].startswith("m") and not nxt[1].startswith("maj")
            dominant = [(target + 7) % 12, "7", None, False]
            if dur >= 2 * bar and rng.random() < 0.5:
                two = [(target + 2) % 12, "m7b5" if target_minor else "m7", bar / 2, False]
                out += [[off, quality, dur - bar, chromatic], two, dominant[:2] + [bar / 2, False]]
            else:
                out += [[off, quality, dur / 2, chromatic], dominant[:2] + [dur / 2, False]]
            continue
        out.append([off, quality, dur, chromatic])
    return out


_QUICK_CHANGE_P = 0.5      # (x variabilita') il IV gia' alla seconda battuta
_PASSING_DIM_P = 0.35      # (x variabilita') la sesta battuta: la diminuita di passaggio sul IV diesis (Mi°7 fra Mi b7 e Si b7)


def _blues_enrich(seq: list, mode: str, bar: Fraction, variability: float, rng: random.Random) -> list:
    """Le sostituzioni del 12 battute, che ne tengono lo schema: il "quick change" (le prime quattro battute di tonica
    diventano I-IV-I-I) e, in maggiore, la diminuita di passaggio sulla sesta battuta (IV, #IV°7, poi I). I colori degli
    accordi (none, tredicesime) restano."""
    cycle = 12 * bar
    iv_quality = next((q for off, q, _d, _c in seq if off == 5), "7")
    out, cursor = [], Fraction(0)
    for off, quality, dur, chromatic in seq:
        at = cursor % cycle
        cursor += dur
        if at == 0 and off == 0 and dur == 4 * bar and rng.random() < _QUICK_CHANGE_P * variability:
            out += [[0, quality, bar, chromatic], [5, iv_quality, bar, False], [0, quality, 2 * bar, chromatic]]
            continue
        if (mode == "major" and at == 4 * bar and off == 5 and dur == 2 * bar
                and rng.random() < _PASSING_DIM_P * variability):
            out += [[5, quality, bar, chromatic], [6, "dim7", bar, True]]
            continue
        out.append([off, quality, dur, chromatic])
    return out


def _final_cadence(seq: list, mode: str, tonic_quality: str, bar: Fraction, total: Fraction,
                   variability: float, rng: random.Random, authentic: bool = False) -> list:
    """Chiude il giro sulla tonica: l'ultima battuta diventa il I (o i), e
    la mezza battuta prima l'accordo di cadenza (V7 senza variabilita';
    con la variabilita' anche plagale, iv minore, bVII7...: vedi
    _CADENCES; con 'authentic' solo V7 o bII7, vedi _AUTHENTIC_CADENCES).
    Gli accordi prima vengono accorciati di conseguenza."""
    options = _AUTHENTIC_CADENCES if authentic else _CADENCES[mode]
    cad_off, cad_quality, cad_chromatic = options[0] if variability <= 0 else rng.choice(options)
    tail = min(bar, total)
    cad_len = min(bar / 2, total - tail)
    head_end = total - tail - cad_len
    out, cursor = [], Fraction(0)
    for off, quality, dur, chromatic in seq:
        if cursor >= head_end:
            break
        out.append([off, quality, min(dur, head_end - cursor), chromatic])
        cursor += dur
    if cad_len > 0:
        if out and out[-1][0] == cad_off and out[-1][1] == cad_quality:
            out[-1][2] += cad_len
        else:
            out.append([cad_off, cad_quality, cad_len, cad_chromatic])
    out.append([0, tonic_quality, tail, False])
    return out


def generate_chord_progression(key: str, style: str, bars: int = 0, chord_bars: float = 1.0,
                               bar_beats: float = BEATS_PER_BAR, variability=0.0,
                               seed: Optional[int] = None, ending: bool = False, inversions: float = 0.0) -> str:
    """Genera un giro armonico nello stile scelto (vedi PROGRESSION_STYLES)
    nella tonalita' 'key' (vedi parse_key), come simboli di accordo. Ogni
    accordo dura la sua durata di stile in battute moltiplicata per
    'chord_bars' (0.5 = accordi due volte piu' rapidi, 2 = piu' lenti); il giro
    si ripete fino a 'bars' battute di 'bar_beats' beat (0 = il giro una volta
    sola), troncando l'ultimo accordo. Con 'variability' > 0 gli accordi
    possono arricchirsi (settime, none, sus: vedi _CHORD_COLORS) e
    l'armonia si arricchisce (dominanti secondarie, II-V, sostituti di
    tritono, iv minore: vedi _enrich_harmony), in modo riproducibile per
    'seed'. Con 'ending' il giro chiude su una cadenza e sulla tonica (vedi
    _final_cadence). Solleva ValueError se lo stile non esiste o e'
    pensato per l'altro modo (maggiore/minore) della tonalita'."""
    spec = PROGRESSION_STYLES.get(style)
    if spec is None:
        raise ValueError(tr("Stile di giro armonico sconosciuto: '{style}' (validi: {0})", ', '.join(PROGRESSION_STYLES), style=style))
    tonic, mode, flats = parse_key(key)
    if spec["mode"] != mode:
        wanted = "maggiore" if spec["mode"] == "major" else "minore"
        raise ValueError(tr("Lo stile '{style}' e' per tonalita' {wanted}: scegli una tonalita' {wanted}.", style=style, wanted=wanted))
    if bars < 0 or chord_bars <= 0 or bar_beats <= 0:
        raise ValueError(tr("Battute, durata degli accordi e metrica devono essere positive."))
    # nel giro armonico conta solo l'aspetto "note e armonia"
    variability = _variability(variability).notes
    rng = random.Random(seed)
    # Gli stili con accordi presi in prestito (bVII, bII: "flats") si scrivono
    # con i bemolli, salvo nelle tonalita' con i diesis nel nome.
    if spec.get("flats") and "#" not in (key or ""):
        flats = True
    roots = _FLAT_ROOTS if flats else _SHARP_ROOTS
    # gli accordi cromatici (sostituti di tritono, bVII7) in bemolle: Db7, non C#7
    chromatic_roots = _SHARP_ROOTS if "#" in (key or "") else _FLAT_ROOTS
    bar = Fraction(bar_beats).limit_denominator(64)
    scale = Fraction(chord_bars).limit_denominator(64)
    cycle = [(offset, quality, bar * scale * length) for offset, quality, length in spec["chords"]]
    total = bar * bars if bars else sum(dur for _, _, dur in cycle)

    if spec.get("plain"):                                    # i giri contati sulla musica antica restano come sono: niente sostituti da jazz
        variability = 0.0
    seq = []  # [semitoni sopra la tonica, qualita', durata in beat, cromatico]
    cursor = Fraction(0)
    i = 0
    while cursor < total:
        offset, quality, dur = cycle[i % len(cycle)]
        dur = min(dur, total - cursor)
        if variability > 0 and rng.random() < _COLOR_P * variability:
            options = _DOMINANT_COLORS if (quality == "" and offset == 7) else _CHORD_COLORS.get(quality)
            if options and spec.get("blues"):
                options = [o for o in options if "sus" not in o]        # nel blues niente sus: la terza blues della melodia ci stride
            if options:
                quality = rng.choice(options)
        seq.append([offset, quality, dur, False])
        cursor += dur
        i += 1
    if variability > 0:
        # il 12 battute del blues ha le sue sostituzioni: le altre (la dominante secondaria al posto del IV della sesta battuta)
        # ne romperebbero lo schema
        seq = (_blues_enrich(seq, mode, bar, variability, rng) if spec.get("blues")
               else _enrich_harmony(seq, mode, bar, variability, rng))
    if ending:
        tonic_quality = next((q for off, q, _l in spec["chords"] if off == 0), "" if mode == "major" else "m")
        seq = _final_cadence(seq, mode, tonic_quality, bar, total, variability, rng,
                             authentic=spec["chords"][0][0] != 0)
    chords = [((chromatic_roots if chromatic else roots)[(tonic + off) % 12] + quality, dur)
              for off, quality, dur, chromatic in seq if dur > 0]
    # rivolti (8.5): un accordo di tre note che segue uno a distanza di quarta o di quinta si scrive con la terza al basso
    # (F/A), cosi' la linea del basso procede per gradi congiunti; mai il primo accordo ne' l'ultimo
    if inversions > 0 and variability > 0:
        inv_rng = random.Random(f"{seed}/inversions")
        played = [x for x in seq if x[2] > 0]
        for k in range(1, len(played) - 1):
            off, quality, _dur, chromatic = played[k]
            if chromatic or quality not in ("", "m") or (off - played[k - 1][0]) % 12 not in (5, 7):
                continue
            if inv_rng.random() < inversions * min(1.0, 2 * variability):
                bass_name = roots[(tonic + off + (3 if quality == "m" else 4)) % 12]
                chords[k] = (chords[k][0] + "/" + bass_name, chords[k][1])

    unit = next(u for u in (Fraction(1), Fraction(1, 2), Fraction(1, 4), Fraction(1, 8), Fraction(1, 16))
                if all((dur / u).denominator == 1 for _, dur in chords))
    tokens = [f"{int(4 / unit)}:"]
    for symbol, dur in chords:
        mult = int(dur / unit)
        tokens.append(f"{mult}{symbol}" if mult > 1 else symbol)
    return " ".join(tokens)


_RE_CHORD_ROOT = re.compile(r"^([A-G][#b]?)(.*)$")


def reharmonize_text(text: str, patterns: Dict[str, Pattern], key: str, richness: float,
                     seed: Optional[int] = None, bar_beats: float = BEATS_PER_BAR) -> str:
    """Riarmonizza un giro gia' scritto (solo accordi e pause), con le
    stesse trasformazioni del giro armonico generato (colori, dominanti
    secondarie, II-V, sostituti di tritono, iv minore: vedi _enrich_harmony
    e _CHORD_COLORS) applicate con probabilita' 'richness' (0-1). Durate e
    pause restano; gli accordi che non cambiano restano scritti com'erano.
    Riproducibile per 'seed'. Solleva ValueError se il testo contiene note
    o non contiene accordi."""
    tonic, mode, flats = parse_key(key)
    roots = _FLAT_ROOTS if flats else _SHARP_ROOTS
    chromatic_roots = _SHARP_ROOTS if "#" in (key or "") else _FLAT_ROOTS
    rng = random.Random(seed)
    bar = Fraction(bar_beats).limit_denominator(64)
    runs, current = [], []        # sequenze di accordi separate dalle pause
    spelled = {}                  # (semitoni, qualita') -> come era scritta la fondamentale
    for ev in parse_track_text(text, patterns):
        dur = Fraction(ev.duration).limit_denominator(64)
        if ev.kind == "rest":
            if current:
                runs.append(current)
                current = []
            runs.append(dur)
            continue
        if ev.kind != "chord":
            raise ValueError(tr("Si riarmonizzano solo gli accordi: il box contiene anche note o altro."))
        m = _RE_CHORD_ROOT.match(ev.symbol or "")
        if not m:
            raise ValueError(tr("Accordo non riconosciuto: '{symbol}'", symbol=ev.symbol))
        root_pc = _SHARP_ROOTS.index(m.group(1)) if m.group(1) in _SHARP_ROOTS else _FLAT_ROOTS.index(m.group(1))
        off = (root_pc - tonic) % 12
        quality = m.group(2) + (f"/{ev.bass}" if ev.bass else "")
        spelled.setdefault((off, quality), m.group(1))
        current.append([off, quality, dur, False])
    if current:
        runs.append(current)
    if not any(isinstance(r, list) for r in runs):
        raise ValueError(tr("Nessun accordo da riarmonizzare."))
    pieces = []                   # (simbolo o None per la pausa, durata)
    for run in runs:
        if not isinstance(run, list):
            pieces.append((None, run))
            continue
        seq = []
        for off, quality, dur, chromatic in run:
            if richness > 0 and "/" not in quality and rng.random() < _COLOR_P * richness:
                options = _DOMINANT_COLORS if (quality == "" and off == 7) else _CHORD_COLORS.get(quality)
                if options:
                    quality = rng.choice(options)
            seq.append([off, quality, dur, chromatic])
        if richness > 0:
            seq = _enrich_harmony(seq, mode, bar, richness, rng)
        for off, quality, dur, chromatic in seq:
            if dur <= 0:
                continue
            root = spelled.get((off, quality)) or spelled.get(
                next(((o, q) for o, q in spelled if o == off), None)) or \
                (chromatic_roots if chromatic else roots)[(tonic + off) % 12]
            pieces.append((root + quality, dur))
    unit = next(u for u in (Fraction(1), Fraction(1, 2), Fraction(1, 4), Fraction(1, 8), Fraction(1, 16))
                if all((dur / u).denominator == 1 for _s, dur in pieces))
    tokens = [f"{int(4 / unit)}:"]
    for symbol, dur in pieces:
        mult = int(dur / unit)
        body = symbol if symbol is not None else "r"
        tokens.append(f"{mult}{body}" if mult > 1 else body)
    return " ".join(tokens)


# ---------------------------------------------------------------------------
# Condiviso: slot (batteria) -> token ST-Syntax
# ---------------------------------------------------------------------------

def _slots_to_tokens(slots: List[Optional[list]], grid: str = DEFAULT_GRID) -> List[str]:
    """slots[i] = None (pausa) oppure [(nome_percussione, velocity), ...] per
    gli hit simultanei in quello slot (un'unita' della griglia 'grid':
    sedicesimi, o terzine di ottavo con '8T:'). Comprime le pause
    consecutive e ripete '@' solo al cambio di velocity, stessa convenzione
    di core.audio_quantize.events_to_tokens/core.midi_convert.channel_to_tokens."""
    tokens = [grid]
    last_velocity = None
    i, n = 0, len(slots)
    while i < n:
        if slots[i] is None:
            run = 0
            while i < n and slots[i] is None:
                run += 1
                i += 1
            tokens.append(f"{run}r" if run > 1 else "r")
            continue
        hits = slots[i]
        vel = hits[0][1]
        if vel != last_velocity:
            tokens.append(f"{vel}@")
            last_velocity = vel
        names = [name for name, _ in hits]
        assert all(name in PERCUSSION_MAP for name in names), names
        body = names[0] if len(names) == 1 else "[" + " ".join(names) + "]"
        tokens.append(body)
        i += 1
    return tokens


# ---------------------------------------------------------------------------
# Rigenerare solo alcune battute (sezione "G" della proposta)
# ---------------------------------------------------------------------------

_GENERATED_TOKEN = re.compile(r"(\d+)@|(\d*)(\[[^\]]*\](?:\$\w+)*|\S+)")


def _generated_timeline(text: str) -> Tuple[str, list]:
    """(griglia, [(inizio, fine, corpo del token con moltiplicatore,
    velocity in vigore o None), ...]) di un testo scritto dai generatori di
    questo modulo: una sola dichiarazione di griglia all'inizio, poi pause,
    note, blocchi [...], simboli d'accordo e 'N@'. Tempi in beat, esatti
    (Fraction). ValueError per un testo di forma diversa (es. modificato a
    mano con altre dichiarazioni)."""
    body = text.strip()
    m = re.match(r"^(\d+)(T?):\s*", body)
    if not m:
        raise ValueError(tr("Il testo non inizia con una griglia (es. '16:')."))
    grid = m.group(0).strip()
    unit = Fraction(4, int(m.group(1))) * (Fraction(2, 3) if m.group(2) else 1)
    items, t, velocity = [], Fraction(0), None
    for tok in _GENERATED_TOKEN.finditer(body[m.end():]):
        if tok.group(1):
            velocity = int(tok.group(1))
            continue
        mult, core = tok.group(2), tok.group(3)
        if core.endswith(":") or core.endswith("@"):
            raise ValueError(tr("Token non previsto in un testo generato: '{0}'", tok.group(0)))
        if re.search(r"'[gG]$", core):                 # acciaccatura o appoggiatura: non occupa tempo, va con la nota dopo
            items.append((t, t, tok.group(0), velocity))
            continue
        if ">" in core and not core.startswith("["):  # slide o bend (d#*4>3e*4): la durata e' la somma dei tratti
            points = tok.group(0).split(">")
            steps = sum(int(re.match(r"\d*", pt).group() or (1 if i < len(points) - 1 else 0)) for i, pt in enumerate(points))
            end = t + unit * max(1, steps)
        else:
            end = t + unit * (int(mult) if mult else 1)
        items.append((t, end, tok.group(0), velocity))
        t = end
    return grid, items


_SWING_HEAD = re.compile(r"\s*(swing(?:16)?=\d+)\s+")


def with_swing(text: str, value, sixteenths: bool = False) -> str:
    """Il testo con lo swing in testa (swing=N sulle crome, swing16=N sulle semicrome); 50 o meno = dritto, il testo resta com'e'.
    Un testo che ha gia' una parola di swing la cambia."""
    text = split_swing(text)[1]
    try:
        v = max(50, min(80, int(float(value))))
    except (TypeError, ValueError):
        return text
    if v <= 50:
        return text
    return f"swing{'16' if sixteenths else ''}={v} {text.lstrip()}"


def split_swing(text: str):
    """(parola di swing o "", resto del testo): per compattare o contare le battute senza la parola in testa."""
    m = _SWING_HEAD.match(text)
    return (m.group(1), text[m.end():]) if m else ("", text)


def splice_bars(base: str, alt: str, first_bar: int, last_bar: int, bar_beats: float) -> str:
    """'base' con le battute da 'first_bar' a 'last_bar' (da 1, comprese)
    prese da 'alt': due testi generati con gli stessi controlli e semi
    diversi (vedi _generated_timeline). Il taglio avviene sul confine di
    token comune ai due testi piu' vicino all'esterno delle battute scelte,
    cosi' nessuna nota viene spezzata: se una nota attraversa l'inizio o la
    fine del tratto (un anticipo, un accordo lungo) il tratto si allarga fino
    a comprenderla. La velocity in vigore viene riscritta a ogni giunzione."""
    grid, old = _generated_timeline(base)
    alt_grid, new = _generated_timeline(alt)
    if grid != alt_grid or not old or old[-1][1] != new[-1][1]:
        raise ValueError(tr("I due testi non hanno la stessa griglia e la stessa durata."))
    bar = Fraction(bar_beats).limit_denominator(64)
    total = old[-1][1]
    lo = min(total, bar * max(0, first_bar - 1))
    hi = min(total, bar * max(first_bar, last_bar))
    common = sorted({i[0] for i in old} & {i[0] for i in new} | {total})
    cut1 = max(t for t in common if t <= lo)
    cut2 = min(t for t in common if t >= hi)
    chosen = ([i for i in old if i[1] <= cut1] + [i for i in new if cut1 <= i[0] < cut2]
              + [i for i in old if i[0] >= cut2])
    tokens, current = [grid], None
    for _start, _end, token, velocity in chosen:
        is_rest = re.fullmatch(r"\d*r", token) is not None
        if velocity is not None and velocity != current and not is_rest:
            tokens.append(f"{velocity}@")
            current = velocity
        tokens.append(token)
    return " ".join(tokens)

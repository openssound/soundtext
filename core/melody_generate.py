"""
Melodia a frasi (sezione "F" della proposta): invece di ripetere un disegno
fisso sulle note dell'accordo, come gli stili di riff, costruisce una vera
melodia.

- Frasi di due battute (quattro nelle metriche corte, 3/4 e 6/8) organizzate
  in una forma: A A' B A (tema, tema variato, contrasto, ripresa) oppure
  domanda-risposta (A A': la seconda frase riprende la prima e la chiude).
- Il motivo di A si ripete: stesso ritmo e stesso profilo, adattato agli
  accordi che trova; A' cambia il finale (e, con la variabilita', qualche
  nota); B ha un ritmo diverso e sta piu' in alto.
- Sui tempi forti note dell'accordo, sui deboli note della scala (per grado
  congiunto, di passaggio); dopo un salto la melodia torna indietro.
- Ogni frase ha un andamento ad arco (sale, poi scende) e termina su una
  cadenza: "aperta" (quinta o seconda: una domanda) o "chiusa" (la tonica:
  la risposta). L'ultima frase del brano e' sempre chiusa.

Il generatore e' deterministico a variabilita' 0 (non dipende dal seme);
con la variabilita' il seme sceglie un altro motivo e la variabilita' decide
quanto la melodia si prende liberta': ritmi piu' vari, note scelte meno
"ovvie", A' piu' diversa da A.
"""

import math
import random
from functools import partial
from statistics import mean as statistics_mean
from typing import Dict, List, Optional, Tuple

from .chords import midi_note
from .rhythm_generate import (
    ChordSpan, INTENSITIES, MELODY_STYLES, Variability, _expand_chords_to_cover, _intensity_at,
    _note_token, _variability, parse_key,
)
from .i18n import tr
from .melody_bigband import chart_notes
from .riprese import varied
from .antichi import COUNTS, old_notes
from .temi import THEMES, retold
from .melody_bossa import bossa_notes
from .melody_jazz import jazz_notes
from .melody_polka import polka_notes
from .melody_metal import metal_notes
from .melody_punk import punk_notes
from .rocknroll import rocknroll_notes
from .ska import ska_notes
from .blues import blues_notes
from .chacha import chacha_notes
from .psichedelia import psychedelic_notes
from .newwave import newwave_notes
from .reggae import reggae_notes
from .hiphop import hook_notes
from .marcia import march_notes
from .orchestrale import concert_notes
from .elettronica import club_notes
from .danze import dance_notes
from .afro import call_notes
from .lofi import lazy_notes
from .modale import modal_notes
from .blues_acustico import rustic_notes
from .folk import ballad_song
from .sinfonica import symphony_notes
from .quartetto import quartet_notes
from .concerto import concerto_notes
from .notturno import nocturne_notes
from .reel import reel_notes
from .tango import tango_notes
from .napoletana import neapolitan_notes
from .blues_delta import delta_notes
from .flamenco import falseta_notes, rumba_notes
from .salsa import salsa_notes
from .brasile import brazilian_notes
from .disco import disco_notes
from .funk import funk_notes
from .ballata68 import ballad_notes
from .samba import samba_notes
from .country import country_notes
from .pop import pop_notes
from .ballata import slow_notes
from .corale import chorale_notes
from .minuetto import minuet_notes
from .valzer import waltz_notes
from .pianosolo import solo_notes
from .grunge import grunge_notes
from .rock import rock_notes
from .soul import soul_notes
from .fusion import fusion_notes
from .chitarra import guitar_notes
from .balcanico import balkan_notes

# Tessiture vocali (estensioni di un cantante di coro, MIDI): una melodia da
# cantare sta qui invece che in tutta l'estensione dello strumento.
VOICE_RANGES: Dict[str, Tuple[int, int]] = {
    "soprano": (60, 81),     # Do4 - La5
    "contralto": (53, 74),   # Fa3 - Re5
    "tenore": (48, 69),      # Do3 - La4
    "basso": (40, 62),       # Mi2 - Re4
}


def voice_octave(voice: str) -> int:
    """L'ottava di partenza per una tessitura: quella del centro dell'estensione."""
    low, high = VOICE_RANGES[voice]
    return (low + high) // 2 // 12 - 1


MAJOR_SCALE = (0, 2, 4, 5, 7, 9, 11)
MINOR_SCALE = (0, 2, 3, 5, 7, 8, 10)

# Figure ritmiche per pulsazione: (pulsazioni occupate, durate in beat, peso),
# per densita' 0 (calma), 1 (media), 2 (mossa). Pulsazione semplice = un
# quarto; composta (6/8, 9/8, 12/8) = un quarto puntato.
_FIGURES_SIMPLE = {
    0: [(2, [2.0], 3), (2, [1.5, 0.5], 1), (1, [1.0], 2)],
    1: [(1, [1.0], 4), (1, [0.5, 0.5], 2), (2, [1.5, 0.5], 2), (2, [2.0], 1)],
    2: [(1, [0.5, 0.5], 5), (1, [1.0], 2), (2, [1.5, 0.5], 1)],
}
# Figure sincopate (pulsazione semplice): la nota lunga parte in levare. Il loro peso si moltiplica per la sincope dello
# stile (0 = mai, 1 = spesso): croma-semiminima-croma e croma-semiminima puntata.
_SYNCOPATED_SIMPLE = {
    0: [(2, [0.5, 1.5], 2)],
    1: [(2, [0.5, 1.0, 0.5], 4), (2, [0.5, 1.5], 2)],
    2: [(2, [0.5, 1.0, 0.5], 4), (2, [0.5, 1.5], 1)],
}
DEFAULT_SYNCOPATION = 0.3
DEFAULT_APPOGGIATURA = 0.25
VERSE_BREATH = 1.0            # beat: il respiro della strofa
BREATH = 0.5                  # beat: la pausa per respirare alla fine di una frase (tolta alla nota lunga di cadenza)
_FIGURES_COMPOUND = {
    0: [(1, [1.5], 3), (2, [3.0], 1)],
    1: [(1, [1.0, 0.5], 3), (1, [1.5], 2), (1, [0.5, 0.5, 0.5], 1)],
    2: [(1, [0.5, 0.5, 0.5], 3), (1, [1.0, 0.5], 2)],
}


# ---------------------------------------------------------------------------
# Tonalita' e armonia
# ---------------------------------------------------------------------------

def _chord_pcs(span: ChordSpan) -> List[int]:
    pcs = [span.root_pc]
    if span.third is not None:
        pcs.append((span.root_pc + span.third) % 12)
    if span.has_fifth:
        pcs.append((span.root_pc + 7) % 12)
    if span.seventh is not None:
        pcs.append((span.root_pc + span.seventh) % 12)
    return pcs


def _jazz_tensions(span: ChordSpan, scale_pcs) -> List[int]:
    """Le tensioni che la melodia jazz puo' tenere sul tempo forte sopra l'accordo 'span': la nona (sempre), la sesta o
    tredicesima sugli accordi maggiori e di settima, l'undicesima sui minori. Solo quelle della scala del brano (corretta con le
    note dell'accordo, vedi _allowed_pcs) e mai sugli accordi senza quinta giusta (diminuiti, aumentati): li' le note restano
    quelle dell'accordo. Negli standard (1919-1930) settima e tensioni sono un quarto delle note sul primo tempo."""
    if span.third is None or not span.has_fifth:
        return []
    root = span.root_pc
    wanted = [2]
    if span.third == 4 or span.seventh == 10:
        wanted.append(9)
    if span.third == 3:
        wanted.append(5)
    allowed = set(_allowed_pcs(list(scale_pcs), span))
    chord = set(_chord_pcs(span))
    return [(root + i) % 12 for i in wanted if (root + i) % 12 in allowed and (root + i) % 12 not in chord]


def estimate_key(chords: List[ChordSpan]) -> Tuple[int, str]:
    """(tonica, 'major'/'minor') che meglio spiega gli accordi: note degli
    accordi dentro la scala, pesate per durata, piu' un premio se il giro
    parte o finisce su quella tonica (con la terza giusta)."""
    total = sum(s.duration_beats for s in chords) or 1.0
    best, best_score = (0, "major"), -1.0
    for tonic in range(12):
        for mode, scale in (("major", MAJOR_SCALE), ("minor", MINOR_SCALE)):
            pcs = {(tonic + s) % 12 for s in scale}
            score = sum(span.duration_beats * sum(pc in pcs for pc in _chord_pcs(span)) for span in chords) / total
            third = 4 if mode == "major" else 3
            for span, weight in ((chords[0], 0.6), (chords[-1], 0.4)):
                if span.root_pc == tonic and span.third in (third, None):
                    score += weight
            if score > best_score + 1e-9:
                best, best_score = (tonic, mode), score
    return best


def _allowed_pcs(scale_pcs: List[int], span: ChordSpan) -> List[int]:
    """Le note della scala, corrette con le note dell'accordo che non ne
    fanno parte (il sol# di E7 in la minore, il sib di C7 in do): la nota
    alterata prende il posto di quella naturale vicina. Se le due vicine
    sono in scala si toglie quella da cui la nota e' alterata: di solito la
    sopra (la nota e' abbassata: sib al posto del si, lab al posto del la,
    anche come fondamentale di bII, bVI, bVII), la sotto per la terza e la
    settima maggiori (sol# al posto del sol). Una nota dell'accordo non si
    toglie mai."""
    pcs = set(scale_pcs)
    chord = _chord_pcs(span)
    for pc in chord:
        if pc in pcs:
            continue
        interval = (pc - span.root_pc) % 12
        near = [n for n in ((pc + 1) % 12, (pc - 1) % 12) if n in pcs and n not in chord]
        if interval == 0 and len(near) == 1:
            pass                                  # una fondamentale cromatica con una sola vicina in scala: prende il suo posto
        else:
            # la nota da cui e' alterata: sotto per la terza e la settima maggiori, sopra per le altre (abbassate); se quella non e'
            # in scala non si toglie nulla (il fa di G7 nella pentatonica di do non toglie il mi)
            from_note = (pc - 1) % 12 if interval in (4, 11) else (pc + 1) % 12
            near = [from_note] if from_note in near else []
        for n in near:
            pcs.discard(n)
        pcs.add(pc)
    return sorted(pcs)


# ---------------------------------------------------------------------------
# Ritmo
# ---------------------------------------------------------------------------

def _pulses(bar_beats: float, compound: bool) -> List[Tuple[float, float]]:
    """(inizio, durata) delle pulsazioni di una battuta."""
    step = 1.5 if compound else 1.0
    out, t = [], 0.0
    while t < bar_beats - 1e-6:
        length = min(step, bar_beats - t)
        out.append((t, length))
        t += length
    return out


def _weighted(options, rng: random.Random, flatten: float):
    """Scelta pesata; 'flatten' (0-1) avvicina i pesi (piu' varieta')."""
    weights = [w ** (1.0 - 0.6 * flatten) for *_rest, w in options]
    return rng.choices(options, weights=weights)[0]


def _bar_rhythm(bar_beats: float, compound: bool, density: int, cadence: bool,
                rng: random.Random, flatten: float, syncopation: float = 0.0, dotted: bool = True) -> List[Tuple[float, float]]:
    """[(inizio, durata)] delle note di una battuta. Nella battuta di
    cadenza, dopo la prima meta' la nota finale lunga. 'syncopation' (0-1):
    quanto spesso entrano le figure sincopate (_SYNCOPATED_SIMPLE). Senza
    'dotted' (i balli in tempo semplice) niente semiminima puntata e croma."""
    pulses = _pulses(bar_beats, compound)
    base = 1.5 if compound else 1.0
    figures = list((_FIGURES_COMPOUND if compound else _FIGURES_SIMPLE)[density])
    if not dotted and not compound:
        figures = [f for f in figures if 1.5 not in f[1]] or figures
    if syncopation > 0 and not compound:
        figures += [(span, durations, w * syncopation) for span, durations, w in _SYNCOPATED_SIMPLE[density]]
    stop = len(pulses)
    if cadence:
        stop = max(1, (len(pulses) + 1) // 2) if len(pulses) > 1 else 0
    notes, i = [], 0
    while i < stop:
        start, length = pulses[i]
        if abs(length - base) > 1e-6:          # pulsazione corta (7/8): una nota
            notes.append((start, length))
            i += 1
            continue
        room = sum(1 for p in pulses[i:stop] if abs(p[1] - base) < 1e-6)
        span, durations, _w = _weighted([f for f in figures if f[0] <= room], rng, flatten)
        t = start
        for d in durations:
            notes.append((t, d))
            t += d
        i += span
    if cadence:
        start = pulses[stop][0] if stop < len(pulses) else 0.0
        notes.append((start, bar_beats - start))
    return notes


def _phrase_rhythm(phrase_bars: int, bar_beats: float, compound: bool, density: int,
                   rng: random.Random, flatten: float, syncopation: float = 0.0, space: int = 0) -> List[Tuple[float, float]]:
    """Il ritmo di una frase. Il motivo e' la prima battuta: con piu' di due
    battute, la terza (non di cadenza) la riprende uguale, come nelle frasi
    vere (motivo, risposta, motivo, cadenza). Con 'space' (il riff e il
    blues, a botta e risposta) le ultime 'space' battute sono della band:
    la prima ha solo la nota d'arrivo sul primo tempo (un tempo nel riff,
    due nel blues), poi silenzio."""
    bars = []
    base = 1.5 if compound else 1.0
    for b in range(phrase_bars):
        if space and b >= phrase_bars - space:
            bars.append([(0.0, min(bar_beats, base * (1 if space == 1 else 2)))] if b == phrase_bars - space else [])
            continue
        cadence = b == phrase_bars - 1
        if b == 2 and not cadence:
            bars.append(bars[0])
            continue
        bars.append(_bar_rhythm(bar_beats, compound, density, cadence, rng, flatten, syncopation))
    return [(b * bar_beats + t, d) for b, bar in enumerate(bars) for t, d in bar]


# ---------------------------------------------------------------------------
# Altezze
# ---------------------------------------------------------------------------

class _Harmony:
    def __init__(self, chords: List[ChordSpan], scale_pcs: List[int], low: int, high: int):
        self.chords = chords
        self.scale_pcs = scale_pcs
        self.low, self.high = low, high
        self.bass: List[Tuple[float, float, int]] = []     # le note del basso gia' scritto, se si conoscono

    def bass_at(self, t: float) -> List[int]:
        return [n % 12 for a, b, n in self.bass if a <= t + 1e-6 < b]

    def chord_at(self, t: float) -> ChordSpan:
        current = self.chords[0]
        for span in self.chords:
            if span.start_beat <= t + 1e-6:
                current = span
            else:
                break
        return current

    def notes(self, pcs) -> List[int]:
        pcs = set(pcs)
        return [m for m in range(self.low, self.high + 1) if m % 12 in pcs]


def _strength(onset: float, duration: float, bar_beats: float, compound: bool) -> str:
    """'strong' (inizio o meta' battuta, o nota lunga), 'beat' (altre
    pulsazioni), 'weak' (in levare)."""
    pos = onset % bar_beats
    pulse = 1.5 if compound else 1.0
    if abs(pos) < 1e-6 or duration >= 1.5 - 1e-6:
        return "strong"
    if not compound and bar_beats >= 4 - 1e-6 and abs(pos - 2.0) < 1e-6:
        return "strong"
    if abs(pos / pulse - round(pos / pulse)) < 1e-6:
        return "beat"
    if duration >= pulse - 1e-6:
        return "beat"          # la nota sincopata: parte in levare ma tiene sul tempo, si sente come quella del tempo
    return "weak"


def _leap_cost(prev: Optional[int], note: int) -> float:
    if prev is None:
        return 0.0
    d = abs(note - prev)
    if d == 0:
        return 0.8            # la nota ribattuta: nel canto e' comune (tre uguali di fila restano vietate, vedi _realize)
    if d <= 2:
        return 0.0
    if d <= 4:
        return 0.6
    if d <= 7:
        return 2.0
    if d <= 12:
        return 4.5
    return 12.0


def _choose(candidates: List[int], cost, rng: random.Random, freedom: float) -> int:
    """La nota di costo minimo, oppure (con 'freedom' > 0) una fra le
    migliori, piu' probabile quanto meno costa."""
    scored = sorted((cost(c), c) for c in candidates)
    if freedom <= 0 or len(scored) == 1:
        return scored[0][1]
    top = scored[:4]
    temperature = 0.25 + 1.5 * freedom
    weights = [math.exp(-(s - top[0][0]) / temperature) for s, _c in top]
    return rng.choices([c for _s, c in top], weights=weights)[0]


def _realize(rhythm, start: float, harmony: _Harmony, bar_beats: float, compound: bool,
             targets: List[float], ending: str, tonic: int, prev: Optional[int], prev2: Optional[int],
             rng: random.Random, freedom: float, contour_weight: float = 0.5,
             fixed: Optional[Dict[int, int]] = None, ceiling: Optional[int] = None, soft_tonic: bool = False,
             tensions: bool = False) -> List[int]:
    """Le altezze delle note della frase: 'targets' e' il profilo voluto
    (nota MIDI "ideale" per ogni nota), 'fixed' le note gia' decise (indice
    -> nota: il motivo ripreso cosi' com'e'), 'ceiling' la nota piu' alta
    che la frase puo' toccare (il culmine del brano resta alla frase B);
    'tensions': sul tempo forte anche le tensioni del jazz (_jazz_tensions)."""
    out = []
    last = len(rhythm) - 1
    for i, (onset, duration) in enumerate(rhythm):
        if fixed and i in fixed:
            note = fixed[i]
        else:
            span = harmony.chord_at(start + onset)
            chord = _chord_pcs(span)
            strength = _strength(onset, duration, bar_beats, compound)
            if i == last:
                if ending == "closed":
                    # la tonica; se l'accordo non ce l'ha (una frase che finisce
                    # sul V), una nota della triade di tonica (terza o quinta)
                    triad = [pc for pc in chord if (pc - tonic) % 12 in (3, 4, 7)]
                    pcs = [tonic] if tonic in chord else (triad or chord)
                    if soft_tonic and span.seventh == 11 and triad:
                        # una frase che non e' l'ultima, sopra un accordo con la settima maggiore (Fmaj7): la tonica starebbe un
                        # semitono sopra la settima dell'accompagnamento; chiude sulla terza o sulla quinta
                        pcs = triad
                else:
                    others = [pc for pc in chord if pc != tonic]
                    pcs = others or chord
                candidates = harmony.notes(pcs)
            elif strength == "strong":
                # le note dell'accordo a un semitono da un'altra (fondamentale e settima di un maj7) stridono con l'accompagnamento che suona
                # l'altra: sul tempo forte la terza e la quinta
                strong = [pc for pc in chord if not any((pc - other) % 12 in (1, 11) for other in chord if other != pc)] or chord
                if tensions and duration >= 1.0 - 1e-6:
                    strong = strong + [pc for pc in _jazz_tensions(span, harmony.scale_pcs) if pc not in strong]   # sulle note lunghe
                candidates = harmony.notes(strong)
            else:
                candidates = harmony.notes(_allowed_pcs(harmony.scale_pcs, span))
                # nelle metriche composte (6/8) e con la battuta non intera (7/8) il levare puo' cadere su un quarto intero del
                # brano, dove l'accompagnamento batte: li' vale la regola dei tempi
                on_quarter = abs((start + onset) - round(start + onset)) < 1e-6
                if strength == "beat" or (on_quarter and (compound or abs(bar_beats - round(bar_beats)) > 1e-6)):
                    # sui tempi non forti niente tritono dal basso ne' seconda minore (sopra o sotto) una nota dell'accordo (la7b sopra si7b
                    # col basso re): restano al levare, dove passano
                    bass = span.bass_pc if span.bass_pc is not None else span.root_pc
                    avoid = {(bass + 6) % 12} | {(pc + d) % 12 for pc in chord for d in (1, -1)}
                    candidates = [m for m in candidates if m % 12 not in avoid or m % 12 in chord] or candidates
            candidates = candidates or harmony.notes(chord) or [harmony.low]
            if harmony.bass and (abs(onset - round(onset)) < 1e-6 or duration >= 1.0 - 1e-6):
                # dove la nota pesa (sul tempo, o lunga): niente tritono con la nota che il basso suona davvero
                clash = {(b + 6) % 12 for b in harmony.bass_at(start + onset)}
                candidates = [m for m in candidates if m % 12 not in clash] or candidates
            target = targets[i]

            def cost(c, strength=strength, chord=chord, target=target, is_last=(i == last)):
                value = contour_weight * abs(c - target) / 2.0 + _leap_cost(prev, c)
                if strength == "beat" and c % 12 in chord:
                    value -= 1.0          # sui tempi: meglio una nota dell'accordo
                if strength == "weak" and prev is not None and abs(c - prev) > 2:
                    value += 1.0          # in levare: meglio di grado congiunto
                if prev is not None and prev2 is not None:
                    if abs(prev - prev2) >= 5 and (c - prev) * (prev - prev2) > 0:
                        value += 3.0      # dopo un salto si torna indietro
                    if c == prev == prev2:
                        value += 3.0      # niente tre note uguali di fila
                    elif c == prev2 != prev and abs(c - prev) <= 2:
                        value += 1.0      # niente trilli (mi-fa-mi-fa)
                if is_last and ending == "open" and c % 12 in ((tonic + 7) % 12, (tonic + 2) % 12):
                    value -= 1.5          # domanda: quinta o seconda
                if ceiling is not None and c > ceiling:
                    value += 1.5          # sopra il culmine riservato alla B: solo se ogni altra scelta salta troppo
                return value
            note = _choose(candidates, cost, rng, freedom)
        out.append(note)
        prev2, prev = prev, note
    return out



def _half_bar(pos: float, bar_beats: float, compound: bool) -> bool:
    """Il secondo tempo forte della battuta: il terzo quarto del 4/4, la seconda pulsazione del 6/8, la terza del 12/8."""
    if compound:
        return abs(pos - bar_beats / 2) < 1e-6 and abs(pos / 1.5 - round(pos / 1.5)) < 1e-6
    return bar_beats >= 4 - 1e-6 and abs(pos - bar_beats / 2) < 1e-6


def _add_appoggiature(notes, harmony: _Harmony, bar_beats: float, compound: bool, amount: float, seed: str, phrase_beats: float):
    """Appoggiature: una nota dell'accordo sul secondo tempo forte della battuta, lunga almeno un tempo, si divide in due: prima
    la nota della scala un grado sopra (o sotto) (sul tempo, dove si sente), poi la nota dell'accordo che la risolve di grado. Solo
    note che non stridono con l'accompagnamento: non a un semitono da una nota dell'accordo ne' a un tritono dal basso (la
    nona che va sulla fondamentale, la sesta che va sulla quinta). Anche sulla nota di cadenza di una frase (la chiusa
    "femminile"), mai sull'ultima del brano; il primo tempo resta sempre una nota dell'accordo. Il caso dipende dalla nota e dal suo posto nella frase:
    un motivo che torna uguale ha le stesse appoggiature."""
    if amount <= 0:
        return notes
    notes = sorted(notes)
    out = []
    for i, (t, d, pitch, b) in enumerate(notes):
        nxt = notes[i + 1] if i + 1 < len(notes) else None
        prev = out[-1][2] if out else None
        span = harmony.chord_at(t)
        chord = _chord_pcs(span)
        ok = (nxt is not None and d >= 1.0 - 1e-6 and prev is not None
              and _half_bar(t % bar_beats, bar_beats, compound) and pitch % 12 in chord)
        if ok:
            rng = random.Random(f"{seed}/appoggiatura/{round((t % phrase_beats) * 2)}")
            ok = rng.random() < amount
        if ok:
            allowed = set(_allowed_pcs(harmony.scale_pcs, span))
            bass = span.bass_pc if span.bass_pc is not None else span.root_pc

            def fits(n):
                return (n is not None and harmony.low <= n <= harmony.high and n % 12 not in chord
                        and not any((n - pc) % 12 in (1, 11) for pc in chord) and (n - bass) % 12 != 6
                        and n != prev and abs(n - prev) <= 4)          # ci si arriva vicini, e non ribattuta
            # il grado sopra (la nona sulla fondamentale, la sesta sulla quinta) o, se non va, quello sotto (la nona sulla terza)
            above = next((pitch + k for k in (1, 2) if (pitch + k) % 12 in allowed), None)
            below = next((pitch - k for k in (1, 2) if (pitch - k) % 12 in allowed), None)
            above = above if fits(above) else (below if fits(below) else None)
            ok = above is not None
        if ok:
            half = round(d / 2 / 0.5) * 0.5
            out.append((t, half, above, b))
            out.append((t + half, d - half, pitch, b))
        else:
            out.append((t, d, pitch, b))
    return out


CONTOURS = {"arch": None, "early": 0.25, "late": 0.85}     # dove sta l'apice della frase (None: l'arco di sempre, a due terzi)


def _arch(rhythm, phrase_beats: float, base: float, height: float, ending: str, peak: Optional[float] = None) -> List[float]:
    """Profilo ad arco: sale fino a circa due terzi della frase, poi scende
    verso la nota di cadenza (piu' in basso se chiusa). 'peak' (0-1) sposta
    l'apice: presto (lo slancio in su e poi la discesa per gradi) o tardi
    (la frase che sale e ricade solo alla fine)."""
    out = []
    for onset, _d in rhythm:
        x = onset / phrase_beats
        if peak is None:
            rise = math.sin(math.pi * min(1.0, x / 1.3))
        elif x <= peak:
            rise = math.sin(math.pi / 2 * x / peak)
        else:
            rise = 1.0 - 0.7 * (x - peak) / (1.0 - peak)
        out.append(base + height * rise)
    if out:
        out[-1] = base + (0 if ending == "closed" else 2)
    return out


# ---------------------------------------------------------------------------
# Il carattere della melodia per genere
# ---------------------------------------------------------------------------

# Ogni carattere dice come si costruisce la melodia di un genere (i generi stanno in core.quicksong._GENRE_CHARACTER):
#  form    -> come si sviluppa il motivo: "sentence" (frase: motivo, ripresa o sequenza, frammento che accelera, cadenza),
#             "period" (periodo: domanda e risposta, il motivo ripreso uguale e la cadenza che scende), "sequence" (sequenza:
#             il motivo un grado sotto o sopra, sempre nello stesso verso), "call" (botta e risposta: il motivo e una pausa
#             per la band), "ostinato" (il motivo che torna uguale, ipnotico);
#  rhythm  -> le figure del motivo: "mixed" (le solite), "straight" (crome regolari, senza sincopi), "synco" (almeno una nota
#             lunga sul «e»), "offbeat" (parte in levare: reggae e ska), "slow" (note lunghe, un corale);
#  step, leap, repeat -> le quote volute di intervalli per grado, di salti e di note ribattute (il punteggio le preferisce);
#  hook_leap -> il gancio del ritornello parte con un salto ampio; speech -> la strofa a note ribattute (parlato);
#  breath  -> beat di pausa alla fine delle frasi; final -> "short" (la nota di cadenza di un tempo, il resto pausa, come il
#             punk e il funk) o "long"; density -> piu' o meno note (-1, 0, 1); verse -> il carattere della strofa;
#  tensions -> il linguaggio del jazz: sui tempi forti anche la settima (pure sul primo tempo), la nona, la sesta e
#             l'undicesima sui minori (vedi _jazz_tensions), e al cambio d'accordo la linea delle note guida (la settima che
#             scende alla terza); salti fino alla sesta (negli standard i salti sono il 15 %);
#  pickup  -> quanti motivi partono sul «e» dell'1 invece che sul primo tempo: il motivo torna in molte battute, cosi' 0.12
#             da' circa una battuta su cinque in levare, come negli standard;
#  bebop_end -> quante frasi (non l'ultima) chiudono su una nota breve in levare, il «du-BA» del bebop;
#  anticipation -> quante note sul primo tempo di un accordo nuovo entrano un ottavo prima, legate (vedi _add_anticipations).
MELODY_CHARACTERS: Dict[str, dict] = {
    "pop": {"form": "sentence", "rhythm": "mixed", "anticipation": 0.6, "pop": True},
    "rock": {"form": "sentence", "rhythm": "straight", "leap": 0.16, "step": 0.5, "hook_leap": True, "final": "short",
             "anticipation": 0.6, "rock": True},
    # la ballata in 6/8: i temi di core.ballata68
    "cradle": {"form": "period", "rhythm": "mixed", "step": 0.72, "leap": 0.14, "hook_leap": True, "breath": 1.0, "density": -1, "cradle": True},
    "ballad": {"form": "period", "rhythm": "mixed", "step": 0.72, "leap": 0.14, "hook_leap": True, "breath": 1.0, "density": -1},
    "waltz": {"form": "period", "rhythm": "straight", "step": 0.7, "leap": 0.06},
    "country": {"form": "period", "rhythm": "straight", "step": 0.6, "anticipation": 0.5, "country": True},
    # il samba e la ballata lenta: i temi di core.samba e core.ballata
    "samba": {"form": "sequence", "rhythm": "synco", "step": 0.6, "leap": 0.07, "anticipation": 0.6, "samba": True},
    "evening": {"form": "period", "rhythm": "mixed", "step": 0.72, "leap": 0.14, "hook_leap": True, "breath": 1.0, "density": -1, "evening": True},
    "cinematic": {"form": "period", "rhythm": "mixed", "step": 0.65, "leap": 0.15, "hook_leap": True, "breath": 1.0, "density": -1},
    "blues": {"form": "call", "rhythm": "mixed", "step": 0.55, "repeat": 0.3, "blues": True},
    "funk": {"form": "call", "rhythm": "synco", "step": 0.5, "repeat": 0.35, "final": "short", "anticipation": 0.6, "funk": True},
    "soul": {"form": "sentence", "rhythm": "synco", "step": 0.6, "hook_leap": True, "anticipation": 0.6, "soul": True},
    "fusion": {"form": "sequence", "rhythm": "synco", "step": 0.6, "leap": 0.15, "fusion": True},
    # la chitarra sola (core.chitarra): la domanda, la risposta, il ponte
    "guitar": {"form": "sequence", "rhythm": "straight", "step": 0.7, "leap": 0.1, "guitar": True},
    "disco": {"form": "sentence", "rhythm": "synco", "step": 0.6, "repeat": 0.25, "disco": True},
    "jazz": {"form": "sequence", "rhythm": "synco", "step": 0.65, "leap": 0.15, "tensions": True, "pickup": 0.12,
             "bebop_end": 0.35, "anticipation": 0.5},
    # jazz e swing: il tema, il ponte e l'assolo li scrive core.melody_jazz (negli altri metri resta la linea del jazz)
    "standard": {"form": "sequence", "rhythm": "synco", "step": 0.65, "leap": 0.15, "tensions": True, "pickup": 0.12,
                 "bebop_end": 0.35, "anticipation": 0.5, "standard": True},
    "latin": {"form": "sequence", "rhythm": "synco", "step": 0.6, "leap": 0.07, "anticipation": 0.6},
    # la bossa: la melodia la scrive core.melody_bossa (cellule sincopate di due battute, note di colore, sequenze)
    "bossa": {"form": "sequence", "rhythm": "synco", "step": 0.6, "leap": 0.07, "anticipation": 0.6, "bossa": True},
    "newwave": {"form": "sentence", "rhythm": "straight", "step": 0.55, "repeat": 0.25, "newwave": True},
    "psychedelic": {"form": "ostinato", "rhythm": "slow", "step": 0.7, "repeat": 0.2, "psychedelic": True},
    "chacha": {"form": "call", "rhythm": "synco", "step": 0.6, "repeat": 0.3, "chacha": True},
    "ska": {"form": "call", "rhythm": "offbeat", "step": 0.55, "repeat": 0.3, "ska": True},
    "reggae": {"form": "call", "rhythm": "offbeat", "step": 0.55, "repeat": 0.3, "reggae": True},
    # l'hip hop: il gancio corto che torna uguale (core.hiphop)
    "hook": {"form": "ostinato", "rhythm": "synco", "step": 0.5, "repeat": 0.35, "final": "short", "hiphop": True},
    # la marcia, l'orchestrale e l'elettronica: i temi di core.marcia, core.orchestrale e core.elettronica
    "marching": {"form": "period", "rhythm": "straight", "step": 0.65, "marcia": True},
    "concert": {"form": "period", "rhythm": "mixed", "step": 0.65, "leap": 0.15, "hook_leap": True, "breath": 1.0, "density": -1, "orchestrale": True},
    "club": {"form": "ostinato", "rhythm": "mixed", "step": 0.65, "repeat": 0.3, "elettronica": True},
    # la mazurka e la tarantella, l'etnico 6/8, il lo-fi: i temi di core.danze, core.afro e core.lofi
    "folkdance": {"form": "period", "rhythm": "straight", "step": 0.5, "danza": True},
    "village": {"form": "call", "rhythm": "mixed", "step": 0.6, "etnico": True},
    "lazy": {"form": "ostinato", "rhythm": "mixed", "step": 0.65, "repeat": 0.3, "lofi": True},
    "offbeat": {"form": "call", "rhythm": "offbeat", "step": 0.55, "repeat": 0.3},
    "speech": {"form": "ostinato", "rhythm": "straight", "step": 0.4, "repeat": 0.5, "leap": 0.08, "speech": True},
    "march": {"form": "period", "rhythm": "straight", "step": 0.65},
    # i balli (polka, tarantella): il motivo spesso arpeggia l'accordo; misurati su 120 reel e hornpipe del corpus: grado 47-53 %,
    # terze 28-30 %, salti 14-17 %, ribattute 4-6 %, note brevi 86-95 %
    # la polka da liscio: la melodia la scrive core.melody_polka, con le figure della polka (volate, arpeggi, note di volta)
    "polka": {"form": "period", "rhythm": "straight", "step": 0.5, "leap": 0.16, "polka": True},
    # il balcanico in 7/8 tiene il carattere da ballo di prima: gli arpeggi dei reel, sulla scala frigia dominante e sui tempi
    # zoppi, scontravano con gli accordi (il 16 % delle note che pesano, tests/test_harmony_check.py)
    "balkan": {"form": "sentence", "rhythm": "straight", "step": 0.6, "leap": 0.14, "balkan": True},
    "dance": {"form": "sentence", "rhythm": "straight", "step": 0.5, "leap": 0.16, "third": 0.3, "repeat": 0.1,
              "arpeggio": 0.6, "density": 1, "breath_rule": False, "long_share": 0.0, "run_on": 0.5,
              "notes_per_bar": (3.5, 5.0, 6.5), "dotted": False},
    "minuet": {"form": "sequence", "rhythm": "straight", "step": 0.75, "leap": 0.05, "minuet": True},
    "waltzer": {"form": "period", "rhythm": "straight", "step": 0.7, "leap": 0.08, "waltzer": True},
    "recital": {"form": "period", "rhythm": "mixed", "step": 0.72, "leap": 0.14, "hook_leap": True, "breath": 1.0, "density": -1, "recital": True},
    "modal": {"form": "call", "rhythm": "mixed", "step": 0.65, "leap": 0.15, "breath": 1.0, "modale": True},       # core.modale
    "rustic": {"form": "call", "rhythm": "straight", "step": 0.5, "repeat": 0.3, "rustico": True},                  # core.blues_acustico
    "songwriter": {"form": "period", "rhythm": "mixed", "step": 0.65, "leap": 0.12, "folk": True},                  # core.folk
    "symphony": {"form": "period", "rhythm": "mixed", "step": 0.6, "leap": 0.18, "sinfonica": True},                # core.sinfonica
    "quartet": {"form": "period", "rhythm": "mixed", "step": 0.55, "repeat": 0.1, "quartetto": True},               # core.quartetto
    "concerto": {"form": "period", "rhythm": "straight", "step": 0.55, "leap": 0.2, "concerto": True},                  # core.concerto
    "nocturne": {"form": "period", "rhythm": "mixed", "step": 0.55, "leap": 0.2, "notturno": True},                 # core.notturno
    "reel": {"form": "period", "rhythm": "straight", "step": 0.5, "leap": 0.13, "reel": True},                          # core.reel
    "tango": {"form": "period", "rhythm": "mixed", "step": 0.6, "leap": 0.18, "tango": True},                       # core.tango
    "naples": {"form": "period", "rhythm": "mixed", "step": 0.58, "repeat": 0.18, "napoletana": True},              # core.napoletana
    "ragtime": {"form": "period", "rhythm": "mixed", "step": 0.45, "leap": 0.18, "ragtime": True},                  # core.ragtime
    "klezmer": {"form": "period", "rhythm": "mixed", "step": 0.6, "repeat": 0.17, "klezmer": True},                 # core.klezmer
    "gospel": {"form": "call", "rhythm": "mixed", "step": 0.4, "repeat": 0.25, "gospel": True},                     # core.gospel
    "delta": {"form": "call", "rhythm": "mixed", "step": 0.5, "repeat": 0.3, "delta": True},                          # core.blues_delta
    "flamenco": {"form": "period", "rhythm": "mixed", "step": 0.5, "repeat": 0.2, "flamenco": True},                # core.flamenco
    "rumba": {"form": "period", "rhythm": "mixed", "step": 0.5, "repeat": 0.25, "rumba": True},                     # core.flamenco
    "salsa": {"form": "call", "rhythm": "mixed", "step": 0.45, "repeat": 0.28, "salsa": True},                      # core.salsa
    "baroque": {"form": "sequence", "rhythm": "straight", "step": 0.75, "leap": 0.05},
    "hymn": {"form": "period", "rhythm": "slow", "step": 0.85, "repeat": 0.05, "hymn": True},      # il corale (core.corale)
    "chorale": {"form": "period", "rhythm": "slow", "step": 0.85, "repeat": 0.05},
    # il rock'n'roll: la frase corta ripetuta sul blues di dodici battute, la scrive core.rocknroll
    "rocknroll": {"form": "call", "rhythm": "straight", "step": 0.5, "repeat": 0.3, "final": "short", "rocknroll": True},
    "punk": {"form": "sentence", "rhythm": "straight", "step": 0.5, "repeat": 0.3, "final": "short", "punk": True},
    "metal": {"form": "sentence", "rhythm": "straight", "step": 0.5, "leap": 0.16, "hook_leap": True, "metal": True},
    "grunge": {"form": "sentence", "rhythm": "straight", "step": 0.5, "repeat": 0.3, "grunge": True},
    "hypnotic": {"form": "ostinato", "rhythm": "mixed", "step": 0.65, "repeat": 0.3},
    # la big band: nelle sezioni del tema il riff (core.melody_bigband), nell'assolo la linea del jazz
    "bigband": {"form": "sequence", "rhythm": "synco", "step": 0.6, "leap": 0.15, "tensions": True, "pickup": 0.12,
                "bebop_end": 0.35, "anticipation": 0.5, "chart": True},
    "afro": {"form": "call", "rhythm": "straight", "step": 0.55, "repeat": 0.25},
}


def melody_character(name, role: str = "") -> dict:
    """Il carattere (vedi MELODY_CHARACTERS) per nome (o gia' come dizionario); nella strofa quello della strofa, se il genere
    lo ha; {} se non c'e'."""
    ch = MELODY_CHARACTERS.get(name, {}) if isinstance(name, str) else dict(name or {})
    if role == "verse" and ch.get("verse") in MELODY_CHARACTERS:
        ch = {**ch, **MELODY_CHARACTERS[ch["verse"]]}
    return ch


# ---------------------------------------------------------------------------
# Motivo e sviluppo
# ---------------------------------------------------------------------------

CANDIDATES_FIRST = 48         # frasi candidate per una frase nuova (il motivo di A o di B), fra cui il punteggio sceglie
CANDIDATES_REPEAT = 16        # per una frase che riprende il motivo gia' scelto (A', la ripresa): cambiano lo sviluppo e la cadenza
_STEP_WEIGHTS = {-3: 0.3, -2: 0.9, -1: 5.0, 0: 1.0, 1: 5.0, 2: 0.9, 3: 0.3}
# i motivi ad arpeggio dei balli (gradi della scala dalla prima nota): su, giu', su e ritorno
_ARPEGGIO_MOTIFS = ((0, 2, 4, 7), (0, 2, 4, 2), (4, 2, 0, 2), (7, 4, 2, 0), (0, 2, 4, 3), (2, 4, 7, 6))


def _cadence_start(bar_beats: float, compound: bool) -> float:
    """Dove, nella battuta di cadenza, parte la nota finale lunga (la seconda meta' della battuta)."""
    pulses = _pulses(bar_beats, compound)
    stop = max(1, (len(pulses) + 1) // 2) if len(pulses) > 1 else 0
    return pulses[stop][0] if stop < len(pulses) else 0.0


def _new_motif(bar_beats: float, compound: bool, density: int, rng: random.Random, flatten: float, syncopation: float,
               role: str, hook: bool, simple: bool, ch: Optional[dict] = None) -> dict:
    """Il motivo: una battuta di ritmo (con almeno una nota lunga) e un profilo di 3-6 note come gradi della scala relativi
    alla prima (0, +1, +2, -1...): non e' legato alle altezze, si sposta dove serve. Il gancio del ritornello ('hook') e' piu'
    semplice (3-5 note, ritmo regolare), parte con un salto piu' ampio e poi scende per gradi; nella strofa piu' note ribattute
    (come un parlato). 'simple' (variabilita' 0): il motivo piu' semplice, senza caso."""
    ch = ch or {}
    mode = ch.get("rhythm", "mixed")
    if mode == "straight":
        syncopation = 0.0
    elif mode in ("synco", "offbeat"):
        syncopation = max(syncopation, 1.0)
    best = None
    for _try in range(30):
        rhythm = _bar_rhythm(bar_beats, compound, density, False, rng, flatten, 0.0 if hook and mode != "synco" else syncopation,
                             dotted=ch.get("dotted", True))
        if mode == "offbeat" and not compound:                 # parte in levare: mezzo tempo di pausa, poi le note
            rhythm = [(t + 0.5, min(d, bar_beats - t - 0.5)) for t, d in rhythm if t + 0.5 < bar_beats - 1e-6]
        score = 0
        if mode == "synco" and any(abs(t % 1 - 0.5) < 1e-6 and d >= 1.0 - 1e-6 for t, d in rhythm):
            score += 2                                         # almeno una nota lunga sul «e»
        elif mode == "synco":
            score -= 1
        if 3 <= len(rhythm) <= (5 if hook else 6):
            score += 2
        if any(d >= 1.5 - 1e-6 for _t, d in rhythm) or rhythm[-1][0] + rhythm[-1][1] < bar_beats - 0.5 - 1e-6:
            score += 2
        if best is None or score > best[0]:
            best = (score, rhythm)
        if score >= (6 if mode == "synco" else 4):
            break
    rhythm = best[1]
    if ch.get("pickup") and not compound and rng.random() < ch["pickup"]:
        # il jazz: il motivo parte sul «e» dell'1 (negli standard una battuta su cinque parte in levare)
        rhythm = [(t + 0.5, min(d, bar_beats - t - 0.5)) for t, d in rhythm if t + 0.5 < bar_beats - 1e-6] or rhythm
    n = len(rhythm)
    if simple:
        steps = [0, 1, 2, 1, 0, -1][:n]
    elif ch.get("arpeggio") and n >= 3 and rng.random() < ch["arpeggio"]:
        # l'accordo spezzato dei balli (in gradi: tonica, terza, quinta, ottava), poi per grado
        steps = list(rng.choice(_ARPEGGIO_MOTIFS))
        while len(steps) < n:
            steps.append(steps[-1] + rng.choice((-1, 1)))
        return {"rhythm": rhythm, "steps": steps[:n], "arpeggio": True}
    else:
        weights = dict(_STEP_WEIGHTS)
        if ch.get("speech"):
            weights[0] = 6.0                                  # il parlato (rap, strofa del grunge): note ribattute
        elif role == "verse" and not ch.get("arpeggio"):
            weights[0] = 3.0
        elif hook:
            weights[0] = 0.5
        if ch.get("repeat", 0.2) >= 0.3:
            weights[0] = max(weights[0], 3.0)
        steps = [0]
        for i in range(1, n):
            w = dict(weights)
            if hook and i == 1:
                w = {2: 3.0, 3: 2.0, 4: 1.0, -2: 1.5, -3: 1.0}    # l'attacco del gancio: un salto, poi si scende
                if ch.get("hook_leap"):
                    w = {3: 3.0, 4: 3.0, 5: 1.5, -3: 1.5, -4: 1.0}   # rock e ballata: un salto largo
            elif hook and i >= 2 and steps[-1] >= 2:
                w = {-1: 4.0, -2: 2.0, 0: 0.6}
            if i >= 2 and steps[-1] == steps[-2] and steps[-1] != 0 or (i >= 2 and steps[-1] - steps[-2] != 0 and abs(steps[-1] - steps[-2]) >= 3):
                w = {k: v for k, v in w.items() if k * (steps[-1] - steps[-2]) <= 0}    # dopo un salto si torna indietro
            if not ch.get("tensions") and not (hook and i <= 2) and any(abs(b - a) >= 2 for a, b in zip(steps, steps[1:])):
                w = {k: v for k, v in w.items() if abs(k) <= 1} or w           # un solo salto per motivo, poi per grado
            keys = [k for k in w if w[k] > 0]
            steps.append(steps[-1] + rng.choices(keys, weights=[w[k] for k in keys])[0])
        if all(x == steps[0] for x in steps):
            steps[-1] += 1
        # l'imprevisto: una nota lontana (una sesta o una settima), poi si torna; quanto spesso dipende dai salti del carattere
        # (il rock salta, il valzer e il minuetto quasi mai; nel jazz piu' spesso: negli standard i salti sono il 15 %)
        surprise = 0.6 if ch.get("tensions") else min(0.5, 0.3 * ch.get("leap", 0.10) / 0.10)
        if not hook and n >= 4 and rng.random() < surprise:
            j = rng.randrange(1, n - 1)
            steps[j] += rng.choice((-4, 4, 5))
    return {"rhythm": rhythm, "steps": steps}


def _phrase_items(motif: dict, bars: int, bar_beats: float, compound: bool, start_idx: int, ops: dict) -> list:
    """Lo sviluppo del motivo su una frase di 'bars' battute: [(inizio, durata, grado della scala)]; l'ultima voce e' la nota di
    cadenza (grado None, la sceglie la cadenza). Battuta 0: il motivo; battute di mezzo: ripetizione, sequenza (un grado sopra o
    sotto) o frammentazione (la testa del motivo ripetuta, che accelera); ultima: la testa del motivo e la nota lunga."""
    half = _cadence_start(bar_beats, compound)
    cut = half + ops.get("cut_extra", 0.0)               # la nota di cadenza arriva a meta' battuta o un po' piu' tardi
    notes = [(t, d, start_idx + s) for (t, d), s in zip(motif["rhythm"], motif["steps"])]
    head = [(t, min(d, cut - t), s) for t, d, s in notes if t < cut - 1e-6]
    out = []
    for b in range(bars):
        base = b * bar_beats
        if b == bars - 1:                                                # la battuta di cadenza (anche se la frase ne ha una sola)
            shift = ops["cadence"] if b > 0 else 0
            out += [(base + t, d, g + shift) for t, d, g in head]
            out.append((base + cut, min(bar_beats - cut, ops.get("final_len", 99.0)), None))
        elif b == 0:
            out += [(base + t, d, g) for t, d, g in notes]
        else:
            kind, k = ops["mid"][b - 1]
            if ops.get("form") == "call":                # botta e risposta: il motivo a meta' battuta, poi la pausa della band
                out += [(base + t, d, g + k) for t, d, g in head]
            elif kind == "shift":                          # lo stesso motivo spostato di mezzo tempo: un anticipo, una sincope
                out += [(base + t + 0.5, min(d, bar_beats - t - 0.5), g + k) for t, d, g in notes if t + 0.5 < bar_beats - 1e-6]
            elif kind == "inv":                          # il rovescio del motivo (nel contrasto)
                out += [(base + t, d, 2 * start_idx - g + k) for t, d, g in notes]
            elif kind == "frag" and 2 * cut <= bar_beats + 1e-6:
                out += [(base + t, d, g + k) for t, d, g in head]
                out += [(base + cut + t, d, g + k + ops.get("frag_step", 1)) for t, d, g in head]
            else:
                out += [(base + t, d, g + (k if kind != "exact" else 0)) for t, d, g in notes]
    return out


def _random_ops(bars: int, rng: random.Random, contrast: bool = False, bar_beats: float = 4.0, syncopation: float = 0.0,
                ch: Optional[dict] = None, last_phrase: bool = True) -> dict:
    """Lo sviluppo di una frase, a caso ma secondo la forma del genere (vedi MELODY_CHARACTERS)."""
    ch = ch or {}
    form = ch.get("form", "sentence")
    mid = []
    direction = rng.choice((-1, 1)) if form == "sequence" else 1
    for b in range(1, bars - 1):
        if form == "period":
            mid.append(rng.choices((("exact", 0), ("seq", -1), ("seq", 1)), weights=(4, 2, 1))[0])
        elif form == "sequence":
            mid.append(("seq", direction * (1 if b == 1 else 2)))          # sempre nello stesso verso, un grado e poi due
        elif form == "ostinato":
            mid.append(("exact", 0))
        elif form == "call":
            mid.append(rng.choices((("exact", 0), ("seq", -1), ("seq", 1)), weights=(3, 2, 2))[0])
        elif b == 1:
            mid.append(rng.choices((("exact", 0), ("seq", -1), ("seq", 1), ("seq", -2), ("seq", 2), ("shift", 0), ("shift", -1),
                                    ("inv", 0)), weights=(3, 3, 2, 2, 1, 2 * (syncopation > 0), 1 * (syncopation > 0), 2 if contrast else 0))[0])
        else:
            mid.append(rng.choices((("frag", 0), ("frag", -1), ("frag", 1), ("seq", -1), ("seq", 1), ("exact", 0)),
                                   weights=(3, 2, 2, 1, 1, 1))[0])
    if form == "period":
        cadence = rng.choice((-2, -1, -1))                   # la risposta scende
    elif form == "sequence":
        cadence = direction * (1 if bars <= 2 else 3)         # la sequenza continua fino alla cadenza
    elif form == "ostinato":
        cadence = 0
    else:
        cadence = rng.choice((-2, -1, -1, 0, 1))
    ops = {"mid": mid, "cadence": cadence, "frag_step": rng.choice((1, -1)), "form": form,
           "cut_extra": 0.5 if bar_beats >= 4 - 1e-6 and syncopation > 0 and rng.random() < 0.3 and form != "call" else 0.0}
    if ch.get("run_on") and not last_phrase and bar_beats >= 4 - 1e-6 and rng.random() < ch["run_on"]:
        ops["cut_extra"], ops["final_len"] = 1.0, 1.0          # i balli: la frase corre fino all'ultimo tempo, la cadenza e' di un tempo
    elif ch.get("final") == "short" and not last_phrase:
        ops["final_len"] = 1.0                               # la nota di cadenza di un tempo, poi la pausa (punk, funk, rock)
    if form == "call" and not last_phrase:
        ops["final_len"] = 1.0
    if ch.get("bebop_end") and not last_phrase and bar_beats >= 4 - 1e-6 and rng.random() < ch["bebop_end"]:
        ops["cut_extra"], ops["final_len"] = 0.5, 1.0          # il «du-BA» del bebop: la nota finale in levare, breve, poi la pausa
    return ops


def _bar_signatures(notes, bar_beats: float):
    bars: Dict[int, list] = {}
    for start, duration, pitch in sorted(notes):
        bars.setdefault(int(start // bar_beats + 1e-6), []).append((round(start % bar_beats, 3), round(duration, 3), pitch))
    return bars


def melody_score(notes, chords, role: str = "", bar_beats: float = 4.0, previous=(), lead: Optional[int] = None,
                 low: Optional[int] = None, high: Optional[int] = None, want_peak: bool = False,
                 compound: bool = False, above: Optional[int] = None, character: Optional[dict] = None, scale=None) -> float:
    """Il punteggio di una frase 'notes' ([(inizio in beat, durata, nota MIDI)]) sugli accordi 'chords': piu' alto e' meglio
    (0 = nessun difetto). Premia il moto per grado (60-70 %), pochi salti e seguiti da un moto contrario, poche note ribattute e
    poche terze (un arpeggio), le battute che ripetono quelle di 'previous' o della frase stessa (stesse note o in sequenza:
    nel ritornello almeno la meta', nella strofa almeno il 30 %), un solo culmine nella seconda meta' della frase (lungo e
    sul tempo se 'want_peak'), le note fuori accordo sul tempo forte risolte per grado, la nota finale lunga, l'estensione
    contenuta, un respiro (pausa o nota lunga) ogni due battute e almeno tre durate diverse. 'role': "chorus", "verse" o ""
    (cambia le soglie delle ripetizioni e delle note ribattute); 'lead': la nota prima della frase. 'scale' (le classi di altezza
    della scala): le battute ripetute si contano per gradi della scala, cosi' vale anche la sequenza diatonica.
    Poi, misurato su melodie vere (1.128 di pubblico dominio): al massimo tre note uguali di fila; lo stesso ritmo nel 70-90 %
    delle battute e al massimo quattro durate diverse nella sezione; nel ritornello un solo culmine, almeno una quinta di
    estensione e almeno tre note diverse in ogni battuta che non sia la cadenza."""
    notes = sorted(notes)
    if not notes:
        return -100.0
    pitches = ([lead] if lead is not None else []) + [p for _s, _d, p in notes]
    steps = [b - a for a, b in zip(pitches, pitches[1:])]
    n = max(1, len(steps))
    cost = 0.0
    step_share = sum(1 <= abs(s) <= 2 for s in steps) / n
    ch = character or {}
    cost += 6.0 * max(0.0, ch.get("step", 0.65) - step_share)
    leaps = [i for i, s in enumerate(steps) if abs(s) >= 5]
    cost += 8.0 * max(0.0, len(leaps) / n - ch.get("leap", 0.10))
    if ch.get("tensions"):
        cost += 6.0 * max(0.0, ch.get("leap", 0.10) - len(leaps) / n)   # il jazz salta anche: troppo pochi salti costano
    for i in leaps:
        if i + 1 < len(steps) and steps[i + 1] * steps[i] >= 0:
            cost += 1.2                                    # un salto non seguito da un moto contrario
    same = sum(s == 0 for s in steps) / n
    cost += 4.0 * max(0.0, same - ch.get("repeat", 0.35 if role == "verse" else 0.2))
    if ch.get("speech"):
        cost += 3.0 * max(0.0, ch["repeat"] - same)            # il parlato: le note ribattute devono esserci
    cost += 2.0 * max(0.0, sum(3 <= abs(s) <= 4 for s in steps) / n - ch.get("third", 0.2))
    # niente martello: al massimo tre note uguali di fila (nelle melodie vere la serie piu' lunga e' in media 2,5-2,9)
    run = longest = 1
    for s_ in steps:
        run = run + 1 if s_ == 0 else 1
        longest = max(longest, run)
    if not ch.get("speech"):
        cost += 4.0 * max(0, longest - 3)
    # ripetizione: le battute di questa frase uguali (o in sequenza) a un'altra, qui o prima
    mine = _bar_signatures(notes, bar_beats)
    everything = list(previous) + notes
    pool = _bar_signatures(everything, bar_beats)
    if len(pool) > 1:
        if scale:
            def key(b):                                    # per gradi della scala: anche la sequenza diatonica
                first = _scale_degree(b[0][2], scale)
                return tuple((o, d, _scale_degree(p, scale) - first) for o, d, p in b)
        else:
            def key(b):
                return tuple((o, d, p - b[0][2]) for o, d, p in b)
        keys = [key(b) for b in pool.values()]
        hit = sum(keys.count(key(b)) > 1 for b in mine.values()) / len(mine)
        cost += (8.0 if role == "chorus" else 5.0) * max(0.0, (0.8 if role == "chorus" else 0.5) - hit)
        # il ritmo: nelle melodie vere torna nel 70-84 % delle battute (SoundText era al 59 %); sopra il 90 % e' monotono
        rhythms = [tuple((o, d) for o, d, _p in b) for b in pool.values()]
        rhit = sum(rhythms.count(tuple((o, d) for o, d, _p in b)) > 1 for b in mine.values()) / len(mine)
        cost += 4.0 * max(0.0, 0.7 - rhit) + 3.0 * max(0.0, rhit - 0.9)
    # poche durate: nelle melodie vere 3-4 in tutto il brano (SoundText era a 4,9)
    cost += 1.0 * max(0, len({round(d, 3) for _s, d, _p in everything}) - 4)
    # un solo culmine, nella seconda meta'
    top = max(p for _s, _d, p in notes)
    tops = [n for n in notes if n[2] == top]
    cost += 1.0 * min(3, len(tops) - 1)
    begin, end = notes[0][0], notes[-1][0] + notes[-1][1]
    if tops[0][0] < begin + (end - begin) / 2 - 1e-6 and len(notes) > 3:
        cost += 0.5
    if len(notes) > 3 and all(n is notes[0] or n is notes[-1] for n in tops):
        cost += 1.5                                       # l'apice sta dentro la frase, non sulla prima o sull'ultima nota
    if above is not None and top <= above:
        cost += 3.0                                       # il culmine del ritornello sta sopra tutto il resto
    if want_peak and not (tops[0][1] >= 1.5 - 1e-6 and _strength(tops[0][0], tops[0][1], bar_beats, compound) == "strong"):
        cost += 2.0
    # tensione e risoluzione: una nota fuori dall'accordo sul tempo forte si risolve per grado
    if chords:
        spans = sorted(chords, key=lambda c: c.start_beat)
        for i, (s, d, p) in enumerate(notes):
            if _strength(s, d, bar_beats, compound) != "strong":
                continue
            span = spans[0]
            for c in spans:
                if c.start_beat <= s + 1e-6:
                    span = c
            good = set(_chord_pcs(span))
            if ch.get("tensions"):
                good |= set(_jazz_tensions(span, range(12)))     # nel jazz la nona e la sesta sul tempo forte non sono da risolvere
            if p % 12 not in good:
                cost += 0.2 if i + 1 < len(notes) and abs(notes[i + 1][2] - p) <= 2 else 1.5
        if ch.get("tensions"):
            # la linea delle note guida: al cambio d'accordo la prima nota forte e' la terza o la settima del nuovo accordo, a un
            # semitono o un tono dalla nota prima (la settima di Dm7 che scende alla terza di G7)
            for span in spans[1:]:
                if not begin < span.start_beat < end:
                    continue
                at = next((k for k, n in enumerate(notes) if n[0] >= span.start_beat - 1e-6
                           and _strength(n[0], n[1], bar_beats, compound) == "strong"), None)
                if at is None or at == 0 or notes[at][0] >= span.start_beat + span.duration_beats - 1e-6:
                    continue
                interval = (notes[at][2] - span.root_pc) % 12
                if interval in (span.third, span.seventh) and abs(notes[at][2] - notes[at - 1][2]) <= 2:
                    cost -= 0.6
    last = notes[-1]
    if last[1] < 1.0 - 1e-6:
        cost += 2.0                                       # la cadenza e' una nota lunga
    spread = top - min(p for _s, _d, p in notes)
    cost += 0.4 * max(0, spread - 18)
    if low is not None and high is not None:
        cost += 1.0 * sum(not low <= p <= high for _s, _d, p in notes)
    # respiro: in ogni finestra di due battute una nota lunga o una pausa (non nei balli, che corrono a ottavi)
    first_bar = int(begin // bar_beats + 1e-6)
    for w in range(first_bar, int(end // bar_beats - 1e-6) + 1, 2) if ch.get("breath_rule", True) else ():
        lo, hi = w * bar_beats, (w + 2) * bar_beats
        inside = [n for n in notes if lo - 1e-6 <= n[0] < hi - 1e-6]
        if inside and not (any(n[1] >= 1.5 - 1e-6 for n in inside)
                           or any(b[0] - (a[0] + a[1]) >= 0.5 - 1e-6 for a, b in zip(inside, inside[1:]))):
            cost += 1.0
    cost += 1.5 * max(0, 3 - len({round(d, 3) for _s, d, _p in notes}))
    if role == "chorus" and sum(d >= 1.5 - 1e-6 for _s, d, _p in notes) / len(notes) < ch.get("long_share", 0.2):
        cost += 1.0
    if role == "chorus":
        # il gancio senza martello: almeno una quinta di estensione nel ritornello e tre note diverse in ogni battuta del motivo
        span_all = [p for _s, _d, p in everything]
        cost += 0.5 * max(0, 7 - (max(span_all) - min(span_all)))
        bars_mine = sorted(mine)
        for b in bars_mine[:-1]:
            if len(mine[b]) >= 3 and len({p for _o, _d, p in mine[b]}) < 3:
                cost += 1.0
        if want_peak:
            # la frase del culmine (la B del ritornello): la sua nota piu' alta non c'era gia' e non torna
            peak = max(span_all)
            cost += 1.5 * min(3, sum(p == peak for p in span_all) - 1)
    cost += _corpus_cost(pitches, notes, scale, bar_beats, compound, ch)
    return -cost


# Il modello delle melodie vere (core/melody_stats.py, scritto da tools/statistiche_melodie.py): None se manca
_MODEL_CACHE: dict = {}
CORPUS_WEIGHT = 1.5          # il peso del termine dei trigrammi in melody_score
FIGURE_WEIGHT = 1.0          # il peso delle figure ritmiche che nelle melodie vere non ci sono


def _corpus_model() -> Optional[dict]:
    if "model" not in _MODEL_CACHE:
        try:
            from .melody_stats import MODEL
        except ImportError:
            MODEL = None
        _MODEL_CACHE["model"] = MODEL
    return _MODEL_CACHE["model"]


def _trigram_logp(model: dict, trigram) -> float:
    """Il logaritmo della probabilita' dell'intervallo 'trigram[2]' (in gradi della scala) dopo i due 'trigram[:2]'. Dove la
    coppia prima e' rara la probabilita' si mescola con quella dopo il solo intervallo precedente, e questa con quella del solo
    intervallo (backoff): un contesto visto poche volte non da' una probabilita' alta per caso, un intervallo mai visto non vale
    meno infinito."""
    counts = _MODEL_CACHE.get(("counts", id(model)))
    if counts is None:                                       # coppie, intervalli dopo un intervallo, intervalli da soli
        pairs, after, single, after_total = {}, {}, {}, {}
        for (a, b, c), v in model["trigrams"].items():
            pairs[(a, b)] = pairs.get((a, b), 0) + v
            after[(b, c)] = after.get((b, c), 0) + v
            after_total[b] = after_total.get(b, 0) + v
            single[c] = single.get(c, 0) + v
        counts = (pairs, after, after_total, single, sum(single.values()))
        _MODEL_CACHE[("counts", id(model))] = counts
    pairs, after, after_total, single, total = counts
    a, b, c = trigram
    p1 = (single.get(c, 0) + 0.5) / (total + 0.5 * 15)
    p2 = (after.get((b, c), 0) + 20 * p1) / (after_total.get(b, 0) + 20)
    p3 = (model["trigrams"].get((a, b, c), 0) + 20 * p2) / (pairs.get((a, b), 0) + 20)
    return math.log(p3)


def _corpus_cost(pitches, notes, scale, bar_beats: float, compound: bool, ch: dict) -> float:
    """Il termine delle melodie vere (6): quanto gli intervalli della frase, in gradi della scala, sono meno probabili che nelle
    melodie vere (trigrammi), e la quota di battute con una figura ritmica che nelle melodie vere non c'e'. Pesa insieme alle
    regole e non al loro posto; non vale per il parlato, ne' per il jazz (le melodie del corpus sono corali e musica popolare),
    ne' sulle scale pentatoniche e blues (un grado li' e' un altro intervallo), e le figure non valgono nei generi sincopati,
    che il corpus non conosce."""
    model = _corpus_model()
    if not model or not scale or len(set(scale)) != 7 or ch.get("speech") or ch.get("tensions"):
        return 0.0                                           # i gradi del modello sono quelli di scale di sette note
    cost = 0.0
    degrees = [_scale_degree(p, scale) for p in pitches]
    ints = [max(-7, min(7, int(round(b - a)))) for a, b in zip(degrees, degrees[1:])]
    trigrams = list(zip(ints, ints[1:], ints[2:]))
    if trigrams:
        mean = sum(_trigram_logp(model, t) for t in trigrams) / len(trigrams)
        cost += CORPUS_WEIGHT * max(0.0, model["trigram_mean_logp"] - mean)
    if ch.get("rhythm") in ("straight", "slow", "mixed"):
        meter = ({3: "6/8"} if compound else {2: "2/4", 3: "3/4", 4: "4/4"}).get(int(round(bar_beats)), "")
        figures = model["figures"].get(meter, {})
        if figures:
            bars: dict = {}
            for s, _d, _p in notes:
                bars.setdefault(int(s // bar_beats + 1e-6), []).append(s % bar_beats)
            if bars:
                unknown = sum(",".join(str(int(round(o * 2))) for o in sorted(set(b))) not in figures for b in bars.values())
                cost += FIGURE_WEIGHT * unknown / len(bars)
    return cost


# ---------------------------------------------------------------------------
# Generatore
# ---------------------------------------------------------------------------

# Le scale per genere (8.8.3), come gradi dalla tonica: (maggiore, minore); None = la scala di sempre. Le note dell'accordo che
# non ne fanno parte si aggiungono comunque (vedi _allowed_pcs).
SCALE_KINDS = {"pentatonic": ((0, 2, 4, 7, 9), (0, 3, 5, 7, 10)),
               "blues": ((0, 2, 3, 4, 7, 9), (0, 3, 5, 6, 7, 10)),
               "harmonic_minor": (None, (0, 2, 3, 5, 7, 8, 11)),
               # le scale modali dei generi da groove: misolidia in maggiore, dorica in minore (funk, soul, lo-fi, reggae)
               "groove": ((0, 2, 4, 5, 7, 9, 10), (0, 2, 3, 5, 7, 9, 10)),
               # rock: misolidia in maggiore, blues in minore
               "rock": ((0, 2, 4, 5, 7, 9, 10), (0, 3, 5, 6, 7, 10)),
               # bebop maggiore (con la sesta bemolle di passaggio): jazz e swing; in minore la scala di sempre
               "bebop": ((0, 2, 4, 5, 7, 8, 9, 11), None),
               # frigia dominante in maggiore (balcanico: do re b mi fa sol la b si b), minore armonica in minore
               "latin": ((0, 2, 4, 5, 7, 9, 11), (0, 2, 3, 5, 7, 9, 11)),           # maggiore e minore melodico: la melodia latina sale con la sesta e la settima naturali
    "classical": ((0, 2, 4, 5, 7, 9, 11), (0, 2, 3, 5, 7, 8, 11)),       # minore armonica: valzer e ballate hanno la sensibile
    "modal": ((0, 2, 4, 6, 7, 9, 11), (0, 2, 3, 5, 7, 9, 10)),           # lidia e dorica: elettronica e colonne sonore
    "phrygian_dominant": ((0, 1, 4, 5, 7, 8, 10), (0, 2, 3, 5, 7, 8, 11)),
               # metal: blues in maggiore, frigia in minore (do re b mi b fa sol la b si b)
               "metal": ((0, 2, 3, 4, 7, 9), (0, 1, 3, 5, 7, 8, 10))}


def _phrase_plan(spec: dict, total: float, bar_beats: float, meter: Optional[str]):
    """Le frasi del brano (la forma dello stile, tagliata sulla lunghezza): (composto?, battiti di una frase, inizi, battute,
    [(etichetta, chiusura)]). L'ultima frase non resta tagliata a meta'."""
    compound = bool(meter) and meter.replace(" ", "").endswith("/8") and int(meter.split("/")[0]) % 3 == 0
    phrase_bars = int(spec.get("phrase_bars", 4 if bar_beats <= 3 + 1e-6 else 2))
    phrase_beats = phrase_bars * bar_beats
    # frasi di lunghezza diversa (8.4): una frase B puo' durare piu' battute delle A ("b_bars" dello stile)
    form = spec["form"]
    long_b = (int(spec.get("b_bars", phrase_bars))
              if total >= sum(int(spec.get("b_bars", phrase_bars)) if f[0][0] == "B" else phrase_bars for f in form) * bar_beats - 1e-9
              else phrase_bars)                      # la B lunga solo se c'e' posto per tutta la forma (A A' B A)

    def bars_of(label: str) -> int:
        return long_b if label[0] == "B" else phrase_bars
    # Le frasi devono stare nella lunghezza: l'ultima non resta tagliata a meta' (finiva su una croma qualsiasi invece che sulla
    # cadenza). Una B che non ci sta diventa la ripresa di A; l'ultima frase dura le battute che restano.
    starts: List[float] = []
    lengths: List[int] = []
    phrase_form: List[Tuple[str, str]] = []
    cursor = 0.0
    while not starts or cursor < total - 1e-9:
        label, ending = form[len(starts) % len(form)]
        remaining = max(1, math.ceil((total - cursor) / bar_beats - 1e-9))
        if label[0] == "B" and bars_of(label) > remaining:
            label, ending = "A", "closed"
        starts.append(cursor)
        lengths.append(min(bars_of(label), remaining))
        phrase_form.append((label, ending))
        cursor += lengths[-1] * bar_beats
    return compound, phrase_beats, starts, lengths, phrase_form


def _phrase_register(tonic: int, octave: int, range_low: int, range_high: int, comfort_high: Optional[int]):
    """Il registro della melodia: (centro, nota piu' bassa, nota piu' alta)."""
    # Registro: intorno alla tonica dell'ottava scelta, dentro l'estensione.
    # il tetto dove lo strumento suona pieno conta anche qui: il centro non sale oltre (un flauto in Mi saliva di un'ottava
    # perche' il Mi sta due semitoni sotto il suo limite, e poi arrivava al la6)
    reach = min(range_high, comfort_high) if comfort_high else range_high
    margin = 5 if reach < range_high else 7                    # sotto il tetto resta almeno l'ottava sopra la nota piu' bassa
    center = midi_note(tonic, octave)
    while center > reach - margin and center - 12 >= range_low - (5 if reach < range_high else 0):
        center -= 12
    while center < range_low + 5 and center + 12 <= reach - margin:
        center += 12
    low, high = max(range_low, center - 7), min(range_high, center + 17)
    if high - low < 12:
        low, high = range_low, range_high
    if comfort_high:
        # dove il fiato suona pieno: un tetto sopra il registro (non lo sposta), almeno un'ottava sopra la nota piu' bassa
        high = max(low + 12, min(high, comfort_high))
    return center, low, high


class _PhraseBuilder:
    """Costruisce le frasi della melodia a frasi (vedi generate_phrase_melody): tiene le scelte fisse del brano (armonia, metrica,
    variabilita', carattere) e i motivi gia' usati; ogni metodo restituisce (ritmo, note) di una frase."""

    def __init__(self, harmony, scale_notes, tonic, bar_beats, compound, amount, free, rng, intensity, role, syncopation, ch,
                 rseed, n_phrases):
        self.harmony, self.scale_notes, self.tonic = harmony, scale_notes, tonic
        self.bar_beats, self.compound, self.amount, self.free, self.rng = bar_beats, compound, amount, free, rng
        self.intensity, self.role, self.syncopation, self.ch = intensity, role, syncopation, ch
        self.rseed, self.n_phrases = rseed, n_phrases
        self.new_motifs: Dict[Tuple[str, int, int], dict] = {}
        self.motifs: Dict[Tuple[str, int, int], dict] = {}

    def ok_pcs_for(self, span, strength, onset_abs, duration):
        """Le classi di altezza ammesse per una nota di un certo peso (le regole di _realize)."""
        bar_beats, compound, harmony = self.bar_beats, self.compound, self.harmony
        chord = _chord_pcs(span)
        half_bar = (not compound and bar_beats >= 4 - 1e-6 and abs(onset_abs % bar_beats - 2.0) < 1e-6
                    and duration <= 1.0 + 1e-6 and not self.ch.get("tensions"))
        if strength == "strong" and half_bar:
            # il terzo tempo del 4/4, su una nota breve: una nota dell'accordo non e' obbligatoria, una di passaggio o di volta va
            # bene (il punteggio vuole che si risolva per grado): piu' moto per grado, come nelle melodie vere
            strength = "beat"
        if strength == "strong":
            pcs = [pc for pc in chord if not any((pc - other) % 12 in (1, 11) for other in chord if other != pc)] or chord
            if self.ch.get("tensions"):
                # il jazz: la settima anche sul primo tempo (l'accompagnamento la suona); le tensioni sulle note lunghe
                if duration >= 1.0 - 1e-6:
                    pcs = pcs + [pc for pc in _jazz_tensions(span, harmony.scale_pcs) if pc not in pcs]
            elif abs(onset_abs % bar_beats) < 1e-6 and span.seventh is not None:
                # sul primo tempo meglio la fondamentale, la terza o la quinta: la settima l'accompagnamento non sempre la suona
                pcs = [pc for pc in pcs if (pc - span.root_pc) % 12 != span.seventh] or pcs
        else:
            pcs = _allowed_pcs(harmony.scale_pcs, span)
            on_quarter = abs(onset_abs - round(onset_abs)) < 1e-6
            if strength == "beat" or (on_quarter and (compound or abs(bar_beats - round(bar_beats)) > 1e-6)):
                bass = span.bass_pc if span.bass_pc is not None else span.root_pc
                avoid = {(bass + 6) % 12}
                if duration > 0.5 + 1e-6 or self.ch.get("tensions") or half_bar:
                    # una nota di un ottavo sul tempo e' di passaggio: la seconda minore con l'accordo resta solo sulle note piu' lunghe
                    # e sul terzo tempo (che pesa come quello di un'appoggiatura)
                    avoid |= {(pc + d) % 12 for pc in chord for d in (1, -1)}
                pcs = [pc for pc in pcs if pc not in avoid or pc in chord] or pcs
        if harmony.bass and (abs(onset_abs - round(onset_abs)) < 1e-6 or duration >= 1.0 - 1e-6):
            clash = {(b + 6) % 12 for b in harmony.bass_at(onset_abs)}
            pcs = [pc for pc in pcs if pc not in clash] or pcs
        return pcs

    def new_phrase(self, p, letter, ending, density, start, bars, base, height, ceiling, last_phrase, notes, prev, prev2):
        """La frase costruita dal motivo: fra molte candidate (motivo, nota di partenza, sviluppo, cadenza) si tiene quella che
        ha il punteggio migliore (melody_score). Una frase che riprende il motivo (A', la ripresa) tiene motivo, partenza e
        battute di mezzo, e prova solo cadenze diverse: le prime battute tornano uguali."""
        amount, bar_beats, ch, compound, free = self.amount, self.bar_beats, self.ch, self.compound, self.free
        harmony, intensity, new_motifs, role = self.harmony, self.intensity, self.new_motifs, self.role
        rseed, scale_notes, syncopation, tonic = self.rseed, self.scale_notes, self.syncopation, self.tonic
        key = (letter, density, bars)
        stored = new_motifs.get(key)
        if stored is None and intensity == "build":
            stored = next((m for (lt, _dn, nb), m in new_motifs.items() if lt == letter and nb == bars), None)
        hook = role == "chorus" and letter == "A"
        # il contrasto: la strofa sta piu' in basso del ritornello (il registro medio voluto e' piu' basso)
        wanted_mean = base + height * (0.4 if role == "verse" else 0.55)
        mid_idx = min(range(len(scale_notes)), key=lambda i: abs(scale_notes[i] - (base + height * 0.3)))
        top_ok = ceiling if ceiling is not None else harmony.high
        section_top = max((n[2] for n in notes), default=None)
        def same_over(length):
            return bool(stored) and all(
                _chord_pcs(harmony.chord_at(start + t)) == _chord_pcs(harmony.chord_at(stored["start"] + t))
                for t in [i * 0.5 for i in range(int(length * 2))])
        same_chords = same_over(bars * bar_beats)
        same_first = same_over(bar_beats)                  # almeno la prima battuta, il motivo, ha gli stessi accordi
        # stessi accordi: il motivo torna identico (tutta la frase tranne la cadenza; con la variabilita' delle note, la prima battuta)
        hold_until = float("inf") if amount.notes < 0.3 and same_chords else bar_beats - 1e-6
        found = []
        for k in range(CANDIDATES_REPEAT if stored else CANDIDATES_FIRST):
            crng = random.Random(f"{rseed}/{p}/{letter}/{k}")
            if stored:
                motif = stored["motif"]
                # la ripresa puo' partire un grado piu' sopra o sotto (la sequenza) se l'armonia sposta il motivo
                start_idx = max(0, min(len(scale_notes) - 1, stored["start_idx"] + (0 if k < 4 or same_first
                                                                                   else crng.choice((-2, -1, 1, 2)))))
                ops = {**stored["ops"], "cadence": stored["ops"]["cadence"] if k < CANDIDATES_REPEAT // 2
                       else crng.choice((-2, -1, -1, 0, 1))}
                ops.pop("final_len", None)
                if "final_len" in stored["ops"] and not last_phrase:         # l'ultima frase del brano tiene la nota fino in fondo
                    ops["final_len"] = stored["ops"]["final_len"]
            else:
                motif = _new_motif(bar_beats, compound, density, crng, amount.rhythm, syncopation, role, hook,
                                   simple=not free, ch=ch)
                start_idx = max(0, min(len(scale_notes) - 1, mid_idx + crng.randint(-3, 3)))
                if motif.get("arpeggio"):
                    # l'accordo spezzato poggia sulla fondamentale (la nota piu' bassa del motivo se scende): se partisse da un
                    # grado qualsiasi le note forti, riportate sull'accordo, lo farebbero diventare una scala. Il motivo si centra
                    # dove sarebbe partito (salendo di un'ottava, partendo li' andrebbe troppo in alto)
                    root = harmony.chord_at(start).root_pc
                    steps_m = motif["steps"]
                    low_step = min(steps_m) - steps_m[0]
                    middle = (min(steps_m) + max(steps_m)) / 2 - steps_m[0]
                    roots = [i - low_step for i in range(len(scale_notes)) if scale_notes[i] % 12 == root
                             and i + max(steps_m) - min(steps_m) < len(scale_notes)]
                    if roots:
                        start_idx = min(roots, key=lambda i: abs(i + middle - start_idx))
                ops = _random_ops(bars, crng, letter == "B", bar_beats, syncopation, ch, last_phrase)
            items = _phrase_items(motif, bars, bar_beats, compound, start_idx, ops)
            rhythm = [(t, d) for t, d, _g in items]
            fixed: Dict[int, int] = {}
            moved = 0
            before = prev
            for i, (t, d, g) in enumerate(items[:-1]):
                want = scale_notes[max(0, min(len(scale_notes) - 1, g))]
                span = harmony.chord_at(start + t)
                pcs = self.ok_pcs_for(span, _strength(t, d, bar_beats, compound), start + t, d)
                if want % 12 not in pcs:
                    near = harmony.notes(pcs) or [want]
                    pick = min(near, key=lambda m: (abs(m - want), abs(m - before) if before is not None else 0))
                    moved += abs(pick - want)
                    want = pick
                if same_first and t < hold_until and round(t, 3) in dict(stored["notes"]):
                    want = dict(stored["notes"])[round(t, 3)]         # stessi accordi: il motivo e' esattamente quello
                fixed[i] = want
                before = want
            targets = [fixed.get(i, before) for i in range(len(items))]
            targets[-1] = (before + base + (0 if ending == "closed" else 2)) / 2     # la chiusa un po' piu' in basso, la domanda sospesa un po' sopra
            pitches = _realize(rhythm, start, harmony, bar_beats, compound, targets, ending, tonic, prev, prev2,
                               random.Random(0), 0.0, fixed=fixed, soft_tonic=not last_phrase,
                               tensions=bool(ch.get("tensions")))
            phrase_notes = [(start + t, d, m) for (t, d), m in zip(rhythm, pitches)]
            cost = -melody_score(phrase_notes, harmony.chords, role, bar_beats,
                                 previous=[(a, b, c) for a, b, c, _x in notes], lead=prev,
                                 low=harmony.low, high=harmony.high, want_peak=role == "chorus" and letter == "B",
                                 compound=compound, above=section_top if letter == "B" else None, character=ch,
                                 scale=harmony.scale_pcs)
            # la densita' ritmica dell'intensita' (note per battuta); i balli corrono a ottavi
            cost += 3.0 * abs(len(rhythm) / bars - ch.get("notes_per_bar", (2.5, 3.5, 5.0))[density])
            if stored:
                # la ripresa suona come la prima volta: ogni nota che cambia, a parita' di posto nella frase, costa
                old = [m for _t, m in stored["notes"]]
                new = pitches[:-1]
                # per gradi della scala (la ripresa un grado sopra e' la stessa); nel ritornello il motivo deve tornare
                od = [_scale_degree(m, harmony.scale_pcs) for m in old]
                nd = [_scale_degree(m, harmony.scale_pcs) for m in new]
                cost += (0.7 if role == "chorus" else 0.35) * sum((a2 - a1) != (b2 - b1) for a1, a2, b1, b2 in zip(od, od[1:], nd, nd[1:]))
                cost += 0.2 * sum(a != b for a, b in zip(old, new))
                if same_first:                     # stessi accordi: il motivo (la prima battuta, o tutta la frase) torna identico
                    held = {t: m for t, m in stored["notes"] if t < hold_until}
                    cost += 6.0 * sum(held.get(round(t, 3), m) != m for (t, _d), m in zip(rhythm, pitches) if t < hold_until)
            # niente salti di quinta e oltre; nel jazz la sesta si', come negli standard (niente salti di settima e oltre)
            cost += 1.5 * sum(abs(b - a) >= (10 if ch.get("tensions") else 7) for a, b in zip(pitches, pitches[1:]))
            cost += 0.12 * moved + 3.0 * sum(m > top_ok for m in pitches)
            # i balli arpeggiano: un'ottava in un tempo porta la frase lontano dal suo registro, che qui conta di piu'
            cost += (0.6 if ch.get("arpeggio") else 0.25) * abs(statistics_mean(pitches) - wanted_mean)
            cost += 1.0 * sum(m < base - 2 for m in pitches)          # la melodia non scende sotto il suo centro: li' sta l'accompagnamento
            if letter == "B" and any(m["motif"]["rhythm"] == motif["rhythm"] for (lt, _d, _b), m in new_motifs.items() if lt == "A"):
                cost += 4.0                                   # il contrasto ha un altro ritmo
            found.append((cost, k, rhythm, pitches, motif, start_idx, ops))
        found.sort(key=lambda f: (f[0], f[1]))
        near = [f for f in found[:3] if f[0] <= found[0][0] + 0.8] if not stored else found[:1]
        _c, _k, rhythm, pitches, motif, start_idx, ops = random.Random(f"{rseed}/{p}/pick").choice(near)
        if not stored:
            new_motifs[key] = {"motif": motif, "start_idx": start_idx, "ops": ops,
                               "start": start, "notes": [(round(t, 3), m) for (t, _d), m in zip(rhythm[:-1], pitches)]}
        return rhythm, pitches

    def fresh_phrase(self, p, letter, ending, density, start, phrase_bars_p, phrase_beats_p, base, height, ceiling, space_p, prev, prev2):
        """Una frase con il ritmo nuovo (il riff, il blues a botta e risposta); il ritmo si ricorda per le riprese."""
        amount, bar_beats, compound, harmony = self.amount, self.bar_beats, self.compound, self.harmony
        motifs, n_phrases, rng, syncopation, tonic = self.motifs, self.n_phrases, self.rng, self.syncopation, self.tonic
        rhythm = _phrase_rhythm(phrase_bars_p, bar_beats, compound, density, rng, amount.rhythm, syncopation, space_p)
        contour = rng.choices(("arch", "early", "late"), weights=(3, 2, 1) if letter == "A" else (2, 0, 1))[0]
        targets = _arch(rhythm, phrase_beats_p, base, height, ending, CONTOURS[contour])
        pitches = _realize(rhythm, start, harmony, bar_beats, compound, targets, ending, tonic,
                           prev, prev2, rng, amount.notes, ceiling=ceiling, soft_tonic=p < n_phrases - 1,
                           tensions=bool(self.ch.get("tensions")))
        motifs[(letter, density, phrase_bars_p)] = {"rhythm": rhythm, "pitches": pitches, "start": start}
        return rhythm, pitches

    def repeated_phrase(self, motif, p, ending, density, start, phrase_bars_p, base, ceiling, space_p, prev, prev2):
        """Una frase che riprende il ritmo di un motivo gia' usato, con le sue note spostate sul primo accordo."""
        amount, bar_beats, compound, harmony = self.amount, self.bar_beats, self.compound, self.harmony
        n_phrases, rng, syncopation, tonic = self.n_phrases, self.rng, self.syncopation, self.tonic
        rhythm = list(motif["rhythm"])
        # con la variabilita' del ritmo cambia figura una battuta, mai la prima (e' il motivo che si riconosce): la seconda
        # o una delle seguenti, anche quella di cadenza
        changed_bar = None
        sung = phrase_bars_p - space_p                   # le battute di risposta (il riff, il blues) non cambiano
        if amount.rhythm > 0 and sung > 1 and rng.random() < 0.5 * amount.rhythm:
            changed_bar = rng.randrange(1, sung)
            lo, hi = changed_bar * bar_beats, (changed_bar + 1) * bar_beats
            new_bar = [(lo + t, d) for t, d in
                       _bar_rhythm(bar_beats, compound, density, changed_bar == phrase_bars_p - 1, rng, amount.rhythm,
                                   syncopation, dotted=self.ch.get("dotted", True))]
            rhythm = [n for n in rhythm if not lo - 1e-6 <= n[0] < hi - 1e-6] + new_bar
            rhythm.sort()
        # stesso profilo del motivo, spostato sul primo accordo della frase
        old_rhythm, old_pitches = motif["rhythm"], motif["pitches"]
        first_chord = _chord_pcs(harmony.chord_at(start))
        anchor = min(harmony.notes(first_chord) or [old_pitches[0]], key=lambda c: abs(c - old_pitches[0]))
        shift = anchor - old_pitches[0]

        def old_pitch_at(onset):
            return min(zip(old_rhythm, old_pitches), key=lambda rp: abs(rp[0][0] - onset))[1]
        targets = [old_pitch_at(onset) + shift for onset, _d in rhythm]
        targets[-1] = base + (0 if ending == "closed" else 2)
        same_chords = all(_chord_pcs(harmony.chord_at(start + t)) == _chord_pcs(harmony.chord_at(motif["start"] + t))
                          for t, _d in rhythm)
        fixed = {}
        if same_chords and shift == 0:
            # stessi accordi: il motivo torna identico (tranne il finale e
            # le note che la variabilita' sceglie di cambiare)
            # (la prima battuta resta sempre quella del motivo)
            keep = {onset: pitch for (onset, _d), pitch in zip(old_rhythm, old_pitches)}
            for i, (onset, _d) in enumerate(rhythm[:-1] if space_p else rhythm[:-2]):   # il riff: cambia solo la nota d'arrivo
                first_bar = onset < bar_beats - 1e-6
                if onset in keep and (first_bar or not (amount.notes > 0 and rng.random() < 0.3 * amount.notes)):
                    fixed[i] = keep[onset]
        # ripreso su altri accordi: piu' vicino al profilo del motivo, meno liberta'
        pitches = _realize(rhythm, start, harmony, bar_beats, compound, targets, ending, tonic,
                           prev, prev2, rng, 0.5 * amount.notes, contour_weight=1.6, fixed=fixed, ceiling=ceiling,
                           soft_tonic=p < n_phrases - 1, tensions=bool(self.ch.get("tensions")))
        return rhythm, pitches


def _finish_phrase_melody(notes, harmony, bar_beats, compound, amount, appoggiatura, seed, free, phrase_beats, starts, scale,
                         range_low, range_high, figure, repeats, tonic, high, total, dyn_rng, anticipation: float = 0.0,
                         close_bar: bool = False, triplets: bool = False):
    """Dalle note delle frasi al testo: appoggiature, anacrusi, figure, ripetizioni delle sezioni, abbellimenti e dinamica."""
    notes = _add_appoggiature(notes, harmony, bar_beats, compound, appoggiatura, f"{seed if free else 0}", phrase_beats)
    if amount.rhythm > 0 and not compound:                   # prima delle ripetizioni: una sezione che torna copia anche le sue anacrusi interne
        notes = _add_pickups(notes, starts[1:], scale, 0.5 * amount.rhythm, random.Random(f"{seed}/pickup"), range_low, range_high)
    if anticipation > 0 and not compound:                   # anche le anticipazioni prima delle ripetizioni e delle figure
        notes = _add_anticipations(notes, harmony, bar_beats, anticipation, random.Random(f"{seed if free else 0}/anticipation"))
    figures = [f for f in (figure or "").split(",") if f]
    approach = next((f for f in figures if f in ("approach", "approach_below", "enclosure")), "")
    if approach and not compound:                            # anche questa prima delle ripetizioni: una sezione che torna copia le sue figure
        notes = _add_approaches(notes, approach, 0.3, random.Random(f"{seed if free else 0}/figure"), range_low, range_high,
                                scale, bar_beats)
    notes = _apply_repeats(notes, repeats)
    ornaments = _ornaments(notes, figures, scale, tonic, f"{seed if free else 0}", phrase_beats, range_low, high)
    return _write(notes, total, amount.dynamics, phrase_beats, dyn_rng, ornaments, close_bar, triplets)


# i caratteri che dal decimo tema usano le proporzioni antiche: il loro genere in core.antichi
_OLD_TUNES = {"balkan": "balcanico78", "minuet": "minuetto", "waltzer": "valzer", "polka": "polka", "marcia": "marcia", "country": "country",
              "ragtime": "ragtime", "klezmer": "klezmer", "gospel": "gospel"}
# ...e quelli che le usano sempre: ogni seme compone il suo tema
_COMPOSED = ("ragtime", "klezmer", "gospel")
# ...e chi compone ogni tema con le figure del suo stile: il numero del tema ne fa uno nuovo, non racconta in un altro modo quello di prima
_OWN_TUNES = {"tango": tango_notes, "napoletana": neapolitan_notes, "flamenco": falseta_notes, "rumba": rumba_notes, "salsa": salsa_notes, "delta": delta_notes}


def generate_phrase_melody(chords: List[ChordSpan], style: str, octave: int, range_low: int, range_high: int,
                           key: Optional[str] = None, min_total_beats: float = 0.0, variability=0.0,
                           seed: Optional[int] = None, bar_beats: float = 4.0, meter: Optional[str] = None,
                           intensity: str = "normal", repeats=(), scale_kind: str = "", figure: str = "",
                           syncopation: float = DEFAULT_SYNCOPATION, appoggiatura: float = DEFAULT_APPOGGIATURA,
                           bass_notes=(), comfort_high: Optional[int] = None, lift: int = 0, role: str = "", character="",
                           lift_degrees: int = 0, reprise: int = 0, theme: str = "") -> str:
    """Melodia a frasi (vedi il commento del modulo) sugli accordi 'chords',
    nella tonalita' 'key' (formato di Project.key; None = ricavata dagli
    accordi, vedi estimate_key), all'ottava 'octave' e dentro l'estensione
    [range_low, range_high]. 'style' e' uno di MELODY_STYLES. 'repeats'
    (vedi section_repeats): le sezioni che tornano, dove la melodia torna
    uguale a quella della prima volta (un ritornello riconoscibile).
    'syncopation' (0-1): quanto spesso entrano le figure sincopate;
    'appoggiatura' (0-1): quanto spesso il secondo tempo forte e'
    un'appoggiatura (vedi _add_appoggiature). 'bass_notes': le note del
    basso gia' scritto, [(inizio, fine, nota MIDI)] in beat: dove la nota
    pesa la melodia non fa il tritono con quella che il basso suona;
    'comfort_high': la nota piu' alta dove lo strumento suona pieno;
    'lift': di quanti semitoni si sposta il centro delle frasi, dentro lo stesso
    registro (la strofa piu' bassa: il ritornello sale); 'lift_degrees': la melodia intera trasposta di tanti gradi
    della scala, con le note forti riportate sull'accordo (vedi _transpose_degrees: il ritornello piu' alto della strofa). 'role'
    ("chorus", "verse" o ""): il ritornello ha un gancio (un motivo proprio, semplice e ripetuto) e il culmine
    del brano; la strofa piu' bassa e con piu' note ribattute. 'reprise': quante volte la sezione e' gia' passata (il tema torna
    variato, vedi core.riprese). 'theme': il tema raccontato in un altro modo (vedi core.temi). 'character': il carattere del genere (vedi MELODY_CHARACTERS:
    forma, ritmo, intervalli, respiro e cadenza). Solleva
    ValueError se lo stile non esiste, gli accordi mancano o l'intensita'
    non e' valida."""
    spec = MELODY_STYLES.get(style)
    if spec is None:
        raise ValueError(tr("Stile di melodia sconosciuto: '{style}'", style=style))
    if not chords:
        raise ValueError(tr("Nessun accordo da seguire: la traccia sorgente non ne contiene."))
    if intensity not in INTENSITIES:
        raise ValueError(tr("Intensita' sconosciuta: '{intensity}' (valide: {0})", ', '.join(INTENSITIES), intensity=intensity))
    amount: Variability = _variability(variability)
    ch = melody_character(character or spec.get("character", ""), role)
    chords = _expand_chords_to_cover(chords, min_total_beats)
    total = max(min_total_beats, chords[-1].start_beat + chords[-1].duration_beats)
    if key and key.strip():
        tonic, mode, _flats = parse_key(key)
    else:
        tonic, mode = estimate_key(chords)
    scale = [(tonic + s) % 12 for s in (MAJOR_SCALE if mode == "major" else MINOR_SCALE)]
    kind = SCALE_KINDS.get(scale_kind or "")
    if kind and kind[0 if mode == "major" else 1]:
        scale = [(tonic + s) % 12 for s in kind[0 if mode == "major" else 1]]

    # A variabilita' 0 il motivo non dipende dal seme.
    free = amount.rhythm > 0 or amount.notes > 0
    dance = role.partition("/")[2] if ch.get("danza") else next((g for f, g in _OLD_TUNES.items() if ch.get(f)), "")
    old = None
    own = next((f for g, f in _OWN_TUNES.items() if ch.get(g)), None)
    if own:
        own, theme = partial(own, theme or f"{int(seed or 0) // 8}"), ""
    if dance in COUNTS and theme and int(theme.rsplit("/", 1)[1]) > THEMES:      # i temi composti sulle proporzioni antiche (core.antichi)
        old = partial(old_notes, dance, theme)
    if ch.get("balkan") and abs(bar_beats - 3.5) < 1e-6 and role:
        # il 7/8 della banda balcanica: le cellule sono gia' divise 3+2+2 (core.balcanico)
        theme = "" if old else theme
        notes, harmony, starts, phrase_beats = (old or balkan_notes)(_Harmony, chords, scale, tonic, total, bar_beats, range_low, range_high,
                                                            comfort_high, role, seed if free else 0, lift)
        notes = varied(retold(notes, harmony, scale, theme, 2 * bar_beats), harmony, scale, reprise, total, 2 * bar_beats, harmony.low, harmony.high)
        harmony.bass = sorted(bass_notes or ())
        return _finish_phrase_melody(notes, harmony, bar_beats, False, amount, 0.0, seed, free, phrase_beats, starts, scale, range_low, range_high,
                                     "", repeats, tonic, harmony.high, total, random.Random(seed), close_bar=True)
    if (ch.get("danza") or ch.get("etnico") or ch.get("cradle") or ch.get("minuet") or ch.get("waltzer")) and abs(bar_beats - 3.0) < 1e-6 and role:
        # i balli in tre e l'etnico 6/8: le cellule di due battute sono gia' scritte (core.danze, core.afro)
        write = dance_notes if ch.get("danza") else call_notes if ch.get("etnico") else minuet_notes if ch.get("minuet") else waltz_notes if ch.get("waltzer") else ballad_notes
        if old:
            write, theme = old, ""
        notes, harmony, starts, phrase_beats = write(_Harmony, chords, scale, tonic, total, bar_beats, range_low, range_high,
                                                     comfort_high, role, seed if free else 0, lift)
        notes = varied(retold(notes, harmony, scale, theme, 2 * bar_beats), harmony, scale, reprise, total, 2 * bar_beats, harmony.low, harmony.high)
        harmony.bass = sorted(bass_notes or ())
        return _finish_phrase_melody(notes, harmony, bar_beats, False, amount, 0.0, seed, free, phrase_beats, starts, scale, range_low, range_high,
                                     ",".join(f for f in (figure or "").split(",") if f.startswith("grace")) if ch.get("waltzer") or ch.get("minuet") else "", repeats, tonic, harmony.high, total, random.Random(seed), close_bar=True)
    compound_meter = _phrase_plan(spec, total, bar_beats, meter)[0]
    if ch.get("polka") and not compound_meter and abs(bar_beats - 4.0) < 1e-6 or ch.get("polka") and abs(bar_beats - 2.0) < 1e-6:
        theme = "" if old else theme
        notes, harmony, starts, phrase_beats = (old or polka_notes)(_Harmony, chords, scale, tonic, total, bar_beats, range_low, range_high,
                                                           comfort_high, role, seed if free else 0, lift)
        notes = varied(retold(notes, harmony, scale, theme, 2 * bar_beats), harmony, scale, reprise, total, 2 * bar_beats, harmony.low, harmony.high)
        harmony.bass = sorted(bass_notes or ())
        return _finish_phrase_melody(notes, harmony, bar_beats, False, amount, 0.0, seed, free, phrase_beats, starts, scale,
                                     range_low, range_high, figure, repeats, tonic, harmony.high, total, random.Random(seed), close_bar=bool(old))
    if ch.get("chart") and role in ("theme", "bridge", "end") and not compound_meter and abs(bar_beats - 4.0) < 1e-6:
        # il tema della big band: il riff nelle A, la linea delle note guida nel ponte (core.melody_bigband); senza figure ne'
        # anacrusi aggiunte, che cambierebbero il riff da una ripetizione all'altra
        notes, harmony, starts, phrase_beats = chart_notes(_Harmony, chords, scale, tonic, total, bar_beats, range_low, range_high,
                                                           comfort_high, role, seed if free else 0, lift)
        notes = varied(retold(notes, harmony, scale, theme, 2 * bar_beats), harmony, scale, reprise, total, 2 * bar_beats, harmony.low, harmony.high)
        harmony.bass = sorted(bass_notes or ())
        return _finish_phrase_melody(notes, harmony, bar_beats, False, amount, 0.0, seed, free, phrase_beats, starts, scale,
                                     range_low, range_high, "", repeats, tonic, harmony.high, total, random.Random(seed))
    if (ch.get("hymn") or ch.get("delta") or ch.get("bossa") or ch.get("standard") or ch.get("rocknroll") or ch.get("punk") or ch.get("metal") or ch.get("ska") or ch.get("blues") or ch.get("chacha") or ch.get("psychedelic") or ch.get("newwave") or ch.get("grunge") or ch.get("rock") or ch.get("soul") or ch.get("fusion") or ch.get("guitar") or ch.get("reggae") or ch.get("hiphop") or ch.get("marcia") or ch.get("orchestrale") or ch.get("elettronica") or ch.get("lofi") or ch.get("disco") or ch.get("funk") or ch.get("samba") or ch.get("country") or ch.get("pop") or ch.get("evening") or ch.get("recital") or ch.get("modale") or ch.get("rustico") or ch.get("folk") or ch.get("sinfonica") or ch.get("quartetto") or ch.get("concerto") or ch.get("notturno") or ch.get("reel") or own or dance in _COMPOSED) and not compound_meter and abs(bar_beats - (3.0 if ch.get("flamenco") else 4.0)) < 1e-6:
        # le anticipazioni e gli approcci sono gia' nelle cellule: niente figure aggiunte, la sequenza resta riconoscibile
        write = (bossa_notes if ch.get("bossa") else jazz_notes if ch.get("standard") else rocknroll_notes if ch.get("rocknroll")
                 else metal_notes if ch.get("metal") else ska_notes if ch.get("ska") else blues_notes if ch.get("blues")
                 else chacha_notes if ch.get("chacha") else psychedelic_notes if ch.get("psychedelic") else newwave_notes if ch.get("newwave") else grunge_notes if ch.get("grunge") else rock_notes if ch.get("rock") else soul_notes if ch.get("soul") else fusion_notes if ch.get("fusion") else guitar_notes if ch.get("guitar")
                 else reggae_notes if ch.get("reggae") else hook_notes if ch.get("hiphop")
                 else march_notes if ch.get("marcia") else concert_notes if ch.get("orchestrale") else club_notes if ch.get("elettronica") else lazy_notes if ch.get("lofi")
                 else disco_notes if ch.get("disco") else funk_notes if ch.get("funk") else samba_notes if ch.get("samba")
                 else country_notes if ch.get("country") else pop_notes if ch.get("pop") else slow_notes if ch.get("evening") else solo_notes if ch.get("recital") else chorale_notes if ch.get("hymn")
                 else modal_notes if ch.get("modale") else rustic_notes if ch.get("rustico") else ballad_song if ch.get("folk") else symphony_notes if ch.get("sinfonica")
                 else quartet_notes if ch.get("quartetto") else concerto_notes if ch.get("concerto") else nocturne_notes if ch.get("notturno")
                 else reel_notes if ch.get("reel") else own if own else partial(old_notes, dance, f"{int(seed) // 8}") if dance in _COMPOSED
                 else punk_notes)
        if (ch.get("bossa") or ch.get("samba")) and theme and int(theme.rsplit("/", 1)[1]) > THEMES:      # i temi composti sulle proporzioni vere (core.brasile)
            write, theme = partial(brazilian_notes, "bossa" if ch.get("bossa") else "samba", theme), ""
        if old:
            write, theme = old, ""
        notes, harmony, starts, phrase_beats = write(_Harmony, chords, scale, tonic, total, bar_beats, range_low, range_high,
                                                     comfort_high, role, seed if free else 0, lift)
        notes = varied(retold(notes, harmony, scale, theme, 2 * bar_beats), harmony, scale, reprise, total, 2 * bar_beats, harmony.low, harmony.high)
        harmony.bass = sorted(bass_notes or ())
        return _finish_phrase_melody(notes, harmony, bar_beats, False, amount, 0.0, seed, free, phrase_beats, [0.0], scale,
                                     range_low, range_high, "blue_slide" if ch.get("delta") and "blue_slide" in (figure or "") else "blue_bend" if (ch.get("rocknroll") or ch.get("metal") or ch.get("blues") or ch.get("psychedelic") or ch.get("grunge") or ch.get("rock") or ch.get("soul")) and "blue_bend" in (figure or "") else
                                     ",".join(f for f in (figure or "").split(",") if f.startswith("grace")) if (ch.get("country") or ch.get("samba") or ch.get("recital")) else "",
                                     repeats, tonic, harmony.high, total, random.Random(seed),
                                     close_bar=True, triplets=bool(ch.get("flamenco")))
    rng = random.Random(seed if free else 0)
    dyn_rng = random.Random(seed)

    compound, phrase_beats, starts, lengths, phrase_form = _phrase_plan(spec, total, bar_beats, meter)
    n_phrases = len(starts)
    has_b = any(label[0] == "B" for label, _e in phrase_form)

    center, low, high = _phrase_register(tonic, octave, range_low, range_high, comfort_high)
    harmony = _Harmony(chords, scale, low, high)
    harmony.bass = sorted(bass_notes or ())

    # il culmine del brano: nelle forme con la B, le frasi A non arrivano dove arriva la B
    a_ceiling = center + lift + spec["height"] + (0 if role == "chorus" else 2) if has_b else None
    space = int(spec.get("space", 0))       # il riff e il blues a botta e risposta: le ultime battute di ogni frase sono della band

    rseed = seed if free else 0
    scale_notes = harmony.notes(scale)

    builder = _PhraseBuilder(harmony, scale_notes, tonic, bar_beats, compound, amount, free, rng, intensity, role, syncopation, ch,
                            rseed, n_phrases)


    motifs = builder.motifs
    notes: List[Tuple[float, float, int, bool]] = []   # (inizio, durata, nota, frase-B?)
    prev = prev2 = None
    for p in range(n_phrases):
        label, ending = phrase_form[p]
        if p == n_phrases - 1:
            ending = "closed"
        letter = label[0]
        start = starts[p]
        phrase_bars_p = lengths[p]
        phrase_beats_p = phrase_bars_p * bar_beats
        level = _intensity_at(intensity, p, n_phrases)
        density = spec["density"] if letter == "A" else spec["b_density"]
        density = max(0, min(2, density + {"light": -1, "normal": 0, "full": 1}[level] + ch.get("density", 0)))
        if ch.get("rhythm") == "slow":
            density = 0                                       # un corale: note lunghe
        base = center + lift + (spec["b_lift"] if letter == "B" else 0)
        height = spec["height"] + (2 if letter == "B" else 0)
        ceiling = a_ceiling if letter == "A" else None
        space_p = min(space, phrase_bars_p - 1)      # una frase accorciata (l'ultima) tiene almeno una battuta cantata
        # il motivo: per lettera e densita'; se la densita' cambia (l'intensita' "crescendo") si riprende il ritmo che c'e'
        motif = motifs.get((letter, density, phrase_bars_p))
        if motif is None and intensity == "build":
            motif = next((m for (lt, _dn, bars), m in motifs.items() if lt == letter and bars == phrase_bars_p), None)

        if not space_p:
            rhythm, pitches = builder.new_phrase(p, letter, ending, density, start, phrase_bars_p, base, height, ceiling,
                                                 p == n_phrases - 1, notes, prev, prev2)
        elif motif is None:
            rhythm, pitches = builder.fresh_phrase(p, letter, ending, density, start, phrase_bars_p, phrase_beats_p, base, height,
                                                   ceiling, space_p, prev, prev2)
        else:
            rhythm, pitches = builder.repeated_phrase(motif, p, ending, density, start, phrase_bars_p, base, ceiling, space_p,
                                                      prev, prev2)
        last = len(rhythm) - 1
        if space_p and p == n_phrases - 1 and rhythm:
            # l'ultima frase del brano non lascia il silenzio: la nota d'arrivo tiene fino alla fine
            rhythm = rhythm[:-1] + [(rhythm[-1][0], phrase_beats_p - rhythm[-1][0])]
        for i, ((onset, duration), pitch) in enumerate(zip(rhythm, pitches)):
            if i == last and p < n_phrases - 1 and duration >= 1.0 + BREATH - 1e-6:
                # il respiro prima della frase dopo; la strofa lascia piu' spazio del ritornello (un tempo, sulle note lunghe)
                duration -= (ch.get("breath", VERSE_BREATH if role == "verse" else BREATH) if duration >= 2.0 - 1e-6 else BREATH)
            notes.append((start + onset, duration, pitch, letter == "B"))
        if pitches:
            prev2, prev = (pitches[-2] if len(pitches) > 1 else prev), pitches[-1]

    if lift_degrees:
        notes = _transpose_degrees(notes, builder, scale_notes, lift_degrees)
    notes = retold(notes, harmony, scale, theme, 2 * bar_beats)
    return _finish_phrase_melody(notes, harmony, bar_beats, compound, amount, appoggiatura, seed, free, phrase_beats, starts, scale,
                                 range_low, range_high, figure, repeats, tonic, high, total, dyn_rng,
                                 anticipation=float(ch.get("anticipation", 0.0)))


def _transpose_degrees(notes, builder, scale_notes: List[int], degrees: int):
    """Le note delle frasi trasposte di 'degrees' gradi della scala (una terza = 2): il motivo resta lo stesso, piu' in alto. Le
    note che pesano (sul tempo forte o lunghe) e che sull'accordo non vanno piu' bene si spostano sulla nota ammessa piu' vicina
    (le regole di _realize, vedi ok_pcs_for). Uno spostamento in semitoni deformava il motivo: le note forti si riagganciavano
    ad accordi diversi e la frase si allargava a salti (il ritornello del country, seme 2: 23 % di salti contro 6 %). Se la
    trasposizione esce dall'estensione le note restano quelle di prima."""
    harmony = builder.harmony
    out = []
    for start, duration, pitch, is_b in notes:
        below = max((i for i, m in enumerate(scale_notes) if m <= pitch), default=None)
        if below is None or below + degrees >= len(scale_notes):
            return notes
        new = scale_notes[below + degrees] + (pitch - scale_notes[below])      # una nota fuori scala resta fuori scala
        strength = _strength(start % builder.bar_beats, duration, builder.bar_beats, builder.compound)
        if strength != "weak" or duration >= 1.0 - 1e-6:
            pcs = builder.ok_pcs_for(harmony.chord_at(start), strength, start, duration)
            if new % 12 not in pcs:
                near = harmony.notes(pcs)
                if near:
                    new = min(near, key=lambda m: (abs(m - new), m))     # a pari distanza sotto: non raddoppia il culmine
        if not harmony.low <= new <= harmony.high:
            return notes
        out.append((start, duration, new, is_b))
    return out


def _add_pickups(notes, phrase_starts, scale, probability: float, rng: random.Random, range_low: int, range_high: int):
    """Anacrusi (8.4): una frase puo' partire un ottavo prima della battuta, con una nota di avvicinamento (un grado sotto la
    prima nota, della scala) presa dalla fine della nota lunga che chiude la frase prima. Solo dove quella nota dura almeno un
    tempo: una frase che finisce su note brevi non ha posto per l'attacco."""
    notes = sorted(notes)
    for start in phrase_starts:
        if rng.random() >= probability:
            continue
        # la nota che chiude la frase prima: finisce sull'attacco, o mezzo tempo prima (il respiro, vedi BREATH); col respiro
        # l'anacrusi le toglie un altro ottavo, perche' la pausa resti prima dell'attacco
        previous = next((i for i, n in enumerate(notes) if abs(n[0] + n[1] - start) < 1e-6 and n[1] >= 1.0 - 1e-6), None)
        if previous is None:
            previous = next((i for i, n in enumerate(notes)
                             if abs(n[0] + n[1] + BREATH - start) < 1e-6 and n[1] >= 1.0 - 1e-6), None)
        first = next((n for n in notes if abs(n[0] - start) < 1e-6), None)
        if previous is None or first is None:
            continue
        t, d, p, b = notes[previous]
        # un grado sotto la prima nota (o sopra, se sotto non c'e' posto): sempre nella scala e dentro l'estensione
        approach = next((first[2] + step for step in (-2, -1, 2, 1)
                         if (first[2] + step) % 12 in scale and range_low <= first[2] + step <= range_high), None)
        if approach is None:
            continue
        notes[previous] = (t, d - 0.5, p, b)
        notes.append((start - 0.5, 0.5, approach, first[3]))
    return sorted(notes)


FIGURES = ("approach", "approach_below", "enclosure", "grace_above", "grace_below", "blue_bend", "blue_slide")
ORNAMENT_PROBABILITY = {"grace_above": 0.15, "grace_below": 0.15, "blue_bend": 0.3, "blue_slide": 1.0}
# blue_slide, il blues acustico: {semitoni sopra la tonica: (quante volte su uno, da quanti semitoni sotto)}
BLUE_SLIDES = {4: (0.95, 1), 7: (0.5, 1), 10: (0.45, 2), 3: (0.35, 1), 0: (0.25, 2), 5: (0.35, 2)}
BEND_MIN_BEATS = 1.5          # il bend solo sulle note lunghe: poche, e che si sentono


def _ornaments(notes, figures, scale, tonic: int, seed: str, phrase_beats: float, range_low: int, range_high: int) -> dict:
    """Abbellimenti e bend (terza revisione, 2a e 2b): {inizio della nota: ("grace", nota) o ("bend", nota di partenza)}.
    Solo sulle note lunghe (almeno un tempo) sul tempo. Si scelgono dopo le ripetizioni con un caso che dipende dalla nota e
    dal suo posto nella frase: una sezione che torna ha gli stessi abbellimenti.
    - grace_above: acciaccatura un grado sopra, nella scala; grace_below: un semitono sotto;
    - blue_bend: la terza maggiore presa dalla terza minore, o la quinta dalla quinta diminuita (parte un semitono sotto e sale)."""
    out = {}
    wanted = [f for f in figures if f in ORNAMENT_PROBABILITY]
    if not wanted:
        return out
    for start, duration, pitch, _b in notes:
        if duration < 1.0 - 1e-6 or abs(start - round(start)) > 1e-6 and "blue_slide" not in wanted:
            continue
        for kind in wanted:
            if kind == "blue_bend" and duration < BEND_MIN_BEATS - 1e-6:
                continue
            rng = random.Random(f"{seed}/{kind}/{pitch}/{round((start % phrase_beats) * 2)}")
            if rng.random() >= ORNAMENT_PROBABILITY[kind]:
                continue
            if kind == "blue_slide":
                often, below = BLUE_SLIDES.get((pitch - tonic) % 12, (0, 0))
                if rng.random() < often and pitch - below >= range_low:
                    out[start] = ("bend", pitch - below)
                break
            if kind == "blue_bend":
                if (pitch - tonic) % 12 not in (4, 7) or pitch - 1 < range_low:
                    continue
                out[start] = ("bend", pitch - 1)
            elif kind == "grace_below":
                if pitch - 1 >= range_low:
                    out[start] = ("grace", pitch - 1)
            else:
                above = next((pitch + k for k in (1, 2) if (pitch + k) % 12 in scale), None)
                if above is not None and above <= range_high:
                    out[start] = ("grace", above)
            break
    return out


def _bar_shapes(notes, bar_beats: float, scale_pcs) -> Dict[int, tuple]:
    """La forma di ogni battuta: ritmo e intervalli in gradi della scala dalla prima nota. Due battute con la stessa forma sono lo
    stesso motivo, anche in sequenza: le figure aggiunte dopo le frasi (anticipazioni, note di avvicinamento) le trattano allo
    stesso modo, cosi' il motivo che torna resta riconoscibile."""
    bars: Dict[int, list] = {}
    for start, duration, pitch, *_rest in sorted(notes):
        bars.setdefault(int(start // bar_beats + 1e-6), []).append((start, duration, pitch))
    out = {}
    for k, inside in bars.items():
        first = _scale_degree(inside[0][2], scale_pcs) if scale_pcs else inside[0][2]
        out[k] = tuple((round(s - k * bar_beats, 3), round(d, 3),
                        round((_scale_degree(p, scale_pcs) if scale_pcs else p) - first, 1)) for s, d, p in inside)
    return out


def _add_approaches(notes, figure: str, probability: float, rng: random.Random, range_low: int, range_high: int, scale=(),
                    bar_beats: float = 4.0):
    """Note di avvicinamento cromatiche (8.9): davanti a una nota sul tempo, l'ultimo ottavo della nota lunga che la precede diventa
    la nota un semitono sotto (figure="approach_below": il passaggio del blues) o, a caso, sotto o sopra ("approach": il jazz).
    Solo dove la nota prima dura almeno un tempo e non e' gia' quella: cade sul levare, fuori dai tempi forti.
    "enclosure" (il jazz): come "approach", ma dove la nota prima dura almeno un tempo e mezzo, una volta su due
    l'accerchiamento: gli ultimi due ottavi diventano la nota della scala sopra l'arrivo e il semitono sotto.
    Le scelte (se, sotto o sopra, accerchiamento) valgono per la forma delle battute (_bar_shapes): il motivo che torna riceve
    la stessa figura (prima, scelte a caso posto per posto, toglievano un quinto delle battute uguali per gradi del ritornello)."""
    if figure not in FIGURES:
        return notes
    notes = sorted(notes)
    shapes = _bar_shapes(notes, bar_beats, scale)
    decided: dict = {}
    for target in [n for n in notes if abs(n[0] - round(n[0])) < 1e-6]:
        previous = next((i for i, n in enumerate(notes) if abs(n[0] + n[1] - target[0]) < 1e-6 and n[1] >= 1.0 - 1e-6), None)
        if previous is None:
            continue
        t, d, p, b = notes[previous]
        bar = int(target[0] // bar_beats + 1e-6)
        key = (shapes.get(int(t // bar_beats + 1e-6)), round(target[0] - bar * bar_beats, 3), shapes.get(bar))
        if key not in decided:
            decided[key] = (rng.random() < probability, rng.random() < 0.5, rng.choice((-1, 1)))
        use, enclose, direction = decided[key]
        if not use:
            continue
        if figure == "enclosure" and d >= 1.5 - 1e-6 and enclose:
            above = next((target[2] + s for s in (1, 2) if (target[2] + s) % 12 in scale), target[2] + 2)
            below = target[2] - 1
            if above != p and range_low <= below and above <= range_high:
                notes[previous] = (t, d - 1.0, p, b)
                notes.append((target[0] - 1.0, 0.5, above, target[3]))
                notes.append((target[0] - 0.5, 0.5, below, target[3]))
                continue
        step = -1 if figure == "approach_below" else direction
        approach = target[2] + step
        if approach == p or not range_low <= approach <= range_high:
            continue
        notes[previous] = (t, d - 0.5, p, b)
        notes.append((target[0] - 0.5, 0.5, approach, target[3]))
    return sorted(notes)


def _add_anticipations(notes, harmony, bar_beats: float, probability: float, rng: random.Random):
    """Le note anticipate (pop, rock, soul, funk, country, latino, jazz): la nota sul primo tempo di una battuta dove cambia
    l'accordo entra un ottavo prima, legata oltre la stanghetta, presa dalla fine della nota lunga (almeno un tempo) che la precede
    o dalla pausa (almeno un ottavo) prima.
    Solo se e' una nota del nuovo accordo e, nell'ottavo in cui suona ancora l'accordo vecchio, non fa la seconda minore con le
    sue note ne' il tritono col suo basso. 'probability': la quota dei passaggi di battuta che anticipano; la scelta vale per la
    forma delle due battute (_bar_shapes): il motivo che torna, anche in sequenza, anticipa negli stessi punti (scelte posto
    per posto toglievano un sesto delle battute uguali per gradi del ritornello). Con lo swing l'anticipo cade sull'ultimo
    ottavo terzinato."""
    if probability <= 0:
        return notes
    notes = sorted(notes)
    shapes = _bar_shapes(notes, bar_beats, harmony.scale_pcs)
    decided: dict = {}
    for i in range(1, len(notes)):
        start, duration, pitch, is_b = notes[i]
        if start < bar_beats - 1e-6 or abs((start / bar_beats) - round(start / bar_beats)) > 1e-6:
            continue
        t, d, p, b = notes[i - 1]
        gap = start - (t + d)                                # dopo una pausa di almeno un ottavo la nota entra nella pausa
        if not (gap >= 0.5 - 1e-6 or (abs(gap) < 1e-6 and d >= 1.0 - 1e-6)):
            continue
        old, new = harmony.chord_at(start - 0.5), harmony.chord_at(start)
        if set(_chord_pcs(old)) == set(_chord_pcs(new)) or pitch % 12 not in _chord_pcs(new):
            continue
        old_bass = old.bass_pc if old.bass_pc is not None else old.root_pc
        if any((pitch - pc) % 12 in (1, 11) for pc in _chord_pcs(old)) or (pitch - old_bass) % 12 == 6:
            continue
        bar = int(round(start / bar_beats))
        key = (shapes.get(bar - 1), shapes.get(bar))
        if key not in decided:
            decided[key] = rng.random() < probability
        if not decided[key]:
            continue
        if gap < 0.5 - 1e-6:
            notes[i - 1] = (t, d - 0.5, p, b)
        notes[i] = (start - 0.5, duration + 0.5, pitch, is_b)
    return sorted(notes)


def _apply_repeats(notes, repeats):
    """Le note delle sezioni che tornano rimpiazzate da quelle della prima
    volta: [(inizio, fine, inizio della sezione da ripetere)] in beat."""
    for start, end, source in sorted(repeats):
        length = end - start
        if length <= 0 or source >= start:
            continue
        copied = [(t - source + start, min(d, end - (t - source + start)), p, b)
                  for t, d, p, b in notes if source - 1e-6 <= t < source + length - 1e-6]
        kept = [n for n in notes if not start - 1e-6 <= n[0] < end - 1e-6]
        # la nota prima della sezione non deve suonarci sopra
        kept = [(t, min(d, start - t) if t < start < t + d else d, p, b) for t, d, p, b in kept]
        notes = sorted(kept + copied)
    return notes


def section_repeats(project, track, part_start: float = 0.0) -> List[Tuple[float, float, float]]:
    """Le sezioni della traccia (i suoi box nella Struttura brano) che
    ripetono una sezione precedente: stesso nome (senza numeri o "copia")
    o stesso contenuto. [(inizio, fine, inizio della prima volta)] in beat
    contati da part_start (dove comincia la parte generata)."""
    import re
    from .arrangement import clip_duration_beats
    if track is None or track.is_audio or not track.clips:
        return []

    def name_key(name):
        name = re.sub(r"\s*\((?:copia|\d+)\)\s*$", "", name.strip().lower())
        return re.sub(r"\s*\d+$", "", name)

    seen_names: Dict[str, float] = {}
    seen_texts: Dict[str, float] = {}
    out = []
    for clip in sorted(track.clips, key=lambda c: c.start_beat):
        length = clip_duration_beats(clip.text, project.patterns, track.instrument.default_octave,
                                     start_beat=clip.start_beat, meter=project.meter())
        key, text = name_key(clip.name), " ".join(clip.text.split())
        first = seen_names.get(key) if key else None
        if first is None:
            first = seen_texts.get(text)
        if first is not None and length > 0:
            out.append((clip.start_beat - part_start, clip.start_beat + length - part_start, first - part_start))
        else:
            if key:
                seen_names.setdefault(key, clip.start_beat)
            seen_texts.setdefault(text, clip.start_beat)
    return [r for r in out if r[2] >= 0]


def _write(notes, total: float, dynamics: float, phrase_beats: float, rng: random.Random, ornaments=None,
           close_bar: bool = False, triplets: bool = False) -> str:
    """Token '8:' della melodia, tagliata a 'total' beat; con la dinamica,
    velocity che seguono l'arco della frase e accentano i tempi forti.
    'ornaments' (vedi _ornaments): l'acciaccatura (d*5'g) subito prima della nota, o il bend scritto come slide (d#*4>3e*4).
    'close_bar': il respiro dopo l'ultima nota si scrive come pausa, fino a 'total'."""
    ornaments = ornaments or {}
    # la griglia: a ottavi; a sedicesimi se la melodia ha le semicrome (le volate della polka)
    unit = 0.25 if any(abs(x * 2 - round(x * 2)) > 1e-6 for n in notes for x in n[:2]) else 0.5
    if triplets and any(abs(x * 4 - round(x * 4)) > 1e-6 for n in notes for x in n[:2]):
        unit = 1 / 12                                        # le terzine legate della chitarra flamenca
    tokens = [f"{round(4 / unit)}:"]
    t = 0.0
    current = None
    for start, duration, pitch, _is_b in notes:
        if start >= total - 1e-6:
            break
        duration = min(duration, total - start)
        if start > t + 1e-6:
            rest = round((start - t) / unit)
            tokens.append(f"{rest}r" if rest > 1 else "r")
        if dynamics > 0:
            x = (start % phrase_beats) / phrase_beats
            accent = 6 if abs(start - round(start)) < 1e-6 else -4
            velocity = max(1, min(127, 84 + round(dynamics * (12 * math.sin(math.pi * x) + accent
                                                              + rng.randint(-5, 5)))))
            if velocity != current:
                tokens.append(f"{velocity}@")
                current = velocity
        mult = max(1, round(duration / unit))
        ornament = ornaments.get(start)
        note = _note_token(pitch % 12, pitch // 12 - 1)
        if ornament and ornament[0] == "grace":
            tokens.append(_note_token(ornament[1] % 12, ornament[1] // 12 - 1) + "'g")
        if ornament and ornament[0] == "bend" and mult >= 2:
            tokens.append(_note_token(ornament[1] % 12, ornament[1] // 12 - 1) + f">{mult - 1}" + note)
        else:
            tokens.append((f"{mult}" if mult > 1 else "") + note)
        t = start + mult * unit
    if close_bar and total > t + 1e-6:
        rest = round((total - t) / unit)
        tokens.append(f"{rest}r" if rest > 1 else "r")
    return " ".join(tokens)


# ---------------------------------------------------------------------------
# Melodia nei silenzi della voce
# ---------------------------------------------------------------------------

VOICE_MIN_SILENCE = 0.5      # secondi: una pausa piu' corta della voce non lascia spazio


def voice_regions(project, track) -> List[Tuple[float, float]]:
    """Dove la traccia audio suona (canta), [(beat d'inizio, beat di fine)]
    del brano: lo stesso rilevamento di "Rimuovi i silenzi" (core.audio_silence),
    con pause di almeno VOICE_MIN_SILENCE."""
    from .audio_silence import clip_levels_db, sound_regions
    from .audio_track_notation import audible_clips
    from .tempo_map import beat_at_elapsed_seconds, build_tempo_beat_map, seconds_for_beats
    tempo_map = build_tempo_beat_map(project)
    out = []
    for clip in audible_clips(track):
        levels, total = clip_levels_db(clip)
        start_s = seconds_for_beats(tempo_map, clip.start_beat)
        for a, b in sound_regions(levels, total, min_silence=VOICE_MIN_SILENCE, pre_roll=0.0):
            out.append((beat_at_elapsed_seconds(tempo_map, 0.0, start_s + a),
                        beat_at_elapsed_seconds(tempo_map, 0.0, start_s + b)))
    return sorted(out)


def _grid_unit(text: str) -> Optional[float]:
    import re
    m = re.match(r"\s*(\d+)(T?):", text)
    if not m:
        return None
    unit = 4.0 / int(m.group(1))
    return unit * 2.0 / 3.0 if m.group(2) else unit


def rest_where(text: str, regions, patterns=None, min_overlap: float = 0.25) -> str:
    """Il testo generato con una pausa al posto di ogni nota (o accordo)
    che cade per almeno 'min_overlap' della sua durata dentro 'regions'
    (beat, vedi voice_regions): la melodia suona nei silenzi della voce.
    Se il testo non ha una griglia sola, lo lascia com'e'."""
    import re
    from .notation import parse_track_text
    words = text.split()
    # le opzioni prima della griglia (swing16=54, shift=...) restano davanti: la griglia e' la prima parola "N:" o "NT:"
    grid_at = next((i for i, w in enumerate(words) if re.fullmatch(r"\d+T?:", w)), None)
    if grid_at is None or not regions or any("=" not in w for w in words[:grid_at]):
        return text
    unit = _grid_unit(words[grid_at])
    if unit is None:
        return text
    tokens = words[:grid_at + 1]
    velocity = None
    for ev in parse_track_text(text, patterns or {}):
        mult = ev.duration / unit
        if abs(mult - round(mult)) > 1e-6 or round(mult) < 1:
            return text
        mult = int(round(mult))
        prefix = f"{mult}" if mult > 1 else ""
        body = None
        if ev.kind in ("note", "block"):
            overlap = sum(max(0.0, min(b, ev.start + ev.duration) - max(a, ev.start)) for a, b in regions)
            if overlap < min_overlap * ev.duration:
                if ev.kind == "note":
                    body = f"{ev.letter}*{ev.octave}"
                else:
                    body = "[" + " ".join(f"{it['letter']}*{it['octave']}" for it in ev.items
                                          if it.get("kind") == "note") + "]"
        elif ev.kind != "rest":
            return text                       # altro (accordi per sigla, percussioni): non si tocca
        if body is None:
            tokens.append(f"{prefix}r")
            continue
        if ev.velocity != velocity:
            tokens.append(f"{ev.velocity}@")
            velocity = ev.velocity
        tokens.append(prefix + body)
    return " ".join(tokens)


# ---------------------------------------------------------------------------
# Misure di una melodia (punteggio e statistiche)
# ---------------------------------------------------------------------------

def _scale_degree(pitch: int, scale_pcs) -> float:
    """Il grado della scala di una nota, contato dalla nota piu' bassa: (ottava x note della scala) + posto nella scala; una nota
    fuori scala sta a mezzo grado sopra quella della scala sotto di lei."""
    pcs = sorted(set(scale_pcs))
    pc = pitch % 12
    below = [i for i, s in enumerate(pcs) if s <= pc]
    index = below[-1] if below else -1
    degree = (pitch // 12) * len(pcs) + index
    return degree + (0 if index >= 0 and pcs[index] == pc else 0.5)


def melody_measures(notes, bar_beats: float = 4.0, scale=None) -> dict:
    """Le misure di una melodia 'notes' = [(inizio in beat, durata, nota MIDI)] (una voce sola): quote 0-1 di intervalli per
    grado (1-2 semitoni), ribattuti, terze (3-4), salti (5 e oltre), battute con lo stesso ritmo / le stesse note (anche
    trasposte) di un'altra, durate diverse, quante volte compare la nota piu' alta, cadenza (ultima nota e sua durata).
    Poi: battute con lo stesso ritmo e lo stesso profilo (sale, scende, resta) di un'altra ("same_contour"), la serie piu' lunga
    di note uguali di fila ("max_run") e l'estensione in semitoni ("range"); con 'scale' (le classi di altezza della scala) anche
    le battute uguali a un'altra per gradi della scala ("same_degrees"): la sequenza diatonica, che per semitoni non torna.
    "breath": le finestre di due battute che finiscono con una nota lunga o una pausa (il respiro a fine frase)."""
    notes = sorted(notes)
    out = {"notes": len(notes)}
    steps = [abs(b[2] - a[2]) for a, b in zip(notes, notes[1:])]
    n = len(steps) or 1
    out["step"] = sum(1 <= s <= 2 for s in steps) / n
    out["repeat"] = sum(s == 0 for s in steps) / n
    out["third"] = sum(3 <= s <= 4 for s in steps) / n
    out["leap"] = sum(s >= 5 for s in steps) / n
    bars: Dict[int, list] = {}
    for start, duration, pitch in notes:
        bars.setdefault(int(start // bar_beats + 1e-6), []).append((round(start % bar_beats, 3), round(duration, 3), pitch))

    def shared(sig) -> float:
        sigs = [sig(b) for b in bars.values()]
        return sum(sigs.count(s) > 1 for s in sigs) / len(sigs) if sigs else 0.0
    out["same_rhythm"] = shared(lambda b: tuple((o, d) for o, d, _p in b))
    out["same_notes"] = shared(lambda b: tuple((o, d, p) for o, d, p in b))
    out["same_notes_transposed"] = shared(lambda b: tuple((o, d, p - b[0][2]) for o, d, p in b))
    out["same_contour"] = shared(lambda b: tuple((o, d) for o, d, _p in b) + tuple((y > x) - (y < x) for (_a, _b, x), (_c, _d, y) in zip(b, b[1:])))
    if scale:
        out["same_degrees"] = shared(lambda b: tuple((o, d, _scale_degree(p, scale) - _scale_degree(b[0][2], scale)) for o, d, p in b))
    pitches = [p for _s, _d, p in notes]
    run = best = 1 if pitches else 0
    for a, b in zip(pitches, pitches[1:]):
        run = run + 1 if a == b else 1
        best = max(best, run)
    out["max_run"] = best
    out["range"] = (max(pitches) - min(pitches)) if pitches else 0
    # respiro: le finestre di due battute che finiscono con una nota lunga (un tempo e mezzo) o con una pausa di almeno mezzo tempo
    windows = {}
    for start, duration, _p in notes:
        windows.setdefault(int(start // (2 * bar_beats) + 1e-6), []).append((start, duration))
    breaths = 0
    for w, inside in windows.items():
        end = (w + 1) * 2 * bar_beats
        last_start, last_duration = max(inside)
        following = min((s for s, _d, _p in notes if s >= end - 1e-6), default=end + 1)
        breaths += last_duration >= 1.5 - 1e-6 or min(end, following) - (last_start + last_duration) >= 0.5 - 1e-6
    out["breath"] = breaths / len(windows) if windows else 0.0
    out["durations"] = len({round(d, 3) for _s, d, _p in notes})
    top = max((p for _s, _d, p in notes), default=0)
    out["top_count"] = sum(p == top for _s, _d, p in notes)
    firsts = [b[0][0] for b in bars.values() if b]
    # battute che partono in levare; una nota anticipata e legata oltre la stanghetta e' una sincope, non una partenza in levare
    tied = sum(1 for k, b in bars.items() if b and b[0][0] >= 0.5 - 1e-6
               and any(s < k * bar_beats - 1e-6 and s + d > k * bar_beats + 1e-6 for s, d, _p in notes))
    out["offbeat_start"] = (sum(f >= 0.5 - 1e-6 for f in firsts) - tied) / len(firsts) if firsts else 0.0
    out["synco"] = sum(d >= 1.0 - 1e-6 and abs(start % 1 - 0.5) < 1e-6 for start, d, _p in notes) / max(1, len(notes))
    out["short_notes"] = sum(d <= 0.5 + 1e-6 for _s, d, _p in notes) / max(1, len(notes))
    out["last_pitch"] = notes[-1][2] if notes else None
    out["last_duration"] = notes[-1][1] if notes else 0.0
    return out

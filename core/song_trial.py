"""
«Prova sul brano»: un materiale (un riff, un ritmo o una melodia) applicato a un brano esistente, senza toccare il brano.

Il brano fa da struttura (read_structure: sezioni, tonalita', accordi, melodia), il materiale la riempie (read_material) e
apply_material ne fa un progetto nuovo, in normale testo ST. Nessuna scelta casuale: a parita' di scelte il risultato e' lo stesso.

- Gli accordi scritti nel brano (i simboli) valgono cosi' come sono; gli altri si ricavano dalle note.
- Il riff e' sempre una traccia nuova. Resta fedele (FAITHFUL: si sposta con gli accordi e cambia solo le note che urtano la
  melodia) o si adatta (ADAPTED: sta nella tonalita' e negli accordi).
- Nelle sezioni del riff tace l'accompagnamento fitto alla stessa altezza, tacciono gli interventi dei fiati, e gli altri
  accompagnamenti stanno almeno COMP_BELOW_DB sotto la melodia. Basso, batteria e melodia non si toccano mai.
- Il ritmo sta in core.song_trial_rhythm, la melodia in core.song_trial_melody.
"""

import copy
import math
import os
import re
from dataclasses import dataclass, field, replace
from typing import Callable, Dict, List, Optional, Sequence, Tuple

from .arrangement import flatten_clips_to_text, parse_track_text, song_sections
from .auto_balance import MAX_VOLUME, MIN_VOLUME, SLOPE_DB, track_roles
from .chords import pc_to_letter
from .i18n import tr
from .instruments import InstrumentProfile, gm_family_for_program
from .key_detect import detect_key
from .model import Clip, Pattern, Project, Track
from .rhythm_generate import _pc_of_name, _third_and_seventh

BAR = 4.0                         # per ora solo brani in 4/4
EPS = 1e-6
FAITHFUL, ADAPTED = "faithful", "adapted"
MAX_RIFF_BARS = 8
RIFF, RHYTHM, MELODY = "riff", "rhythm", "melody"

BASS_WEIGHT = 2.5                 # quanto pesa il basso nel riconoscere gli accordi
SPLIT_MARGIN = 0.15               # quanto devono spiegare meglio due accordi, per dividere una battuta
SEVENTH_HELD = 0.5                # la settima vale se l'accompagnamento la tiene per questa parte dell'accordo...
SEVENTH_TIMES = 3                 # ... o la suona almeno tante volte
CLASH_BEATS = 0.2                 # un semitono con la melodia piu' lungo di cosi' e' un urto
SILENT_BARS = 2 / 3               # una sezione e' libera se la melodia tace in questa parte delle battute
MIN_SECTION_BARS = 4
DENSE_ATTACKS = 12                # un accompagnamento fitto: attacchi per battuta...
NEAR_SEMITONES, NEAR_SHARE = 2, 1 / 3        # ... e quante note del riff gli stanno a ridosso
RIFF_BELOW_DB, COMP_BELOW_DB = 1.0, 6.0
CONTROL_SLOPE_DB = 40.0           # dB per decade dell'automazione vol= (solo CC7)
STAY = 0.4                        # quanto conta restare all'altezza del riff, rispetto ai salti
SHIFT_LOW, SHIFT_HIGH = -11, 6    # di quanto si sposta al massimo una battuta del riff fedele

SCALES = {False: (0, 2, 4, 5, 7, 9, 11), True: (0, 2, 3, 5, 7, 8, 10)}
# i nomi delle sezioni nelle lingue del programma (e quelli piu' usati)
_KINDS = (("intro", r"^intro"), ("fade", r"fade|dissolv|sfum|fondu|fundido|desvanec"), ("other", r"^(pre|post)"),
          ("chorus", r"ritornello|chorus|refrain|estribillo"), ("ending", r"^(finale?|ending|outro|coda|fin)\b"),
          ("verse", r"strofa|verse|couplet|estrofa"))


class TrialError(ValueError):
    """Il brano o il materiale non si possono usare: il messaggio e' per chi compone."""


@dataclass(frozen=True)
class Note:
    start: float                  # in quarti
    duration: float
    pitch: int
    velocity: int = 100

    @property
    def end(self) -> float:
        return self.start + self.duration


@dataclass(frozen=True)
class Hit:
    """Un colpo di batteria. 'shift': i millisecondi di anticipo (< 0) o di ritardo con cui suona."""
    start: float
    name: str
    velocity: int = 100
    shift: int = 0


@dataclass(frozen=True)
class Chord:
    start: float
    duration: float
    root: int                     # classe di altezza 0-11
    third: Optional[int] = 4      # semitoni sopra la fondamentale; None: senza terza
    seventh: Optional[int] = None
    bass: Optional[int] = None
    written: bool = False         # scritto nel brano con il suo simbolo
    corrected: bool = False       # corretto a mano

    @property
    def end(self) -> float:
        return self.start + self.duration

    @property
    def pcs(self) -> Tuple[int, ...]:
        intervals = [0] + ([self.third] if self.third is not None else []) + [7] + ([self.seventh] if self.seventh else [])
        return tuple((self.root + i) % 12 for i in intervals)

    @property
    def name(self) -> str:
        letter = pc_to_letter(self.root)
        text = letter[0].upper() + letter[1:] + {(3, None): "m", (3, 10): "m7", (4, 10): "7", (4, 11): "maj7", (3, 11): "mMaj7",
                                                 (None, None): "5", (None, 10): "7sus4"}.get((self.third, self.seventh), "")
        if self.bass is not None and self.bass != self.root:
            low = pc_to_letter(self.bass)
            text += "/" + low[0].upper() + low[1:]
        return text


# I tipi fra cui si corregge un accordo: suffisso -> (terza, settima)
QUALITIES = {"": (4, None), "m": (3, None), "7": (4, 10), "m7": (3, 10), "maj7": (4, 11)}


@dataclass
class Section:
    name: str
    start: float
    end: float
    kind: str
    label: str = ""               # il nome, numerato se la sezione torna

    @property
    def bars(self) -> int:
        return int(round((self.end - self.start) / BAR))


@dataclass
class Structure:
    sections: List[Section]
    key: str
    key_certain: bool             # scritta nel brano (e non stimata)
    chords: List[Chord]
    melody: List[Note]            # le tracce della melodia
    filler: List[Note]            # la linea di un'altra parte dove la melodia tace
    fillers: Dict[int, str]       # sezione -> la traccia che li' fa da melodia
    roles: Dict[str, str]
    notes: Dict[str, List[Note]] = field(default_factory=dict)
    chords_found: bool = True     # False: nessuna parte li fa capire (ci sono solo degli accordi di tonica da correggere)

    def heard_melody(self) -> List[Note]:
        return sorted(self.melody + self.filler, key=lambda n: (n.start, n.pitch))

    def chord_at(self, beat: float, chords: Optional[Sequence[Chord]] = None) -> Chord:
        chords = self.chords if chords is None else chords
        return next((c for c in chords if c.start - EPS <= beat < c.end - EPS), chords[-1])

    def melody_silent(self, section: Section) -> bool:
        """La melodia tace in almeno due battute su tre."""
        silent = 0
        for bar in range(section.bars):
            a = section.start + bar * BAR
            heard = sum(max(0.0, min(n.end, a + BAR) - max(n.start, a)) for n in self.melody)
            silent += heard < 0.5
        return silent >= SILENT_BARS * section.bars - EPS

    def proposed_sections(self, kind: str = RIFF) -> List[int]:
        """Dove proporre il materiale: per il riff l'introduzione e dove la melodia tace; se non tace mai, e per il ritmo,
        introduzione, ritornelli e finale. Senza questi nomi, tutte. Per la melodia nessuna: lo decide chi compone."""
        if kind == MELODY:
            return []
        named = [i for i, s in enumerate(self.sections) if s.kind in ("intro", "chorus", "ending")] or list(range(len(self.sections)))
        if kind == RHYTHM:
            return named
        intro = [i for i, s in enumerate(self.sections) if s.kind == "intro"]
        free = [i for i, s in enumerate(self.sections)
                if i not in intro and s.kind != "fade" and s.bars >= MIN_SECTION_BARS and self.melody_silent(s)]
        return sorted(intro + free) if free else named

    def listening_section(self, chosen: Sequence[int]) -> int:
        """La sezione da ripetere nell'ascolto: il primo ritornello scelto, altrimenti la prima scelta."""
        chosen = sorted(chosen)
        first = [i for i in chosen if self.sections[i].kind == "chorus"] or chosen
        if first:
            return first[0]
        return next((i for i, s in enumerate(self.sections) if s.kind == "chorus"), 0)


@dataclass
class Material:
    kind: str
    notes: List[Note]
    bars: int
    key: str = ""
    name: str = ""
    instrument: Optional[InstrumentProfile] = None
    problem: str = ""             # perche' non si puo' scegliere ("" = si puo')
    hits: List[Hit] = field(default_factory=list)          # i colpi, per un ritmo


@dataclass
class Options:
    adaptation: str = FAITHFUL
    sections: Optional[List[int]] = None                  # None = quelle proposte
    instrument: Optional[InstrumentProfile] = None        # None = quello del materiale
    chords: Dict[float, Chord] = field(default_factory=dict)      # corretti a mano: inizio dell'accordo -> accordo
    key: str = ""                                         # la tonalita' scelta a mano ("" = quella del brano)


# ---------------------------------------------------------------- leggere le note

def event_notes(ev, instrument) -> List[int]:
    """Le altezze che suona un evento ([] per pause, comandi e colpi)."""
    from st_language.midi import pitch_to_midi, resolve_event_notes
    if ev.kind == "slide" and ev.slide_points:
        letter, octave = ev.slide_points[-1]
        return [int(pitch_to_midi(letter, octave))]
    if ev.kind not in ("note", "chord", "block"):
        return []
    return [int(n) for n in resolve_event_notes(ev, instrument)[0] or ()]


def notes_of_events(events, instrument) -> List[Note]:
    from st_language.midi import sounding_events
    return [Note(float(ev.start), float(ev.duration), pitch, int(ev.velocity or 100))
            for ev in sounding_events(events) if ev.duration > 0 and not ev.grace for pitch in event_notes(ev, instrument)]


def hits_of_events(events) -> List[Hit]:
    """I colpi di batteria, nell'ordine in cui suonano."""
    from .instruments import PERCUSSION_ALIASES
    out = {}
    for ev in events:
        if ev.grace or ev.duration <= 0:
            continue
        names = [ev.name] if ev.kind == "percussion" else \
            [i["name"] for i in ev.items or () if i.get("kind") == "percussion"] if ev.kind == "block" else []
        for name in names:
            name = PERCUSSION_ALIASES.get(name, name)
            out.setdefault((round(ev.start, 4), name), Hit(float(ev.start), name, int(ev.velocity or 100), int(ev.shift or 0)))
    return [out[k] for k in sorted(out)]


def song_swing(project: Project) -> Optional[Tuple[float, float]]:
    """Lo swing del brano, se lo ha la maggior parte delle sue note: le parti nuove lo seguono."""
    found: Dict = {}
    for track in project.tracks:
        if track.is_audio or track.instrument.is_percussion:
            continue
        for ev in track.parsed_events(project.patterns, meter=project.meter()):
            if ev.kind in ("note", "chord", "block", "slide"):
                found[ev.swing] = found.get(ev.swing, 0) + 1
    best = max(found, key=lambda k: found[k], default=None)
    return best


def _check_meter(project: Project) -> None:
    meters = [project.time_sig] + [value for _bar, value in project.metrica_changes]
    if any(m.strip() != "4/4" for m in meters) or project.pickup:
        raise TrialError(tr("Per ora funziona solo con brani in 4/4."))


def _section_kind(name: str) -> str:
    return next((kind for kind, pattern in _KINDS if re.search(pattern, name.strip().lower())), "other")


def _read_sections(project: Project) -> List[Section]:
    end = 0.0
    for track in project.tracks:
        for ev in ([] if track.is_audio else track.parsed_events(project.patterns, meter=project.meter())):
            if ev.kind not in ("rest", "control", "tempo_marker"):
                end = max(end, ev.start + ev.duration)
    end = BAR * math.ceil(end / BAR - 0.01)
    if end <= 0:
        raise TrialError(tr("Il brano non ha note: non c'e' niente su cui provare."))
    starts = []
    for beat, name in song_sections(project):
        beat = BAR * round(beat / BAR)                     # un box che entra in levare appartiene alla battuta dopo
        if beat < end and (not starts or beat > starts[-1][0]):
            starts.append((beat, name))
    if not starts:
        starts = [(0.0, tr("Tutto il brano"))]
    elif starts[0][0] > 0:
        # prima della prima sezione della traccia di riferimento: le altre parti possono avere gia' un box (Intro)
        early = sorted((c.start_beat, c.name) for t in project.tracks if not t.is_audio for c in t.clips
                       if c.name and c.start_beat < starts[0][0] - EPS)
        starts.insert(0, (0.0, early[0][1] if early else tr("Inizio")))
    sections = [Section(name, a, b, _section_kind(name))
                for (a, name), b in zip(starts, [s[0] for s in starts[1:]] + [end])]
    names = [s.name for s in sections]
    for i, s in enumerate(sections):
        s.label = f"{s.name} {names[:i + 1].count(s.name)}" if names.count(s.name) > 1 else s.name
    return sections


def _read_roles(project: Project, notes: Dict[str, List[Note]]) -> Dict[str, str]:
    """Il ruolo di ogni traccia: melody, bass, drums, horn (gli interventi dei fiati) o comp. Di un brano generato si sanno."""
    known = track_roles(project, "// quick: " + project.quick if project.quick else "")
    roles = {}
    for track in project.tracks:
        if track.is_audio or track.mute:
            continue
        instrument = track.instrument
        if instrument.is_percussion:
            roles[track.name] = "drums"
            continue
        own = notes.get(track.name) or []
        if not own:
            continue
        attacks = len({round(n.start, 4) for n in own})
        single = attacks >= 0.7 * len(own)
        role = known.get(track.name)
        if instrument.gm_program == 47:                    # i timpani segnano i tempi: ne' melodia ne' accompagnamento
            roles[track.name] = "other"
        elif role == "bass" or gm_family_for_program(instrument.gm_program) == "Bassi":
            roles[track.name] = "bass"
        elif role == "horn" or (56 <= instrument.gm_program <= 67 and not single):
            roles[track.name] = "horn"
        elif role == "melody" or (not instrument.polyphonic and single):
            roles[track.name] = "melody"
        else:
            roles[track.name] = "comp"
    return roles


def _filler_lines(sections, roles, notes, melody) -> Tuple[List[Note], Dict[int, str]]:
    """Dove la melodia tace per tutta una sezione, la linea acuta a note singole di un'altra parte (un piano che suona il tema
    nell'introduzione). Un arpeggio regolare non e' un tema."""
    lines, who = [], {}
    for i, s in enumerate(sections):
        if any(s.start - EPS <= n.start < s.end - EPS for n in melody):
            continue
        best = None
        for name, role in roles.items():
            own = [n for n in notes.get(name, ()) if s.start - EPS <= n.start < s.end - EPS]
            if role != "comp" or len(own) < 2 or len({round(n.start, 4) for n in own}) < len(own):
                continue
            if len({round(n.duration, 3) for n in own}) == 1:
                continue
            height = sum(n.pitch for n in own) / len(own)
            if best is None or height > best[0]:
                best = (height, name, own)
        if best is not None and best[0] >= 60:
            who[i] = best[1]
            lines += best[2]
    return lines, who


# ---------------------------------------------------------------- gli accordi

def _overlap(n: Note, a: float, b: float) -> float:
    return max(0.0, min(n.end, b) - max(n.start, a))


def _key(name: str) -> Tuple[int, bool]:
    """(tonica, minore?) di "Dm", "G", "F# minor"."""
    m = re.match(r"^\s*([A-Ga-g][#b]?)\s*(.*)$", name or "")
    if not m:
        return 0, False
    rest = m.group(2).strip()
    return _pc_of_name(m.group(1)) or 0, rest.startswith("m") and not rest.startswith("maj")


def scale_pcs(key: str) -> set:
    tonic, minor = _key(key)
    return {(tonic + i) % 12 for i in SCALES[minor]}


def _best_triad(weights, low_pc, scale) -> Tuple[float, int, int]:
    """(quanto spiega, fondamentale, terza) della triade che spiega meglio le note di un tratto."""
    total = sum(weights) or 1.0
    best = None
    for root in range(12):
        for third in (4, 3):
            inside = weights[root] + weights[(root + third) % 12] + 0.9 * weights[(root + 7) % 12]
            score = (inside - 0.5 * (total - inside)) / total
            score += 0.2 * (low_pc == root) + 0.1 * (weights[root] > 0)
            score += 0.02 * sum((root + i) % 12 in scale for i in (0, third, 7))      # senza terza decide la tonalita'
            if best is None or score > best[0] + EPS:
                best = (score, root, third)
    return best


def _weights(comp, bass, a, b):
    weights = [0.0] * 12
    for notes, factor in ((comp, 1.0), (bass, BASS_WEIGHT)):
        for n in notes:
            weights[n.pitch % 12] += factor * _overlap(n, a, b)
    low = [n for n in bass if _overlap(n, a, b) > 0]
    first = min(low, key=lambda n: (max(n.start, a), n.pitch)).pitch % 12 if low else None
    return weights, first


def _with_seventh(root, third, comp, a, b) -> Optional[int]:
    """La settima, solo se l'accompagnamento la tiene a lungo o la ripete: una nota di passaggio non conta."""
    for interval in (10, 11):
        if interval == 11 and third == 3:
            continue
        pc = (root + interval) % 12
        own = [n for n in comp if n.pitch % 12 == pc and _overlap(n, a, b) > 0]
        held = sum(_overlap(n, a, b) for n in own)
        if held >= SEVENTH_HELD * (b - a) or (len({round(n.start, 3) for n in own}) >= SEVENTH_TIMES and held >= 0.25 * (b - a)):
            return interval
    return None


def _derived_bar(comp, bass, a, scale, previous) -> List[Chord]:
    """Gli accordi di una battuta ricavati dalle note: uno, o due se le meta' si spiegano molto meglio da sole."""
    half = BAR / 2
    spans = []
    whole, low = _weights(comp, bass, a, a + BAR)
    if sum(whole) <= EPS:
        return [replace(previous, start=a, duration=BAR)] if previous else []
    full = _best_triad(whole, low, scale)
    parts = []
    for x in (a, a + half):
        weights, low = _weights(comp, bass, x, x + half)
        parts.append((_best_triad(weights, low, scale) if sum(weights) > EPS else None, weights))
    if all(p[0] for p in parts) and parts[0][0][1:] != parts[1][0][1:]:
        def explained(weights, triad):
            return sum(weights[(triad[1] + i) % 12] for i in (0, triad[2], 7)) / (sum(weights) or 1.0)
        alone = sum(explained(w, t) for t, w in parts) / 2
        together = sum(explained(w, full) for _t, w in parts) / 2
        if alone > together + SPLIT_MARGIN:
            spans = [(a, half, parts[0][0]), (a + half, half, parts[1][0])]
    if not spans:
        spans = [(a, BAR, full)]
    return [Chord(x, length, t[1], t[2], _with_seventh(t[1], t[2], comp, x, x + length)) for x, length, t in spans]


def _written_chords(project: Project, roles, tracks: Optional[List[str]] = None) -> Dict[float, Chord]:
    """Gli accordi scritti col loro simbolo, per mezza battuta: {inizio: accordo}. Vale quello che dura di piu'."""
    from .chords import parse_chord_symbol
    lengths: Dict[float, Dict[tuple, float]] = {}
    for track in project.tracks:
        if (track.name not in tracks) if tracks else (roles.get(track.name) not in ("comp", "horn")):
            continue
        for ev in track.parsed_events(project.patterns, meter=project.meter()):
            if ev.kind != "chord" or ev.duration <= 0:
                continue
            try:
                chord = parse_chord_symbol(ev.symbol)
            except ValueError:
                continue
            third, seventh = _third_and_seventh(chord.intervals)
            what = (chord.root_pc, third, seventh, _pc_of_name(ev.bass))
            x = 2.0 * int((ev.start + EPS) / 2)
            while x < ev.start + ev.duration - EPS:
                length = min(ev.start + ev.duration, x + 2) - max(ev.start, x)
                found = lengths.setdefault(x, {})
                found[what] = found.get(what, 0.0) + length
                x += 2.0
    out = {}
    for x, found in lengths.items():
        what, length = max(found.items(), key=lambda item: item[1])
        if length >= 0.25 - EPS:
            out[x] = Chord(x, 2.0, *what, written=True)
    return out


def read_chords(project: Project, roles, notes, end: float, key: str, without: Optional[Dict[float, str]] = None,
                tracks: Optional[List[str]] = None) -> List[Chord]:
    """Gli accordi del brano, uno per battuta o per mezza battuta. 'without': inizio di battuta -> la traccia che li' fa da
    melodia. 'tracks': leggili solo da queste tracce."""
    written = _written_chords(project, roles, tracks)
    scale = scale_pcs(key)
    chosen = tracks or [n for n, r in roles.items() if r in ("comp", "horn")]
    comp = [(name, n) for name in chosen for n in notes.get(name, ())]
    bass = [] if tracks else [n for name, r in roles.items() if r == "bass" for n in notes[name]]
    out: List[Chord] = []
    for bar in range(int(round(end / BAR))):
        a = bar * BAR
        skip = (without or {}).get(a)
        here = [n for name, n in comp if name != skip and _overlap(n, a, a + BAR) > 0]
        low = [n for n in bass if _overlap(n, a, a + BAR) > 0]
        if not here and not low:
            here = [n for _name, n in comp if _overlap(n, a, a + BAR) > 0]
        derived = _derived_bar(here, low, a, scale, out[-1] if out else None)
        halves, refuted = [], False
        for x in (a, a + 2.0):
            guess = next((c for c in derived if c.start - EPS <= x < c.end - EPS), None)
            found = written.get(x)
            if found is not None and guess is not None and found.bass is None:
                # un simbolo che il basso smentisce e' solo la parte alta dell'accordo (Fa#m sopra un Re: Re maj7)
                under = min((n for n in low if _overlap(n, x, x + 2.0) > 0), key=lambda n: max(n.start, x), default=None)
                if ((under is not None and under.pitch % 12 not in found.pcs)
                        or (refuted and guess.duration == BAR and set(found.pcs) <= set(guess.pcs))):
                    found, refuted = None, True
            if found is None and guess is not None:
                found = replace(guess, start=x, duration=2.0)
            if found is not None:
                halves.append(found)
        if len(halves) == 2 and (halves[0].root, halves[0].third, halves[0].bass) == (halves[1].root, halves[1].third, halves[1].bass):
            both = halves[0] if halves[0].seventh == halves[1].seventh or halves[0].seventh else halves[1]
            halves = [replace(both, start=a, duration=BAR, written=halves[0].written or halves[1].written)]
        out += halves
    if out and out[0].start > 0:                            # le prime battute senza accordi prendono il primo
        out = [replace(out[0], start=b * BAR, duration=BAR, written=False) for b in range(int(out[0].start // BAR))] + out
    return out


def read_structure(project: Project, key: str = "", chord_tracks: Optional[List[str]] = None) -> Structure:
    """Sezioni, tonalita', accordi e melodia del brano. Solleva TrialError se non si puo' usare."""
    _check_meter(project)
    sections = _read_sections(project)
    notes = {t.name: notes_of_events(t.parsed_events(project.patterns, meter=project.meter()), t.instrument)
             for t in project.tracks if not t.is_audio and not t.instrument.is_percussion}
    roles = _read_roles(project, notes)
    certain = bool(key or project.key)
    key = key or project.key or detect_key(project) or "C"
    melody = [n for name, r in roles.items() if r == "melody" for n in notes[name]]
    filler, fillers = _filler_lines(sections, roles, notes, melody)
    without = {sections[i].start + b * BAR: name for i, name in fillers.items() for b in range(sections[i].bars)}
    chords = read_chords(project, roles, notes, sections[-1].end, key, without, chord_tracks)
    found = bool(chords)
    if not found:
        tonic, minor = _key(key)
        chords = [Chord(b * BAR, BAR, tonic, 3 if minor else 4) for b in range(int(round(sections[-1].end / BAR)))]
    return Structure(sections, key, certain, chords, melody, filler, fillers, roles, notes, found)


# ---------------------------------------------------------------- leggere il materiale

def _same_time(notes: List[Note]) -> float:
    """La parte degli attacchi in cui suonano piu' note insieme."""
    onsets: Dict[float, int] = {}
    for n in notes:
        onsets[round(n.start, 3)] = onsets.get(round(n.start, 3), 0) + 1
    return sum(k > 1 for k in onsets.values()) / max(1, len(onsets))


def one_voice(notes: List[Note]) -> List[Note]:
    """La voce piu' acuta, una nota alla volta."""
    top: Dict[float, Note] = {}
    for n in notes:
        x = round(n.start, 4)
        if x not in top or n.pitch > top[x].pitch:
            top[x] = n
    line = [top[x] for x in sorted(top)]
    return [replace(n, duration=min(n.duration, following.start - n.start)) for n, following in zip(line, line[1:])] + line[-1:]


def material_from_notes(notes: List[Note], name: str, instrument: InstrumentProfile, key: str = "", kind: str = RIFF,
                        bars: int = 0, percussion: bool = False, hits: Sequence[Hit] = ()) -> Material:
    notes, hits = sorted(notes, key=lambda n: (n.start, n.pitch)), list(hits)
    end = max([n.end for n in notes] + [h.start + 0.25 for h in hits], default=0.0)
    length = bars or max(1, math.ceil(end / BAR - 0.01))
    problem = ""
    if kind == RHYTHM:
        if not percussion:
            from .song_trial_rhythm import hits_of_notes
            hits = hits_of_notes(notes)
        if not hits:
            problem = tr("Non ci sono colpi.")
    elif percussion:
        problem = tr("Da una batteria non si ricava un riff.") if kind == RIFF else \
            tr("Da una batteria non si ricava una melodia: usala come ritmo.")
    elif not notes:
        problem = tr("Non ci sono note.")
    elif kind == RIFF and length > MAX_RIFF_BARS:
        problem = tr("Un riff puo' durare al massimo 8 battute.")
    elif kind == MELODY:
        if _same_time(notes) > 0.5:
            problem = tr("Qui ci sono accordi, non una melodia.")
        else:
            notes = one_voice(notes)
    material = Material(kind, notes, length, key, name, instrument, problem, hits if kind == RHYTHM else [])
    if notes and not key:
        histogram = [0.0] * 12
        for n in notes:
            histogram[n.pitch % 12] += n.duration
        from .key_detect import _best_key, _key_name
        material.key = _key_name(*(_best_key(histogram) or (0, False)))
    return material


def read_material(text: str, patterns: Dict[str, Pattern], kind: str = RIFF, instrument: Optional[InstrumentProfile] = None,
                  name: str = "", key: str = "") -> Material:
    """Il materiale scritto in notazione ST (il corpo di un pattern, o il testo di una traccia)."""
    from .instruments import get_instrument
    instrument = instrument or get_instrument("Guitar")
    events = parse_track_text(text, patterns, default_octave=instrument.default_octave, instrument=instrument)
    sounding = [ev for ev in events if ev.kind not in ("rest", "control", "tempo_marker")]
    length = max((ev.start + ev.duration for ev in events), default=0.0)
    bars = max(1, math.ceil(length / BAR - 0.01))
    hits = hits_of_events(events)
    percussion = instrument.is_percussion or (bool(sounding) and all(hits_of_events([ev]) for ev in sounding if not ev.grace))
    return material_from_notes([] if percussion else notes_of_events(events, instrument), name, instrument, key, kind, bars,
                               percussion, hits)


def _pattern_instrument(project: Project, name: str) -> Optional[InstrumentProfile]:
    """Lo strumento della prima traccia che richiama il pattern (anche attraverso un altro pattern)."""
    names, grown = {name}, True
    while grown:
        more = {p.name for p in project.patterns.values() if p.name not in names
                and any(re.search(r"%" + re.escape(n) + r"(?!\w)", " ".join(p.tokens)) for n in names)}
        grown = bool(more)
        names |= more
    for track in project.tracks:
        text = "\n".join(c.text for c in track.clips) if track.clips else track.text
        if not track.is_audio and any(re.search(r"%" + re.escape(n) + r"(?!\w)", text) for n in names):
            return track.instrument
    return None


def sings(material: Material) -> bool:
    pitches = [n.pitch for n in material.notes]
    return not material.instrument.polyphonic and len(set(pitches)) >= 3 and sum(pitches) / len(pitches) >= 52


def song_materials(project: Project, kind: str = RIFF) -> List[Material]:
    """Il materiale del brano: i suoi pattern. Le batterie valgono solo come ritmo, e li' vengono per prime; fra le melodie
    vengono prima le linee che si muovono, non troppo gravi, di uno strumento a una voce; gli accordi non ci sono."""
    from .instruments import get_instrument
    out = []
    for pattern in project.patterns.values():
        instrument = _pattern_instrument(project, pattern.name)
        try:
            material = read_material(" ".join(pattern.tokens), project.patterns, kind, instrument, pattern.name, project.key)
        except ValueError:
            continue
        drums = (instrument is not None and instrument.is_percussion) or (kind == RHYTHM and bool(material.hits) and not material.notes)
        if drums and instrument is None:                   # un pattern di batteria che nessuna traccia richiama
            material.instrument = get_instrument("Drums")
        if kind == RHYTHM:
            if material.hits:
                out.append((not drums, material))
        elif not drums and material.problem not in (tr("Da una batteria non si ricava un riff."),
                                                    tr("Da una batteria non si ricava una melodia: usala come ritmo."),
                                                    tr("Qui ci sono accordi, non una melodia.")):
            out.append((kind == MELODY and not sings(material), material))
    return [material for _later, material in sorted(out, key=lambda x: x[0])]


@dataclass
class FilePart:
    name: str
    notes: List[Note]
    bars: int
    instrument: InstrumentProfile
    percussion: bool
    is_pattern: bool = False
    hits: List[Hit] = field(default_factory=list)


@dataclass
class MaterialFile:
    name: str
    tempo: float
    key: str
    parts: List[FilePart]


FILE_TYPES = (".st", ".mid", ".midi")


def open_song(path: str) -> Project:
    """Il brano di un file .st o .mid. Solleva TrialError con un messaggio chiaro."""
    extension = os.path.splitext(path)[1].lower()
    if extension not in FILE_TYPES:
        raise TrialError(tr("Questo tipo di file non va bene: usa .mid o .st."))
    try:
        if extension == ".st":
            from .project_io import load_project_file
            project = load_project_file(path)
            if not project.file_recognized:
                raise ValueError(path)
        else:
            from .midi_import import import_midi_file
            project = import_midi_file(path)
            project.name = os.path.splitext(os.path.basename(path))[0]
        return project
    except Exception as e:
        raise TrialError(tr("Non riesco a leggere questo file: forse e' rovinato.")) from e


def open_material_file(path: str) -> MaterialFile:
    """Le parti (e per un .st anche i pattern) di un file .mid o .st. Solleva TrialError con un messaggio chiaro."""
    project = open_song(path)
    try:
        parts = []
        for track in project.tracks:
            if track.is_audio:
                continue
            events = track.parsed_events(project.patterns, meter=project.meter())
            notes = notes_of_events(events, track.instrument)
            drums = track.instrument.is_percussion
            hits = hits_of_events(events)
            if drums:
                notes = []
            if notes or hits:
                end = max(ev.start + ev.duration for ev in events)
                parts.append(FilePart(track.name, notes, max(1, math.ceil(end / BAR - 0.01)), track.instrument,
                                      drums, hits=hits))
        for material in song_materials(project, RHYTHM):   # tutti i pattern: con le note, o con i colpi
            parts.append(FilePart("%" + material.name, material.notes, material.bars, material.instrument, not material.notes, True,
                                  material.hits))
    except Exception as e:
        raise TrialError(tr("Non riesco a leggere questo file: forse e' rovinato.")) from e
    if not parts:
        raise TrialError(tr("In questo file non ci sono note."))
    _check_meter(project)
    return MaterialFile(os.path.splitext(os.path.basename(path))[0], project.tempo_bpm, project.key, parts)


def material_from_part(part: FilePart, first_bar: int, bars: int, name: str, kind: str = RIFF,
                       key: str = "") -> Material:
    """Le battute scelte di una parte (first_bar da 0). 'key': la tonalita' scritta nel file; senza, si stima dalle note."""
    a, b = first_bar * BAR, (first_bar + bars) * BAR
    notes = [Note(n.start - a, min(n.end, b) - n.start, n.pitch, n.velocity)
             for n in part.notes if a - EPS <= n.start < b - EPS]
    hits = [replace(h, start=h.start - a) for h in part.hits if a - EPS <= h.start < b - EPS]
    return material_from_notes(notes, name, part.instrument, key, kind, bars, part.percussion, hits)


# ---------------------------------------------------------------- adattare il riff

def _riff_chords(material: Material) -> List[Chord]:
    """L'accordo di ogni battuta del riff (nel riff confermato Mi minore e La)."""
    scale, out = scale_pcs(material.key), []
    for bar in range(material.bars):
        a = bar * BAR
        here = [n for n in material.notes if a - EPS <= n.start < a + BAR - EPS]
        if not here:
            out.append(replace(out[-1], start=a) if out else Chord(a, BAR, _key(material.key)[0], 3 if _key(material.key)[1] else 4))
            continue
        weights, _low = _weights(here, [], a, a + BAR)
        first = min(here, key=lambda n: n.start).pitch % 12
        _score, root, third = _best_triad(weights, first, scale)
        out.append(Chord(a, BAR, root, third, _with_seventh(root, third, here, a, a + BAR)))
    return out


@dataclass
class _Segment:
    """Un pezzo di battuta del brano sotto un solo accordo, con le note del riff che ci cadono."""
    chord: Chord
    notes: List[Note]             # gia' al loro posto nel brano, con le altezze del riff
    source: Chord                 # l'accordo del riff a cui sono legate
    base: int                     # l'altezza della fondamentale nel riff
    shift: int = 0


def _root_pitch(notes: List[Note], root: int) -> int:
    """La fondamentale del riff, come altezza: la piu' grave che suona, o quella appena sotto la nota piu' grave."""
    own = [n.pitch for n in notes if n.pitch % 12 == root]
    low = min(n.pitch for n in notes)
    return min(own) if own else low - (low - root) % 12


def _segments(material, riff_chords, section, chords) -> List[_Segment]:
    """Il riff ripetuto sulla sezione, diviso dove cambia l'accordo. Dove un accordo dura quanto tutto il riff, questo
    resta legato a una sola fondamentale."""
    out = []
    for bar in range(section.bars):
        a = section.start + bar * BAR
        k = bar % material.bars
        source = riff_chords[k]
        first = section.start + (bar - k) * BAR
        length = min(material.bars * BAR, section.end - first)
        under = [c for c in chords if c.start < first + length - EPS and c.end > first + EPS]
        held = material.bars > 1 and len({c.root for c in under}) == 1
        mine = [n for n in material.notes if k * BAR - EPS <= n.start < (k + 1) * BAR - EPS]
        anchor = riff_chords[0] if held else source
        anchor_notes = [n for n in material.notes if n.start < BAR - EPS] if held else mine
        for chord in (c for c in chords if c.start < a + BAR - EPS and c.end > a + EPS):
            x, y = max(chord.start, a), min(chord.end, a + BAR)
            notes = [Note(n.start - k * BAR + a, n.duration, n.pitch, n.velocity) for n in mine
                     if x - EPS <= n.start - k * BAR + a < y - EPS]
            base = _root_pitch(anchor_notes or mine or material.notes, anchor.root)
            out.append(_Segment(replace(chord, start=x, duration=y - x), notes, anchor, base))
    return out


def _choose_shifts(segments: List[_Segment], low: int, high: int, fixed: Optional[List[Optional[int]]] = None) -> None:
    """Le ottave: i salti fra le fondamentali di una battuta e l'altra sono minimi (somma dei quadrati), dentro l'estensione."""
    if not segments:
        return
    choices = []
    for i, s in enumerate(segments):
        if fixed is not None and fixed[i] is not None:
            choices.append([(fixed[i], 0.0)])
            continue
        step = (s.chord.root - s.base) % 12
        pitches = [n.pitch for n in s.notes] or [s.base]
        here = []
        for shift in range(step - 48, step + 49, 12):
            outside = sum(p + shift < low or p + shift > high for p in pitches)
            far = 0.0 if SHIFT_LOW <= shift <= SHIFT_HIGH else 200.0 + abs(shift)
            here.append((shift, 1000.0 * outside + far + STAY * shift * shift))
        choices.append(here)
    costs = [[c for _s, c in choices[0]]]
    back = []
    for i in range(1, len(segments)):
        row, links = [], []
        for shift, own in choices[i]:
            root = segments[i].base + shift
            options = [costs[-1][j] + (root - segments[i - 1].base - other) ** 2 for j, (other, _c) in enumerate(choices[i - 1])]
            j = min(range(len(options)), key=lambda q: (options[q], q))
            row.append(options[j] + own)
            links.append(j)
        costs.append(row)
        back.append(links)
    j = min(range(len(costs[-1])), key=lambda q: (costs[-1][q], q))
    for i in range(len(segments) - 1, -1, -1):
        segments[i].shift = choices[i][j][0]
        if i:
            j = back[i - 1][j]


def _clashes(pitch: int, notes: Sequence[Note], melody: Sequence[Note]) -> bool:
    """La nota urta la melodia: un semitono (anche a ottave di distanza) per piu' di CLASH_BEATS."""
    for n in notes:
        for m in melody:
            if m.start >= n.end - EPS or m.end <= n.start + EPS:
                continue
            together = min(n.end, m.end) - max(n.start, m.start)
            if (pitch - m.pitch) % 12 in (1, 11) and (together > CLASH_BEATS + EPS or (abs(pitch - m.pitch) == 1 and together > EPS)):
                return True
    return False


def _without_clashes(notes: List[Note], chord: Chord, scale: set, melody: Sequence[Note], low: int, high: int,
                     ordered: bool = False) -> List[Note]:
    """Le note che urtano la melodia vanno alla nota dell'accordo piu' vicina che non urta, per tutto il tratto; note diverse
    non finiscono mai sulla stessa (e con 'ordered' resta l'ordine dal grave all'acuto). Se una nota cosi' non c'e', tacciono
    solo le volte in cui urta."""
    groups: Dict[int, List[Note]] = {}
    for n in notes:
        groups.setdefault(n.pitch, []).append(n)
    moved: Dict[int, int] = {p: p for p in groups}
    for pitch in sorted(p for p in groups if _clashes(p, groups[p], melody)):
        taken = {q for p, q in moved.items() if p != pitch}
        below = max((moved[p] for p in groups if p < pitch), default=-1)
        above = min((moved[p] for p in groups if p > pitch), default=999)
        for pcs in (set(chord.pcs), scale):
            options = [q for q in range(max(low, pitch - 7), min(high, pitch + 7) + 1)
                       if q % 12 in pcs and q not in taken and (not ordered or below < q < above)
                       and not _clashes(q, groups[pitch], melody)]
            if options:
                moved[pitch] = min(options, key=lambda q: (abs(q - pitch), -q))
                break
        else:
            notes = [n for n in notes if n.pitch != pitch or not _clashes(pitch, [n], melody)]
    return [replace(n, pitch=moved[n.pitch]) for n in notes]


def _adapted_notes(segment: _Segment, source: Chord, scale: set, low: int, high: int) -> List[Note]:
    """«Si adatta al brano»: le note del riff (gia' nella tonalita' del brano) si spostano il meno possibile. Fondamentale, terza
    e quinta vanno a una nota dell'accordo; le altre restano nella scala, mai un semitono sopra una nota dell'accordo.
    L'ordine dal grave all'acuto non cambia e due note diverse non diventano mai la stessa."""
    if not segment.notes:
        return []
    pitches = sorted({n.pitch for n in segment.notes})
    triad = {(source.root + i) % 12 for i in (0, source.third or 4, 7)}
    chord = set(segment.chord.pcs)
    lowest, highest = min(low, high - len(pitches)), high

    def cost(pitch: int, target: int) -> float:
        pc = target % 12
        if pitch % 12 in triad:
            penalty = 0.0 if pc in chord else 100.0
        else:
            penalty = 0.0 if pc in chord or (pc in scale and (target - 1) % 12 not in chord) else 100.0
        if pc not in scale and pc not in chord:
            penalty += 100.0
        return penalty + abs(target - pitch) + 0.001 * (target < pitch)

    targets = list(range(max(0, lowest), highest + 1))
    table = [[cost(pitches[0], t) for t in targets]]
    for pitch in pitches[1:]:
        best, row = math.inf, []
        for j, t in enumerate(targets):
            row.append(best + cost(pitch, t))
            best = min(best, table[-1][j])
        table.append(row)
    found, limit = {}, len(targets)
    for i in range(len(pitches) - 1, -1, -1):
        j = min(range(limit), key=lambda q: (table[i][q], q))
        found[pitches[i]] = targets[j]
        limit = j
    return [replace(n, pitch=found[n.pitch]) for n in segment.notes]


def _into_key(material: Material, key: str) -> int:
    """Di quanti semitoni spostare il riff per portarlo nella tonalita' del brano (o nella sua relativa)."""
    tonic, minor = _key(key)
    own, own_minor = _key(material.key)
    if minor != own_minor:
        tonic = (tonic + (9 if own_minor else 3)) % 12      # Sol maggiore e Mi minore; Re minore e Fa maggiore
    return (tonic - own + 5) % 12 - 5


def _approach(previous: int, target: int, count: int, scale: set, low: int, high: int) -> List[int]:
    """Le ultime 'count' note della quarta battuta: un passo alla volta nella scala verso la prima nota della battuta dopo
    (all'ottava piu' vicina a dove si e')."""
    near = min((target + 12 * k for k in range(-4, 5) if low <= target + 12 * k <= high),
               key=lambda p: (abs(p - previous), p), default=target)
    steps = [p for p in range(low, high + 1) if p % 12 in scale]
    side = -1 if previous < near else 1
    line = [p for p in (steps if side > 0 else steps[::-1]) if (p - near) * side > 0][:count]
    while len(line) < count:
        line.append(near)
    return line[::-1]


def _section_riff(material: Material, riff_chords: List[Chord], structure: Structure, section: Section, chords: List[Chord],
                  adaptation: str, key: str, low: int, high: int) -> Tuple[List[Note], List[_Segment]]:
    """Le note del riff in una sezione, dalla prima battuta alla nota tenuta che la chiude."""
    scale = scale_pcs(key)
    melody = [m for m in structure.heard_melody() if m.end > section.start and m.start < section.end]
    move = _into_key(material, key) if adaptation == ADAPTED else 0
    if move:
        material = replace(material, notes=[replace(n, pitch=n.pitch + move) for n in material.notes])
        riff_chords = [replace(c, root=(c.root + move) % 12) for c in riff_chords]
    segments = _segments(material, riff_chords, section, chords)
    if adaptation == FAITHFUL:
        _choose_shifts(segments, low, high)
        if chords is not structure.chords:
            # un accordo corretto a mano sposta solo il suo tratto: gli altri tengono l'ottava che avevano
            before = _segments(material, riff_chords, section, structure.chords)
            _choose_shifts(before, low, high)
            kept = {(s.chord.start, s.chord.duration, s.chord.root, s.base): s.shift for s in before}
            _choose_shifts(segments, low, high,
                           [kept.get((s.chord.start, s.chord.duration, s.chord.root, s.base)) for s in segments])
    pieces: List[List[Note]] = []
    for s in segments:
        if adaptation == ADAPTED:
            bar = int((s.chord.start - section.start + EPS) // BAR) % material.bars
            notes = _adapted_notes(s, riff_chords[bar], scale, low, high)
        else:
            notes = [replace(n, pitch=_in_range(n.pitch + s.shift, low, high)) for n in s.notes]
        pieces.append(_without_clashes(notes, s.chord, scale, melody, low, high, ordered=adaptation == ADAPTED))

    last_bar = section.end - BAR
    for i, notes in enumerate(pieces):                      # ogni quarta battuta cambia solo la coda
        bar = int((segments[i].chord.start - section.start + EPS) // BAR)
        a = section.start + bar * BAR
        if bar % 4 != 3 or a >= last_bar - EPS or segments[i].chord.end < a + BAR - EPS:
            continue
        following = next((p[0].pitch for p in pieces[i + 1:] if p), None)
        starts = sorted({n.start for n in notes if n.start >= a + 3.0 - EPS})[-2:]
        before = [n for n in notes if n.start < (starts[0] if starts else 0) - EPS]
        if following is None or not starts or not before:
            continue
        line = _approach(before[-1].pitch, following, len(starts), scale, low, high)
        tail = [Note(x, max(n.duration for n in notes if n.start == x), p, max(n.velocity for n in notes if n.start == x))
                for x, p in zip(starts, line)]
        tail = _without_clashes(tail, segments[i].chord, scale, melody, low, high)
        pieces[i] = [n for n in notes if n.start < starts[0] - EPS] + tail

    out = [n for notes in pieces for n in notes]
    middle = last_bar + BAR / 2                             # la chiusura: la prima meta', poi la fondamentale tenuta
    ending = next(s for s in segments if s.chord.start - EPS <= middle < s.chord.end - EPS)
    out = [n for n in out if n.start < middle - EPS]
    near = ending.base + ending.shift if adaptation == FAITHFUL else (out[-1].pitch if out else (low + high) // 2)
    root = min((p for p in range(low, high + 1) if p % 12 == ending.chord.root), key=lambda p: (abs(p - near), p))
    held = Note(middle, BAR / 2, root, min(127, 4 + round(sum(n.velocity for n in material.notes) / len(material.notes))))
    out += _without_clashes([held], ending.chord, scale, melody, low, high)
    return _one_after_another(out, section.end, middle), segments


def _in_range(pitch: int, low: int, high: int) -> int:
    while pitch < low:
        pitch += 12
    while pitch > high:
        pitch -= 12
    return pitch


def _one_after_another(notes: List[Note], end: float, middle: float) -> List[Note]:
    """Nessuna nota copre la stessa altezza che riparte, ne' la nota che chiude la sezione."""
    notes = sorted(notes, key=lambda n: (n.start, n.pitch))
    out = []
    for i, n in enumerate(notes):
        stop = min([end] + ([middle] if n.start < middle - EPS else [])
                   + [m.start for m in notes[i + 1:] if m.pitch == n.pitch and m.start > n.start + EPS])
        out.append(replace(n, duration=min(n.duration, stop - n.start)))
    return list({(round(n.start, 6), n.pitch): n for n in out}.values())


# ---------------------------------------------------------------- scrivere le tracce

def _bars_text(events, length: float) -> str:
    """Il testo degli eventi con le battute separate e la griglia in sedicesimi, due battute per riga; se una nota sta a cavallo
    di due battute, senza stanghette."""
    from .arrangement import events_to_text
    split = []
    for ev in events:                                       # una pausa a cavallo si scrive in due battute
        while ev.kind == "rest" and ev.start + ev.duration > (line := BAR * (int((ev.start + EPS) // BAR) + 1)) + EPS:
            split.append(replace(ev, duration=line - ev.start))
            ev = replace(ev, start=line, duration=ev.start + ev.duration - line)
        split.append(ev)
    events = split
    plain = events_to_text(events, 4)
    bars, state = [], {"shift": 0, "swing": None}
    for bar in range(int(round(length / BAR))):
        a = bar * BAR
        here = [replace(ev, start=ev.start - a) for ev in events if a - EPS <= ev.start < a + BAR - EPS]
        if not here or any(ev.start + ev.duration > BAR + EPS for ev in here):
            return plain
        text = re.sub(r"(?:^|(?<= ))16: ", "", events_to_text(here, 4, grid=0.25), count=1)
        sounding = [ev for ev in here if ev.kind not in ("rest", "control")]
        if sounding:                                        # anticipi e swing restano accesi da una battuta all'altra
            if state["shift"] and not sounding[0].shift:
                text = "shift=0 " + text
            if sounding[0].swing and sounding[0].swing == state["swing"]:
                text = re.sub(r"swing=\S+ ", "", text, count=1)
            state = {"shift": sounding[-1].shift or 0, "swing": sounding[-1].swing}
        bars.append(text if re.match(r"(shift=\S+ )?(\d+@|\d*r\b)", text) else "100@ " + text)
    text = "16: " + " | ".join(bars[:2]) + "".join(" |\n" + " | ".join(bars[i:i + 2]) for i in range(2, len(bars), 2)) + " |"

    def heard(body):
        return [(round(ev.start, 4), round(ev.duration, 4), ev.velocity, ev.letter, ev.octave, ev.name, ev.shift or 0, ev.swing,
                 ev.articulation, ev.value, str(ev.items)) for ev in parse_track_text(body, {}) if ev.kind != "rest"]
    return text if heard(text) == heard(plain) else plain


def _notes_text(notes: List[Note], start: float, end: float, monophonic: bool, swing=None) -> str:
    """Il testo ST delle note di una sezione, una battuta per riga."""
    onsets: Dict[float, List[Note]] = {}
    for n in notes:
        onsets.setdefault(round(n.start - start, 6), []).append(n)
    events = []
    times = sorted(onsets)
    for i, x in enumerate(times):
        group = sorted(onsets[x], key=lambda n: n.pitch)
        if monophonic:
            group = group[-1:]
        limit = times[i + 1] if i + 1 < len(times) else end - start
        # una voce sola: le note che risuonano su quella dopo finiscono dove comincia
        length = min(max(n.duration for n in group), limit - x)
        events.append(note_event(x, length, [n.pitch for n in group], max(n.velocity for n in group), swing=swing))
    return _bars_text(with_rests(events, end - start), end - start)


def note_event(start: float, duration: float, pitches: Sequence[int], velocity: int, **more):
    """L'evento di una nota o di piu' note insieme."""
    from st_language.notation import Event
    from .chords import midi_to_pitch
    items = [midi_to_pitch(p) for p in sorted(pitches)]
    if len(items) == 1:
        return Event(start=start, duration=duration, kind="note", letter=items[0][0], octave=items[0][1], velocity=velocity, **more)
    return Event(start=start, duration=duration, kind="block", velocity=velocity,
                 items=[{"kind": "note", "letter": a, "octave": o} for a, o in items], **more)


def with_rests(events, length: float) -> List:
    """Gli eventi, in fila, con le pause in mezzo e in fondo."""
    from st_language.notation import Event
    out, previous = [], 0.0
    for ev in events:
        if ev.start > previous + EPS:
            out.append(Event(start=previous, duration=ev.start - previous, kind="rest"))
        out.append(ev)
        previous = ev.start + ev.duration
    if length > previous + EPS:
        out.append(Event(start=previous, duration=length - previous, kind="rest"))
    return out


def replace_sections(project: Project, track: Track, parts: Sequence[Tuple[Section, List]]) -> None:
    """Al posto di quello che la traccia suona in queste sezioni, altri eventi (che partono da 0 all'inizio della sezione). Le
    automazioni che c'erano restano, alla nota piu' vicina; le altre sezioni non cambiano."""
    if not parts:
        return
    from .arrangement import events_to_text
    octave, meter = track.instrument.default_octave, project.meter()
    old = track.parsed_events(project.patterns, meter=meter)
    read: Dict[tuple, Tuple[List, float]] = {}

    def content(clip) -> Tuple[List, float]:
        """Gli eventi di un box, da 0 al suo inizio, e dove finisce nel brano."""
        key = clip.text, clip.start_beat
        if key not in read:
            own = parse_track_text(clip.text, project.patterns, default_octave=octave, meter=meter, instrument=track.instrument,
                                   origin_beat=clip.start_beat)
            read[key] = own, clip.start_beat + max((ev.start + ev.duration for ev in own), default=0.0)
        return read[key]

    if not track.clips:                                     # un testo senza box: si divide ai confini, e poi torna uno solo
        borders = sorted({x for section, _events in parts for x in (section.start, section.end)})
        pieces, start = [], 0.0
        for x in borders + [max([ev.start + ev.duration for ev in old] + borders)]:
            here = _cut([replace(ev, start=ev.start - start) for ev in old if start - EPS <= ev.start < x - EPS], x - start)
            if here and x > start + EPS:
                pieces.append(Clip("", events_to_text(_from_zero(here), octave), start))
            start = max(start, x)
    else:
        pieces = list(track.clips)
    for section, events in parts:
        a, b = section.start, section.end
        events = with_rests(events, b - a)
        controls = [replace(ev, start=ev.start - a) for ev in old
                    if ev.kind in ("control", "tempo_marker") and a - EPS <= ev.start < b - EPS]
        kept = []
        for clip in pieces:
            own, end = content(clip)
            if end <= a + EPS or clip.start_beat >= b - EPS:
                kept.append(clip)
                continue
            if clip.start_beat < a - EPS:                   # un box a cavallo del confine si divide
                left = a - clip.start_beat
                kept.append(Clip(clip.name, events_to_text(_cut([ev for ev in own if ev.start < left - EPS], left), octave),
                                 clip.start_beat))
            if end > b + EPS:
                right = b - clip.start_beat
                rest = [replace(ev, start=ev.start - right) for ev in own if ev.start >= right - EPS]
                if rest:
                    kept.append(Clip(clip.name, events_to_text(_from_zero(rest), octave), b))
            elif end > b - EPS:                             # le automazioni in fondo a un box che viene sostituito
                controls += [replace(ev, start=b - a) for ev in own if ev.kind == "control" and ev.start + clip.start_beat >= b - EPS]
        for ev in reversed(controls):
            if ev.start >= b - a - EPS:
                events.append(ev)
            else:
                place = max((i for i, other in enumerate(events) if other.start <= ev.start + EPS), default=0)
                events.insert(place, replace(ev, start=events[place].start))
        pieces = sorted(kept + [Clip(section.name, _bars_text(events, b - a), a)], key=lambda c: c.start_beat)
    track.text = flatten_clips_to_text(pieces, project.patterns, octave, meter=meter)
    if track.clips:
        track.clips = pieces


def _from_zero(events: List) -> List:
    """Con una pausa davanti, se il primo evento non comincia subito."""
    return with_rests(events[:1], events[0].start + events[0].duration) + events[1:] if events[0].start > EPS else events


def _cut(events: List, end: float) -> List:
    """Nessun evento va oltre 'end'."""
    return [replace(ev, duration=end - ev.start) if ev.kind != "control" and ev.start + ev.duration > end + EPS else ev for ev in events]


def _edit_section(project: Project, track: Track, a: float, b: float, change: Callable) -> None:
    """Riscrive gli eventi di una traccia fra a e b: change(evento, inizio assoluto) -> evento. I box che non cambiano
    restano com'erano, e il testo della traccia si rifa' dai box."""
    from .arrangement import events_to_text
    instrument, meter = track.instrument, project.meter()

    def rewritten(text: str, origin: float) -> str:
        events = parse_track_text(text, project.patterns, default_octave=instrument.default_octave, meter=meter,
                                  instrument=instrument, origin_beat=origin)
        new = [change(ev, origin + ev.start) if a - EPS <= origin + ev.start < b - EPS else ev for ev in events]
        return text if new == events else events_to_text(new, instrument.default_octave)

    if track.clips:
        for clip in track.clips:
            clip.text = rewritten(clip.text, clip.start_beat)
        track.text = flatten_clips_to_text(track.clips, project.patterns, instrument.default_octave, meter=meter)
    else:
        track.text = rewritten(track.text, 0.0)


def _silence(project: Project, track: Track, section: Section) -> None:
    def rest(ev, _at):
        if ev.kind in ("note", "chord", "block", "slide"):
            return type(ev)(start=ev.start, duration=ev.duration, kind="rest", voice=ev.voice)
        return ev
    for clip in track.clips:                                # un box tutto dentro la sezione: battute di pausa, facili da leggere
        events = parse_track_text(clip.text, project.patterns, default_octave=track.instrument.default_octave,
                                  meter=project.meter(), instrument=track.instrument, origin_beat=clip.start_beat)
        end = max((ev.start + ev.duration for ev in events), default=0.0)
        bars = end / BAR
        if (section.start - EPS <= clip.start_beat and clip.start_beat + end <= section.end + EPS and bars >= 1
                and abs(bars - round(bars)) < EPS and not any(ev.kind in ("control", "tempo_marker") for ev in events)):
            clip.text = "16: " + " | ".join(["16r"] * int(round(bars))) + " |"
    _edit_section(project, track, section.start, section.end, rest)


def _leave_third(project: Project, track: Track, spans: List[Chord]) -> None:
    """Nei tratti 'spans' l'accompagnamento lascia la terza: restano fondamentale e quinta."""
    from .chords import midi_to_pitch
    instrument = track.instrument

    def change(ev, at):
        chord = next((c for c in spans if c.start - EPS <= at < c.end - EPS), None)
        pitches = event_notes(ev, instrument) if chord and not ev.grace else []
        third = (chord.root + chord.third) % 12 if chord and chord.third is not None else None
        if not any(p % 12 == third for p in pitches):
            return ev
        left = [p for p in pitches if p % 12 != third]
        if not left:
            pair = {chord.root, (chord.root + 7) % 12}
            left = [min((p for p in range(pitches[0] - 6, pitches[0] + 7) if p % 12 in pair), key=lambda p: (abs(p - pitches[0]), p))]
        items = [midi_to_pitch(p) for p in sorted(set(left))]
        plain = {"symbol": None, "voicing": None, "bass": None, "items": None, "letter": None, "octave": None,
                 "slide_points": None, "slide_segment_durations": None}
        if len(items) == 1:
            plain.update(kind="note", letter=items[0][0], octave=items[0][1])
        else:
            plain.update(kind="block", items=[{"kind": "note", "letter": x, "octave": o} for x, o in items])
        return replace(ev, **plain)

    for a, b in {(c.start, c.end) for c in spans}:
        _edit_section(project, track, a, b, change)


def _level(project: Project, track: Track, a: float, b: float) -> Optional[float]:
    """Quanto si sente la traccia fra a e b (dB), stimato dalle sue note (core.stima_volumi). None se non si puo' dire."""
    from .arrangement import events_to_text
    from .stima_volumi import _track_level
    if track.synth or track.is_audio:
        return None
    events = [replace(ev, start=ev.start - a) for ev in track.parsed_events(project.patterns, meter=project.meter())
              if a - EPS <= ev.start < b - EPS and ev.kind in ("note", "chord", "block", "slide")]
    if not events:
        return None
    octave = track.instrument.default_octave
    piece = Track(track.name, track.instrument_name, events_to_text(events, octave), instrument_def=track.instrument_def)
    level = _track_level(project, piece)
    return None if level is None else level + SLOPE_DB * math.log10(max(1, track.volume) / 100.0)


def _melody_level(project, structure, section, strict=False) -> Optional[float]:
    """Il livello della melodia nella sezione; dove tace, quello che ha nel primo ritornello (o nel brano)."""
    spans = [(section.start, section.end)]
    if not strict:
        spans += [(s.start, s.end) for s in structure.sections if s.kind == "chorus"]
        spans.append((0.0, structure.sections[-1].end))
    for a, b in spans:
        levels = [_level(project, t, a, b) for t in project.tracks if structure.roles.get(t.name) == "melody"]
        levels = [x for x in levels if x is not None]
        if levels:
            return max(levels)
    return None


def _has_volume(project, track) -> bool:
    """La traccia ha gia' un suo volume scritto (vol=): non lo si tocca."""
    return any(ev.kind == "control" and ev.name == "vol" for ev in track.parsed_events(project.patterns, meter=project.meter()))


def _lower(track: Track, project: Project, section: Section, gain_db: float) -> None:
    """Abbassa i box della traccia nella sezione con vol=, e poi rimette il volume (100: quello della traccia)."""
    value = max(1, round(100 * 10 ** (gain_db / CONTROL_SLOPE_DB)))
    for clip in track.clips:
        if section.start - EPS <= clip.start_beat < section.end - EPS:
            body = clip.text.rstrip()
            clip.text = f"vol={value} {body}" + ("\n" if "//" in body.splitlines()[-1] else " ") + "vol=100"
    track.text = flatten_clips_to_text(track.clips, project.patterns, track.instrument.default_octave, meter=project.meter())


def crowding(structure: Structure, name: str, riff: List[Note]) -> Tuple[float, float]:
    """(attacchi per battuta, parte delle note del riff a ridosso di una nota che sta suonando) di un accompagnamento. Si
    misura col riff su tutto il brano, nelle battute in cui la parte suona: e' il carattere della parte, non della sezione."""
    own = structure.notes[name]
    by_bar: Dict[int, List[Note]] = {}
    for n in own:
        for bar in range(int((n.start + EPS) // BAR), int((n.end - EPS) // BAR) + 1):
            by_bar.setdefault(bar, []).append(n)
    bars = {int((n.start + EPS) // BAR) for n in own}
    attacks = len({round(n.start, 3) for n in own}) / max(1, len(bars))
    heard = [r for r in riff if int((r.start + EPS) // BAR) in bars]
    near = sum(any(_overlap(n, r.start, r.end) > EPS and abs(n.pitch - r.pitch) <= NEAR_SEMITONES
                   for n in by_bar.get(int((r.start + EPS) // BAR), ())) for r in heard)
    return attacks, near / max(1, len(heard))


def crowded_parts(structure: Structure, riff: List[Note]) -> List[str]:
    """Gli accompagnamenti fitti alla stessa altezza del riff. 'riff': su tutto il brano."""
    out = []
    for name, role in structure.roles.items():
        if role == "comp":
            attacks, near = crowding(structure, name, riff)
            if attacks >= DENSE_ATTACKS - EPS and near >= NEAR_SHARE - EPS:
                out.append(name)
    return out


@dataclass
class Trial:
    """Il risultato di una prova: il progetto nuovo e quello che e' successo alle altre parti."""
    project: Project
    sections: List[int]
    silenced: Dict[int, List[str]]
    notes: Dict[int, List[Note]] = field(default_factory=dict)      # quelle del riff o della melodia, per sezione
    hits: Dict[int, List[Hit]] = field(default_factory=dict)        # i colpi del ritmo, per sezione


def corrected_chords(structure: Structure, corrections: Dict[float, Chord]) -> List[Chord]:
    """Gli accordi del brano con quelli corretti a mano, che valgono piu' di tutto."""
    if not corrections:
        return structure.chords
    return [replace(corrections[c.start], start=c.start, duration=c.duration, corrected=True) if c.start in corrections else c
            for c in structure.chords]


def make_trial(project: Project, material: Material, options: Optional[Options] = None,
               structure: Optional[Structure] = None) -> Trial:
    """Applica il materiale al brano. 'project' non cambia."""
    options = options or Options()
    if material.problem:
        raise TrialError(material.problem)
    structure = structure or read_structure(project, options.key)
    chosen = structure.proposed_sections(material.kind) if options.sections is None else sorted(set(options.sections))
    if material.kind == RHYTHM:                            # non cambia le note: gli accordi non servono
        from .song_trial_rhythm import rhythm_trial
        return rhythm_trial(project, material, structure, chosen)
    if not structure.chords_found and not options.chords:
        raise TrialError(tr("Non riconosco gli accordi del brano: scegli la traccia da cui leggerli, o scrivili a mano."))
    instrument = options.instrument or material.instrument
    if material.kind == MELODY:
        if not chosen:
            raise TrialError(tr("Scegli almeno una sezione in cui suonare."))
        from .song_trial_melody import melody_trial
        return melody_trial(project, material, structure, chosen, options.adaptation, instrument, corrected_chords(structure, options.chords))
    low, high = instrument.range_low, max(instrument.range_high, instrument.range_low + 12)
    chords = corrected_chords(structure, options.chords)
    riff_chords = _riff_chords(material)
    new = copy.deepcopy(project)
    riff, plain, silenced = {}, {}, {}
    args = (options.adaptation, structure.key, low, high)
    everywhere = [n for s in structure.sections
                  for n in _section_riff(material, riff_chords, structure, s, structure.chords, *args)[0]]
    crowded = crowded_parts(structure, everywhere)
    for i in chosen:
        section = structure.sections[i]
        riff[i], segments = _section_riff(material, riff_chords, structure, section, chords, *args)
        # chi tace e i volumi si decidono sugli accordi del brano: correggerne uno cambia solo le sue battute
        plain[i] = riff[i] if chords is structure.chords else \
            _section_riff(material, riff_chords, structure, section, structure.chords, *args)[0]
        playing = [name for name, own in structure.notes.items() if name in structure.roles
                   and any(_overlap(n, section.start, section.end) > 0 for n in own)]
        silenced[i] = [name for name, role in structure.roles.items()       # dove la parte fa da melodia, resta
                       if (role == "horn" or name in crowded) and structure.fillers.get(i) != name
                       and name in playing]
        if len([n for n in playing if structure.roles[n] != "bass"]) == len(silenced[i]):
            silenced[i] = []                               # da solo il riff non basta: la parte resta
        different = [s.chord for s in segments if s.chord.third is not None
                     and any(n.start >= s.chord.start - EPS and n.start < s.chord.end - EPS
                             and (n.pitch - s.chord.root) % 12 == 7 - s.chord.third for n in riff[i])]
        filler = structure.fillers.get(i)
        for track in new.tracks:
            if track.name in silenced[i]:
                _silence(new, track, section)
            elif structure.roles.get(track.name) == "comp" and track.name != filler and different:
                _leave_third(new, track, different)
    add_track(new, structure, "Riff", instrument, riff, plain, chosen, _melody_level(new, structure, chorus_or_first(structure, chosen)),
              RIFF_BELOW_DB)
    for i in chosen:
        section = structure.sections[i]
        reference = _melody_level(project, structure, section)
        for track in new.tracks:
            if (reference is None or structure.roles.get(track.name) != "comp" or track.name == structure.fillers.get(i)
                    or track.name in silenced[i] or not track.clips or _has_volume(project, project.get_track(track.name))):
                continue
            level = _level(project, project.get_track(track.name), section.start, section.end)
            if level is not None and level > reference - COMP_BELOW_DB + 0.5:
                _lower(track, new, section, reference - COMP_BELOW_DB - level)
    return Trial(new, chosen, silenced, riff)


def chorus_or_first(structure: Structure, chosen: Sequence[int]) -> Section:
    return next((s for s in structure.sections if s.kind == "chorus"), structure.sections[chosen[0] if chosen else 0])


def add_track(new: Project, structure: Structure, name: str, instrument: InstrumentProfile, notes: Dict[int, List[Note]],
              plain: Dict[int, List[Note]], chosen: Sequence[int], reference: Optional[float], below_db: float) -> None:
    """La traccia nuova con un box per sezione. Il volume la porta 'below_db' sotto 'reference', e si decide sulle note 'plain'."""
    if not chosen:
        return
    base, k = name, 2
    while new.find_track(name) is not None:
        name, k = f"{base} {k}", k + 1
    from .instruments import all_instruments
    known = new.instruments.get(instrument.name) or all_instruments().get(instrument.name)
    if known is None or known != instrument:                # lo strumento di un altro file viaggia col brano
        if known is not None:
            instrument = replace(instrument, name=_free_name(instrument.name, new))
        new.instruments[instrument.name] = instrument
    swing = song_swing(new)
    track = new.add_track(name, instrument.name)
    track.instrument_def = new.instruments.get(instrument.name)
    track.solo = any(t.solo for t in new.tracks)           # con una traccia in Solo, quella nuova non si sentirebbe

    def write(parts):
        track.clips = [Clip(s.name, _notes_text(parts[i], s.start, s.end, not instrument.polyphonic, swing), s.start)
                       for i, s in ((i, structure.sections[i]) for i in chosen)]
        track.text = flatten_clips_to_text(track.clips, new.patterns, instrument.default_octave, meter=new.meter())

    write(plain)
    levels = [x for x in (_level(new, track, structure.sections[i].start, structure.sections[i].end) for i in chosen) if x is not None]
    if reference is not None and levels:
        gain = reference - below_db - max(levels)
        track.volume = int(round(max(MIN_VOLUME, min(MAX_VOLUME, 100 * 10 ** (gain / SLOPE_DB)))))
    write(notes)


def _free_name(name: str, project: Project) -> str:
    k = 2
    while f"{name}_{k}" in project.instruments:
        k += 1
    return f"{name}_{k}"


def apply_material(project: Project, material: Material, options: Optional[Options] = None,
                   structure: Optional[Structure] = None) -> Project:
    """Il brano nuovo con il materiale applicato, lo stesso che si ascolta e che si apre con «Usa questa»."""
    return make_trial(project, material, options, structure).project


# ---------------------------------------------------------------- il pezzo da ascoltare

def excerpt(project: Project, a: float, b: float) -> Optional[Project]:
    """Solo le battute fra a e b, per calcolarne l'audio in fretta. None se non si puo' tagliare senza cambiare il suono (tracce
    audio, tempo che varia): allora si calcola il brano intero e se ne prende il pezzo."""
    from .arrangement import events_to_text
    if project.tempo_changes or project.key_changes or any(t.is_audio for t in project.audible_tracks()):
        return None
    new = copy.copy(project)
    new.tracks = []
    for track in project.audible_tracks():
        events, controls = [], {}
        for ev in track.parsed_events(project.patterns, meter=project.meter()):
            if ev.kind == "tempo_marker":
                return None
            if ev.start < a - EPS:
                if ev.kind == "control":
                    if ev.start + ev.duration > a + EPS:
                        return None                         # una rampa a cavallo del taglio
                    controls[ev.name] = replace(ev, start=0.0, duration=0.0, start_value=None, curve=None)
                elif ev.kind != "rest" and ev.start + ev.duration > a + EPS:
                    events.append(replace(ev, start=0.0, duration=ev.start + ev.duration - a))
            elif ev.start < b - EPS:
                events.append(replace(ev, start=ev.start - a))
        part = copy.copy(track)
        part.clips, part.solo = [], False
        try:
            part.text = events_to_text(list(controls.values()) + events, track.instrument.default_octave) if events else ""
        except ValueError:
            return None
        new.tracks.append(part)
    return new


class LoopRenderer:
    """L'audio delle battute da ripetere. Le parti che la prova non cambia si calcolano una volta sola, e quello che si e' gia'
    sentito e' pronto subito."""

    KEPT = 24

    def __init__(self):
        self._done: Dict[tuple, tuple] = {}
        self._parts: Dict[tuple, tuple] = {}

    @staticmethod
    def _track_key(track: Track) -> tuple:
        return track.name, track.text, track.volume, track.instrument_name

    def _remember(self, where: Dict, key, value, most: int):
        where[key] = value
        while len(where) > most:
            where.pop(next(iter(where)))
        return value

    def cached(self, project: Project, a: float, b: float):
        return self._done.get(self._key(project, a, b))

    def _key(self, project, a, b) -> tuple:
        patterns = tuple((p.name, tuple(p.tokens)) for p in project.patterns.values())
        return (a, b, project.name, project.tempo_bpm, patterns) + tuple(self._track_key(t) for t in project.audible_tracks())

    def render(self, project: Project, original: Project, a: float, b: float, stop_check=None):
        """(campioni int16 stereo, frequenza) delle battute fra a e b, pronti da ripetere: la coda dell'ultima nota (il
        riverbero) si sente all'inizio del giro dopo."""
        import numpy as np
        from .playback import _float_to_pcm16, render_project_mix
        from .tempo_map import seconds_for_beats, song_tempo_beat_map_heard
        key = self._key(project, a, b)
        if key in self._done:
            return self._done[key]
        piece = excerpt(project, a, b)
        if piece is None:
            tempo_map = song_tempo_beat_map_heard(project)
            samples, rate = render_project_mix(project, stop_check=stop_check, allow_empty=True)
            start = int(round(seconds_for_beats(tempo_map, a) * rate))
            frames = int(round(seconds_for_beats(tempo_map, b) * rate)) - start
            samples, tail = samples[start:start + frames], samples[:0]
        else:
            samples, rate = self._mixed(piece, excerpt(original, a, b), (a, b, project.name), stop_check)
            frames = int(round((b - a) * 60.0 / project.tempo_bpm * rate))
            samples, tail = samples[:frames], samples[frames:2 * frames]
        loop = np.zeros((frames, 2), dtype=np.float32)
        loop[:len(samples)] = samples
        loop[:len(tail)] += tail
        pcm = np.ascontiguousarray(_float_to_pcm16(loop)).reshape(-1, 2)
        return self._remember(self._done, key, (pcm, rate), self.KEPT)

    def _mixed(self, piece: Project, original: Optional[Project], where: tuple, stop_check):
        """Le parti uguali all'originale e quelle cambiate, calcolate a parte e sommate; poi la catena del master."""
        import numpy as np
        from .effect_render import apply_master, master_chain
        from .playback import render_project_mix
        before = {self._track_key(t) for t in original.tracks} if original else set()
        groups = [[t for t in piece.tracks if self._track_key(t) in before], [t for t in piece.tracks if self._track_key(t) not in before]]
        parts = []
        for tracks in groups:
            if not any(t.text.strip() for t in tracks):
                continue
            key = where + tuple(self._track_key(t) for t in tracks)
            if key not in self._parts:
                self._remember(self._parts, key, render_project_mix(piece, tracks=tracks, master=False, stop_check=stop_check), 6)
            parts.append(self._parts[key])
        if not parts:
            return render_project_mix(piece, tracks=[], master=False, allow_empty=True)
        rate = parts[0][1]
        mixed = np.zeros((max(len(x) for x, _rate in parts), 2), dtype=np.float32)
        for samples, _rate in parts:
            mixed[:len(samples)] += samples
        return apply_master(mixed, rate, master_chain(piece), piece.tempo_bpm), rate

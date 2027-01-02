"""
«Prova sul brano», il ritmo: la batteria del materiale al posto di quella del brano, col basso sui colpi di cassa e rullante e gli
accordi sul rullante (core.song_trial).

Nessun colpo e' fisso nel codice: vengono tutti dal materiale, tranne il passaggio di fine sezione, che e' quello del brano se ne ha
uno. Dal brano vengono anche la forza media di ogni sezione e le piccole variazioni di forza e di tempo del suo batterista. Basso e
accordi tengono le note che avevano in quella battuta. Non si toccano la melodia, chi in quella sezione la suona, i fiati e i
tappeti di accordi tenuti.
"""

import copy
import statistics
from dataclasses import replace
from typing import Dict, List, Optional, Sequence, Tuple

from .model import Project, Track
from .song_trial import (
    BAR, EPS, Chord, Hit, Material, Note, Section, Structure, Trial, _free_name, _overlap, hits_of_events, note_event,
    replace_sections, song_swing,
)

LOW = ("kick", "kick2")
BACK = ("snare", "snare2", "rimshot", "side_stick", "clap")
LOW_HAND = ("floor", "conga_low", "bongo_low", "timbale_low", "tom2")          # chi fa da cassa e da rullante, in un ritmo che
BACK_HAND = ("conga_open", "bongo_hi", "timbale_hi", "tom1", "tom_hi", "cowbell", "tambourine", "claves",     # non li ha
             "woodblock_hi")
TOMS = ("tom_hi", "tom1", "tom_lowmid", "tom2", "tom_highfloor", "floor")
CYMBALS = ("crash", "crash2", "china", "splash")
SOFT_NAMES = ("rimshot", "side_stick")
VERSE_LEVEL = 0.9                 # nelle strofe i colpi non superano questa parte della forza delle altre sezioni
GAIN_LOW, GAIN_HIGH = 0.7, 1.3    # di quanto si porta al massimo la forza del materiale verso quella del brano
MOST_VARIATION = 8                # le variazioni di forza prese dal brano
EVEN = 8                          # una parte con le note tutte forti uguali (entro questo scarto) non ha accenti
PAD_BEATS = 3.5                   # note lunghe cosi' sono un tappeto
PAD_PROGRAMS = tuple(range(16, 24)) + tuple(range(40, 55)) + tuple(range(88, 96))     # organi, archi e cori, sintetizzatori tenuti


def hits_of_notes(notes: Sequence[Note]) -> List[Hit]:
    """Un ritmo da una parte con delle note: se ne prendono solo gli attacchi e la forza. I colpi forti vanno alla cassa sui tempi
    1 e 3 e al rullante su 2 e 4 (un anticipo vale per il tempo che anticipa), gli altri al charleston."""
    strength: Dict[float, int] = {}
    for n in notes:
        x = round(n.start, 4)
        strength[x] = max(strength.get(x, 0), n.velocity)
    if not strength:
        return []
    low, high = min(strength.values()), max(strength.values())
    if high - low >= EVEN:
        strong = {x for x, v in strength.items() if v >= (low + high) / 2}
    else:                                                  # senza accenti scritti: quelli sui tempi, o tutti
        strong = {x for x in strength if abs(x - round(x)) < EPS} or set(strength)
    out = []
    for x in sorted(strength):
        beat = int(x + 0.25 + EPS) % 4
        out.append(Hit(x, ("kick" if beat % 2 == 0 else "snare") if x in strong else "hihat", strength[x]))
    return out


def _bar(x: float) -> int:
    return int((x + EPS) // BAR)


class _Groove:
    """Il materiale, battuta per battuta, con i colpi che guidano il basso e gli accordi."""

    def __init__(self, material: Material):
        self.bars = [[replace(h, start=h.start - k * BAR) for h in material.hits if _bar(h.start) == k] for k in range(material.bars)]
        names = {h.name for h in material.hits}
        self.low = {n for n in LOW if n in names} or {n for n in LOW_HAND if n in names}
        self.back = {n for n in BACK if n in names} or {n for n in BACK_HAND if n in names} - self.low
        main = [h.velocity for h in material.hits if h.name in self.low | self.back] or [h.velocity for h in material.hits]
        self.level = sum(main) / len(main)
        self.has_shifts = any(h.shift for h in material.hits)

    def times(self, k: int, names) -> Dict[float, int]:
        """Gli attacchi di questi suoni nella battuta k, con la loro forza."""
        out: Dict[float, int] = {}
        for h in self.bars[k % len(self.bars)]:
            if h.name in names:
                out[h.start] = max(out.get(h.start, 0), h.velocity)
        return out

    def own_fill(self) -> bool:
        """L'ultima battuta del materiale e' gia' un passaggio."""
        return len(self.bars) > 1 and _fill_start(self.bars[-1], self.bars[-2]) is not None

    def made_fill(self, bar: List[Hit]) -> List[Hit]:
        """Un passaggio per un brano che non ne ha: l'ultimo quarto col disegno del quarto piu' fitto del materiale, sul suo
        rullante e in crescendo."""
        beats = [sorted({h.start - b for h in hits if b - EPS <= h.start < b + 1 - EPS}) for hits in self.bars for b in range(4)]
        steps = max(beats, key=len)
        sounds = sorted(self.back or self.low or {h.name for hits in self.bars for h in hits})
        if len(steps) < 2 or not sounds:
            return bar
        used = [h.name for hits in self.bars for h in hits if h.name in sounds]
        sound = max(sounds, key=used.count)
        top = max(h.velocity for hits in self.bars for h in hits if h.name == sound)
        return [h for h in bar if h.start < 3 - EPS] + [
            Hit(3 + x, sound, round(top * (0.8 + 0.2 * (i + 1) / len(steps)))) for i, x in enumerate(steps)]


def _fill_start(bar: List[Hit], before: List[Hit]) -> Optional[float]:
    """Da dove comincia il passaggio, se questa battuta ne ha uno: negli ultimi due quarti almeno tre colpi di rullante o di tom che
    la battuta prima non aveva, o due se ci sono i tom."""
    usual = {(round(h.start, 3), h.name) for h in before}
    new = [h for h in bar if (round(h.start, 3), h.name) not in usual and h.start >= 2 - EPS and h.name in BACK + TOMS]
    if len(new) >= 3 or (len(new) >= 2 and any(h.name in TOMS for h in new)):
        return 0.5 * int((min(h.start for h in new) + EPS) / 0.5)
    return None


class _Drummer:
    """Quello che si prende dal batterista del brano: forza, piccole variazioni, passaggi, piatti."""

    def __init__(self, project: Project, structure: Structure):
        self.tracks = [t for t in project.tracks if structure.roles.get(t.name) == "drums"]
        self.hits = {t.name: hits_of_events(t.parsed_events(project.patterns, meter=project.meter())) for t in self.tracks}
        self.main = max(self.tracks, key=lambda t: sum(1 + (h.name in LOW + BACK) for h in self.hits[t.name]), default=None)
        hits = self.hits[self.main.name] if self.main else []
        self.bars: Dict[int, List[Hit]] = {}
        for h in hits:
            b = _bar(h.start)
            self.bars.setdefault(b, []).append(replace(h, start=h.start - b * BAR))
        self.shifts = {}
        for names in (LOW, BACK):
            own = [h.shift for h in hits if h.name in names]
            self.shifts[names] = int(statistics.median(own)) if own else 0
        # quanto ogni colpo si scosta dalla media di quelli uguali (stesso posto, stessi suoni): e' la mano di chi suona
        onsets: Dict[tuple, List[Tuple[int, float, int]]] = {}
        for b, own in self.bars.items():
            together: Dict[float, List[Hit]] = {}
            for h in own:
                together.setdefault(round(h.start, 3), []).append(h)
            for x, group in together.items():
                onsets.setdefault((x, tuple(sorted(h.name for h in group))), []).append((b, x, group[0].velocity))
        self.variations: Dict[int, List[Tuple[float, int]]] = {}
        for same in onsets.values():
            mean = sum(v for _b, _x, v in same) / len(same)
            for b, x, v in same:
                self.variations.setdefault(b, []).append((x, max(-MOST_VARIATION, min(MOST_VARIATION, round(v - mean)))))
        self._varied = [self.variations[b] for b in sorted(self.variations)]

    def strength(self, section: Optional[Section] = None) -> Optional[float]:
        """La forza media di cassa e rullante in una sezione (o in tutto il brano)."""
        first, last = (_bar(section.start), _bar(section.end)) if section else (0, 1 << 30)
        own = [h.velocity for b, hits in self.bars.items() if first <= b < last for h in hits if h.name in LOW + BACK]
        return sum(own) / len(own) if own else None

    def variation(self, bar: int, x: float) -> int:
        """Lo scostamento del colpo del brano piu' vicino; dove il brano non ha batteria, quello di un'altra sua battuta."""
        here = self.variations.get(bar) or (self._varied[bar % len(self._varied)] if self._varied else [])
        return min(here, key=lambda item: (abs(item[0] - x), item[0]))[1] if here else 0

    def shift(self, names: Sequence[str]) -> int:
        return next((s for group, s in self.shifts.items() if s and any(n in group for n in names)), 0)

    def has(self, section: Section, names) -> bool:
        return any(h.name in names for b in range(_bar(section.start), _bar(section.end)) for h in self.bars.get(b, ()))


def _lighter(hits: List[Hit]) -> List[Hit]:
    """La strofa: senza battimani e piatti, charleston chiuso e solo sugli ottavi (le terzine restano)."""
    out = []
    for h in hits:
        if h.name in CYMBALS or h.name == "clap" and any(o.name in BACK and o.name != "clap" and o.start == h.start for o in hits):
            continue
        if h.name in ("hihat_open", "hihat"):
            sixteenth = abs(h.start * 4 - round(h.start * 4)) < EPS and round(h.start * 4) % 2 == 1
            if sixteenth and any(o.name == h.name and abs(o.start - h.start) < 0.25 + EPS and o.start != h.start for o in hits):
                continue
            h = replace(h, name="hihat")
        out.append(h)
    return out


def _section_hits(groove: _Groove, drummer: _Drummer, section: Section, closing: Optional[int], is_last: bool,
                  loudest: Optional[float]) -> List[Hit]:
    """I colpi della sezione, da 0 al suo inizio. La battuta 'closing' (l'ultima del brano, ferma) tiene quella che c'era."""
    first = _bar(section.start)
    target = drummer.strength(section) or loudest or groove.level
    if section.kind == "verse":
        target = min(target, VERSE_LEVEL * (loudest or groove.level))
    gain = max(GAIN_LOW, min(GAIN_HIGH, target / groove.level))
    soft = next((n for n in SOFT_NAMES if section.kind == "verse" and drummer.has(section, (n,))
                 and not drummer.has(section, ("snare", "snare2"))), None)
    out: List[Hit] = []
    for k in range(section.bars):
        bar = first + k
        old = drummer.bars.get(bar, [])
        if bar == closing:
            out += [replace(h, start=k * BAR + h.start) for h in old] or \
                [Hit(k * BAR, name, round(target)) for name in sorted(groove.low or groove.back)[:1]]
            continue
        last = k == section.bars - 1 and not is_last and section.bars > 1
        hits = list(groove.bars[-1 if last and groove.own_fill() else k % len(groove.bars)])
        if section.kind == "verse":
            hits = _lighter(hits)
            if soft:
                hits = [replace(h, name=soft) if h.name in ("snare", "snare2") else h for h in hits]
        taken: List[Hit] = []
        if last and not groove.own_fill():
            start = _fill_start(old, drummer.bars.get(bar - 1, []))
            if start is not None:                          # il passaggio del brano, com'era
                hits, taken = [h for h in hits if h.start < start - EPS], [h for h in old if h.start >= start - EPS]
            else:
                hits = groove.made_fill(hits)
        if k == 0:
            crash = next((h.name for h in old if h.name in CYMBALS and h.start < 1), None)
            if crash and hits and not any(h.name in CYMBALS for h in hits):
                hits = [h for h in hits if h.start != hits[0].start or h.name not in ("hihat", "hihat_open")] + \
                    [Hit(hits[0].start, crash, hits[0].velocity)]
        onsets: Dict[float, List[Hit]] = {}
        for h in hits:
            onsets.setdefault(h.start, []).append(h)
        for x, group in sorted(onsets.items()):
            velocity = max(1, min(127, round(max(h.velocity for h in group) * gain) + drummer.variation(bar, x)))
            shift = next((h.shift for h in group if h.shift), 0) if groove.has_shifts else drummer.shift([h.name for h in group])
            out += [Hit(k * BAR + x, h.name, velocity, shift) for h in group]
        out += [replace(h, start=k * BAR + h.start) for h in taken]
    return sorted(out, key=lambda h: h.start)


def _drum_events(hits: List[Hit], length: float, swing) -> List:
    from st_language.notation import Event
    onsets: Dict[float, List[Hit]] = {}
    for h in hits:
        onsets.setdefault(round(h.start, 6), []).append(h)
    times, out = sorted(onsets), []
    for x, following in zip(times, times[1:] + [length]):
        group = onsets[x]
        names = list(dict.fromkeys(h.name for h in group))
        gap = following - x
        if gap >= 0.5 - EPS:                               # una figura corta e una pausa, nella griglia in cui sta il colpo
            gap = 0.25 if abs(x * 4 - round(x * 4)) < 1e-4 else next(
                (1 / d for d in (3, 6, 8, 12) if abs(x * d - round(x * d)) < 1e-3), gap)
        common = dict(start=x, duration=min(gap, following - x), velocity=max(h.velocity for h in group),
                      shift=next((h.shift for h in group if h.shift), None), swing=swing)
        if len(names) == 1:
            out.append(Event(kind="percussion", name=names[0], **common))
        else:
            out.append(Event(kind="block", items=[{"kind": "percussion", "name": n, "mult": 1} for n in names], **common))
    return out


# ---------------------------------------------------------------- basso e accordi

def plays_melody(notes: Sequence[Note]) -> bool:
    """Una linea a note singole, acuta, di durate diverse e per lo piu' a gradi vicini: in questa sezione e' una melodia."""
    line = sorted(notes, key=lambda n: n.start)
    if len(line) < 4 or len({round(n.start, 3) for n in line}) < len(line) or len({round(n.duration, 3) for n in line}) == 1:
        return False
    steps = [abs(b.pitch - a.pitch) for a, b in zip(line, line[1:])]
    return sum(n.pitch for n in line) / len(line) >= 60 and sum(0 < s <= 2 for s in steps) >= 0.3 * len(steps)


def _is_pad(track: Track, notes: Sequence[Note]) -> bool:
    length = statistics.median(n.duration for n in notes)
    return length >= (1.5 if track.instrument.gm_program in PAD_PROGRAMS else PAD_BEATS) - EPS


def _pitches(own: List[Note], chord: Chord, a: float, b: float, single: bool) -> List[int]:
    """Le note che la parte aveva fra a e b (in quel momento, e sotto quell'accordo); un arpeggio diventa il suo accordo."""
    under = [n for n in own if _overlap(n, chord.start, chord.end) > EPS] or own
    if single:
        def weight(n):
            return _overlap(n, a, b) * (2 if n.pitch % 12 in chord.pcs else 1), -abs(n.start - a), -n.pitch
        return [max(under, key=weight).pitch]
    onsets: Dict[float, List[Note]] = {}
    for n in under:
        onsets.setdefault(round(n.start, 3), []).append(n)
    blocks = [group for group in onsets.values() if len(group) > 1]
    if len(blocks) * 2 >= len(onsets):
        best = max(blocks, key=lambda g: (_overlap(g[0], a, b), -abs(g[0].start - a), g[0].start))
        return sorted({n.pitch for n in best})
    heard: Dict[int, float] = {}
    for n in under:
        heard[n.pitch] = heard.get(n.pitch, 0.0) + n.duration
    inside = [p for p in heard if p % 12 in chord.pcs]
    return sorted(inside if len({p % 12 for p in inside}) > 1 else heard)[:5]


def _beside_melody(pitches: List[int], a: float, b: float, melody: Sequence[Note], chord: Chord, bass: bool) -> Tuple[List[int], float]:
    """Spostando gli attacchi, una nota della parte puo' trovarsi a un semitono da una che pesa della melodia o dei fiati (o il
    basso a un tritono). In un accordo la si lascia; se la melodia entra dopo, la parte finisce prima; altrimenti suona la nota
    dell'accordo piu' vicina che non urta. Ritorna le altezze e la fine."""
    def wrong(p, m):
        return abs(p - m.pitch) == 1 or bass and (m.pitch - p) % 12 == 6
    together = [m for m in melody if m.start < b - EPS and m.end > a + EPS]
    for m in together:
        bad = [p for p in pitches if wrong(p, m)]
        if bad and len(pitches) - len(bad) >= 2:
            pitches = [p for p in pitches if p not in bad]
        elif bad and m.start >= a + 0.25 - EPS:
            b = min(b, m.start)
        elif bad:
            others = [q for p in bad for q in range(p - 7, p + 8) if q % 12 in chord.pcs and not any(wrong(q, n) for n in together)]
            if others:
                pitches = sorted(set(pitches) - set(bad) | {min(others, key=lambda q: (min(abs(q - p) for p in bad), q))})
    return pitches, b


def _follow(project: Project, track: Track, structure: Structure, section: Section, groove: _Groove, names,
            closing: Optional[int], swing) -> Optional[List]:
    """Gli eventi della parte sui colpi del ritmo, con le note che aveva. Dove taceva continua a tacere."""
    notes = structure.notes[track.name]
    own = [n for n in notes if section.start - EPS <= n.start < section.end - EPS]
    if not own:
        return None
    old = [ev for ev in track.parsed_events(project.patterns, meter=project.meter())
           if section.start - EPS <= ev.start < section.end - EPS and ev.kind in ("note", "chord", "block", "slide") and not ev.grace]
    single = structure.roles[track.name] == "bass" or not track.instrument.polyphonic
    usual = statistics.median(n.duration for n in own)
    velocity = sum(n.velocity for n in own) / len(own)
    shift = int(statistics.median(ev.shift or 0 for ev in old)) or None
    articulations = [ev.articulation for ev in old]
    articulation = max(sorted(set(articulations), key=str), key=articulations.count)
    horns = [n for name, role in structure.roles.items() if role == "horn" for n in structure.notes[name]]
    melody = [m for m in structure.heard_melody() + horns if section.start - EPS <= m.start < section.end - EPS
              and (m.duration >= 1 - EPS or abs(m.start - round(m.start)) < EPS)]
    out = []
    for k in range(section.bars):
        bar = _bar(section.start) + k
        a = bar * BAR
        here = [n for n in notes if _overlap(n, a, a + BAR) > EPS]
        if bar == closing:
            out += [replace(ev, start=ev.start - section.start) for ev in old if _bar(ev.start) == bar]
            continue
        if not here:
            continue
        times = groove.times(k, names) or dict(list(sorted(groove.times(k, groove.low | groove.back).items()))[:1]) or {0.0: groove.level}
        chords = [c for c in structure.chords if c.start < a + BAR - EPS and c.end > a + EPS]
        starts = sorted(times)
        for x, following in zip(starts, starts[1:] + [BAR]):
            chord = structure.chord_at(a + x, chords) if chords else structure.chord_at(a + x)
            end = min(a + following, a + x + max(0.25, usual))
            if chord.end > a + x + EPS:
                end = min(end, chord.end)
            pitches, end = _beside_melody(_pitches(here, chord, a + x, end, single), a + x, end, melody, chord,
                                          structure.roles[track.name] == "bass")
            loud = max(1, min(127, round(velocity + (times[x] - groove.level) / 2)))
            out.append(note_event(a + x - section.start, end - a - x, pitches, loud, shift=shift, swing=swing, articulation=articulation))
    return out


# ---------------------------------------------------------------- la prova

def _closing_bar(project: Project, structure: Structure) -> Optional[int]:
    """L'ultima battuta del brano, se le parti la tengono ferma su un accordo: li' il ritmo si ferma con loro."""
    last = _bar(structure.sections[-1].end) - 1
    for name, role in structure.roles.items():
        if role in ("bass", "comp") and len({round(n.start, 3) for n in structure.notes[name] if _bar(n.start) == last}) > 1:
            return None
    drums = _Drummer(project, structure).bars.get(last, [])
    return last if len({round(h.start, 3) for h in drums}) <= 1 else None


def rhythm_trial(project: Project, material: Material, structure: Structure, chosen: List[int]) -> Trial:
    """Il ritmo nelle sezioni scelte. 'project' non cambia."""
    new = copy.deepcopy(project)
    trial = Trial(new, chosen, {i: [] for i in chosen})
    if not chosen:
        return trial
    groove, drummer, swing = _Groove(material), _Drummer(project, structure), song_swing(project)
    closing = _closing_bar(project, structure)
    others = [v for v in (drummer.strength(s) for s in structure.sections if s.kind != "verse") if v is not None]
    loudest = max(others) if others else drummer.strength()
    drums = new.get_track(drummer.main.name) if drummer.main else _new_drums(new, material)
    changes: Dict[str, List[Tuple[Section, List]]] = {}
    for i in chosen:
        section = structure.sections[i]
        hits = _section_hits(groove, drummer, section, closing, i == len(structure.sections) - 1, loudest)
        trial.hits[i] = [replace(h, start=h.start + section.start) for h in hits]
        changes.setdefault(drums.name, []).append((section, _drum_events(hits, section.end - section.start, swing)))
        for track in drummer.tracks:                       # le altre percussioni avevano il ritmo di prima
            if track.name != drums.name and any(section.start - EPS <= h.start < section.end - EPS for h in drummer.hits[track.name]):
                changes.setdefault(track.name, []).append((section, []))
                trial.silenced[i].append(track.name)
        for track in project.tracks:
            role = structure.roles.get(track.name)
            names = {"bass": groove.low | groove.back, "comp": groove.back}.get(role)
            own = [n for n in structure.notes.get(track.name, ()) if section.start - EPS <= n.start < section.end - EPS]
            if not names or not own or structure.fillers.get(i) == track.name:
                continue
            if role == "comp" and (_is_pad(track, own) or plays_melody(own)):
                continue
            events = _follow(project, track, structure, section, groove, names, closing, swing)
            if events:
                changes.setdefault(track.name, []).append((section, events))
    for name, parts in changes.items():
        replace_sections(new, new.get_track(name), parts)
    return trial


def _new_drums(new: Project, material: Material) -> Track:
    """La batteria per un brano che non ne ha."""
    from .instruments import all_instruments, get_instrument
    instrument = material.instrument if material.instrument and material.instrument.is_percussion else get_instrument("Drums")
    known = new.instruments.get(instrument.name) or all_instruments().get(instrument.name)
    if known != instrument:
        if known is not None:
            instrument = replace(instrument, name=_free_name(instrument.name, new))
        new.instruments[instrument.name] = instrument
    name, k = instrument.name, 2
    while new.find_track(name) is not None:
        name, k = f"{instrument.name}_{k}", k + 1
    track = new.add_track(name, instrument.name)
    track.instrument_def = new.instruments.get(instrument.name)
    track.solo = any(t.solo for t in new.tracks)
    return track



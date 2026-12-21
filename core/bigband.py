"""Le sezioni della big band (vedi core.quicksong, _CHART_GENRES): la sezione dei sassofoni, i colpi degli ottoni, la cassa
della batteria che li sottolinea.

  - la sezione dei sassofoni: sotto la nota della melodia (il primo contralto) tre voci strette, le note dell'accordo subito
    sotto (le quattro voci dentro un'ottava, «a blocchi»). Le note di passaggio fuori dall'accordo si armonizzano con
    l'accordo diminuito (la nota e le terze minori sotto), come nelle sezioni dell'era dello swing; sopra una nona la
    fondamentale non si suona (sarebbe una seconda sotto la melodia). Le voci stanno in una sola traccia, accordi di tre note;
  - gli ottoni nelle A del tema: rispondono al riff nei suoi buchi, con una figura corta («ba-DAH», «da-da DAH», due colpi
    staccati) che torna uguale a ogni risposta; il voicing e' stretto, con la nota in alto nel registro della prima tromba;
  - l'introduzione degli ottoni: il ritmo del charleston (il colpo sul primo tempo, quello lungo sul levare del due) per tre
    battute, poi tre colpi staccati e la pausa per il fill della batteria;
  - lo «shout» (l'ultima A): gli ottoni suonano il riff con la melodia, armonizzato a blocchi, un'ottava sopra quando il
    registro lo permette, forte; l'ultima nota tiene l'accordo finale;
  - la cassa: un colpo sotto ogni attacco degli ottoni (le «bombe» della batteria swing), all'ottavo in terzina piu' vicino.
"""

import random
from fractions import Fraction
from typing import List, Optional, Sequence, Tuple

from .melody_generate import _chord_pcs
from .rhythm_generate import _note_token

LEAD_LOW, LEAD_HIGH = 70, 81        # la prima tromba: dal la#4 al la5
SHOUT_HIGH = 84                     # nello shout fino al do6

# le risposte degli ottoni: (inizio, durata, accento) dall'inizio del buco del riff, in beat
_ANSWERS = (
    ((0.5, 0.5, False), (1.0, 1.0, True)),                       # ba-DAH
    ((0.0, 0.5, False), (0.5, 0.5, False), (1.5, 1.0, True)),    # da-da ... DAH
    ((0.5, 0.5, True), (1.5, 0.5, True)),                        # due colpi staccati in levare
)
_CHARLESTON = ((0.0, 0.5, True), (1.5, 1.0, True))
_INTRO_LAST = ((0.0, 0.5, True), (1.0, 0.5, True), (2.0, 0.5, True))


def _chord_at(chords, t: float):
    current = chords[0]
    for span in chords:
        if span.start_beat <= t + 1e-6:
            current = span
        else:
            break
    return current


def _four_pcs(span) -> List[int]:
    """Le quattro note dell'accordo per il voicing a blocchi: la settima se c'e', altrimenti la sesta (maggiore) o la settima
    minore (minore), come negli arrangiamenti dello swing. Su un accordo che ha gia' la settima (ma non la quinta o la terza)
    la sesta non si aggiunge: a un semitono dalla settima, nel blocco stretto faceva un grappolo (fa#-sol sul la7)."""
    pcs = list(dict.fromkeys(_chord_pcs(span)))
    if len(pcs) < 4 and span.seventh is None:
        extra = (span.root_pc + (10 if span.third == 3 else 9)) % 12
        if extra not in pcs:
            pcs.append(extra)
    return pcs


def _tension_ok(m: int, span) -> bool:
    """La nona e la tredicesima (sesta) sopra l'accordo: la sezione le tiene sopra le note dell'accordo."""
    rel = (m - span.root_pc) % 12
    return rel == 2 or (rel == 9 and span.third == 4)


def block_below(top: int, span, voices: int = 3, passing: bool = False) -> List[int]:
    """Le 'voices' note sotto 'top' nel voicing stretto (dentro un'ottava): le note dell'accordo subito sotto; se 'top' e' una
    nota di passaggio fuori dall'accordo, l'accordo diminuito (terze minori sotto)."""
    pcs = _four_pcs(span)
    rel = top % 12
    if rel not in pcs and not _tension_ok(top, span):
        if passing:
            return [top - 3 * (i + 1) for i in range(voices)]
        # una nota lunga fuori dall'accordo (un'appoggiatura): le voci sotto restano sull'accordo
    use = [p for p in pcs if p != rel]
    if span.seventh == 11:
        # sull'accordo maggiore la sezione suona la sesta al posto della settima maggiore (che contro la fondamentale fa una
        # seconda minore dentro il blocco), tranne quando la settima e' la melodia
        use = [(span.root_pc + 9) % 12 if p == (span.root_pc + 11) % 12 else p for p in use]
        use = list(dict.fromkeys(use))
    if (top - span.root_pc) % 12 == 2:                  # sopra la nona niente fondamentale: sarebbe una seconda
        use = [p for p in use if p != span.root_pc] or use
    out, m = [], top - 1
    while len(out) < voices and m > top - 13:
        if m % 12 in use and m % 12 not in {o % 12 for o in out}:
            out.append(m)
        m -= 1
    if len(out) < voices and top - 12 not in out:     # accordo di tre note sole: la melodia raddoppiata all'ottava sotto
        out.append(top - 12)                            # (il blocco resta dentro l'ottava; prima la voce scendeva sotto)
    while len(out) < voices:
        out.append(out[-1] - 12 if out else top - 12)
    return sorted(out, reverse=True)


def _events(body: str):
    from core.notation import parse_track_text
    try:
        return parse_track_text(body, {}, default_octave=4)
    except Exception:
        return None


def _melody_notes(body: str) -> Optional[List[Tuple[float, float, int, int]]]:
    """Le note della melodia [(inizio, durata, MIDI, velocity)], o None se il testo non si legge."""
    from .rhythm_generate import pitch_to_midi
    events = _events(body)
    if events is None:
        return None
    out = []
    for ev in events:
        if ev.kind == "rest" or getattr(ev, "grace", None) or ev.duration <= 0:
            continue
        if ev.kind == "slide" and ev.slide_points:
            letter, octave = ev.slide_points[-1]
        elif ev.kind == "note":
            letter, octave = ev.letter, ev.octave
        else:
            continue
        out.append((float(ev.start), float(ev.duration), pitch_to_midi(letter, octave), int(ev.velocity or 90)))
    return out


def _write(events: Sequence[Tuple[float, float, Sequence[int], int]], total: float, grid: int = 8) -> str:
    """Il testo [N:] di accordi/note [(inizio, durata, note, velocity)] sulla griglia 'grid' (8 = ottavi); le pause fra uno e l'altro."""
    unit = 4.0 / grid
    tokens, cursor = [f"{grid}:"], 0.0
    for start, dur, notes, vel in sorted(events, key=lambda e: e[0]):
        if start < cursor - 1e-6:
            continue
        slots_gap = int(round((start - cursor) / unit))
        if slots_gap > 0:
            tokens.append(f"{slots_gap if slots_gap > 1 else ''}r")
        n = max(1, int(round(dur / unit)))
        names = [_note_token(p % 12, p // 12 - 1) for p in sorted(set(notes))]
        body = names[0] if len(names) == 1 else "[" + " ".join(names) + "]"
        tokens.append(f"{max(1, min(127, vel))}@ {n if n > 1 else ''}{body}")
        cursor = start + n * unit
    rest = int(round((total - cursor) / unit))
    if rest > 0:
        tokens.append(f"{rest if rest > 1 else ''}r")
    return " ".join(tokens)


def _on_grid(notes, unit: float) -> bool:
    return all(abs(s / unit - round(s / unit)) < 1e-6 and abs(d / unit - round(d / unit)) < 1e-6 for s, d, _p, _v in notes)


def sax_section(melody_body: str, chords, total: float, low: int) -> Optional[str]:
    """Le tre voci della sezione dei sassofoni sotto la melodia (un accordo per nota), o None se la melodia non si legge o non sta
    sulla griglia dei sedicesimi. 'low': la nota piu' bassa dello strumento delle voci (sotto, la voce sale d'ottava)."""
    notes = _melody_notes(melody_body)
    if not notes or not chords:
        return None
    grid = 8 if _on_grid(notes, 0.5) else 16 if _on_grid(notes, 0.25) else None
    if grid is None:
        return None
    out = []
    for start, dur, pitch, vel in notes:
        span = _chord_at(chords, start)
        voices = block_below(pitch, span, 3, passing=dur <= 0.5 + 1e-6)
        voices = [v + 12 if v < low else v for v in voices]
        voices = [v for v in voices if v < pitch]
        if voices:
            out.append((start, dur, voices, int(vel * 0.82)))
    return _write(out, total, grid) if out else None


def _lead(span, prev: Optional[int], high: int = LEAD_HIGH) -> int:
    tones = [m for m in range(LEAD_LOW, high + 1) if m % 12 in _four_pcs(span)]
    target = prev if prev is not None else (LEAD_LOW + high) // 2
    return min(tones, key=lambda m: (abs(m - target), m)) if tones else target


def _gaps(notes, total: float, bar_beats: float) -> List[Tuple[float, float]]:
    """I buchi della melodia lunghi almeno un beat e mezzo: [(inizio, fine)], l'inizio all'ottavo."""
    out, cursor = [], 0.0
    for start, dur, _p, _v in sorted(notes):
        if start - cursor >= 1.5 - 1e-6:
            out.append((cursor, start))
        cursor = max(cursor, start + dur)
    if total - cursor >= 1.5 - 1e-6:
        out.append((cursor, total))
    return [(round(a * 2) / 2.0, b) for a, b in out]


def brass_part(role: str, melody_body: Optional[str], chords, total: float, bar_beats: float, seed) -> Optional[Tuple[str, List[float]]]:
    """Gli ottoni di una sezione della big band: (testo, istanti degli attacchi) per l'introduzione ("intro"), le A del tema
    ("chorus", "verse") e l'ultima A ("end", lo shout); None negli altri ruoli (resta il tappeto dei background)."""
    if not chords:
        return None
    rng = random.Random(f"{seed}/ottoni")
    events: List[Tuple[float, float, List[int], int]] = []
    if role == "intro":
        bars = int(round(total / bar_beats))
        prev = None
        for b in range(bars):
            figure = _INTRO_LAST if b == bars - 1 and bars > 1 else _CHARLESTON
            for start, dur, accent in figure:
                t = b * bar_beats + start
                span = _chord_at(chords, t)
                prev = _lead(span, prev)
                events.append((t, dur, [prev] + block_below(prev, span), 112 if accent else 100))
    elif role in ("chorus", "verse"):
        notes = _melody_notes(melody_body or "")
        if not notes:
            return None
        figure = _ANSWERS[rng.randrange(len(_ANSWERS))]           # una sola risposta, uguale ogni volta: e' un arrangiamento
        prev = None
        for a, b in _gaps(notes, total, bar_beats):
            for start, dur, accent in figure:
                t = a + start
                if t + dur > b - 0.5 + 1e-6:                     # mezzo beat di respiro prima che il riff riparta
                    break
                span = _chord_at(chords, t)
                prev = _lead(span, prev)
                events.append((t, dur, [prev] + block_below(prev, span), 112 if accent else 96))
    elif role == "end":
        notes = _melody_notes(melody_body or "")
        if not notes:
            return None
        up = 12 if max(p for _s, _d, p, _v in notes) + 12 <= SHOUT_HIGH else 0
        last = max(s for s, _d, _p, _v in notes)
        for start, dur, pitch, vel in notes:
            span = _chord_at(chords, start)
            top = pitch + up
            if start == last:
                dur = total - start                               # l'accordo finale tiene fino in fondo
            below = block_below(top, span, 3, passing=dur <= 0.5 + 1e-6)
            events.append((start, dur, [top] + below, min(124, vel + 26)))
    else:
        return None
    if not events:
        return None
    return _write(events, total, 8), [e[0] for e in events]


def add_kicks(drums: str, times: Sequence[float], velocity: int = 92) -> str:
    """La cassa sotto gli attacchi degli ottoni: a ogni istante (beat) un colpo di cassa sull'attacco della batteria piu' vicino
    della sua griglia (gli ottavi in terzina dello swing: il levare va al terzo della terzina, come lo suona lo swing). Dove la
    batteria non attacca, l'attacco si divide. Se il testo non si legge resta com'e'."""
    from .arrange import _Item, _emit, _parse
    try:
        grid, unit, items = _parse(drums)
    except Exception:
        return drums
    for t in times:
        slot = Fraction(round(Fraction(t).limit_denominator(64) / unit)) * unit
        for i, item in enumerate(items):
            if not (item.start <= slot < item.end):
                continue
            if item.start < slot:                             # l'attacco va diviso: la sua prima parte resta com'era
                items[i:i + 1] = [_Item(item.start, slot, item.body, item.velocity), _Item(slot, item.end, "r", None)]
                item = items[i + 1]
                i += 1
            if item.rest:
                items[i] = _Item(item.start, item.end, "kick", velocity)
            elif "kick" not in item.body:
                inner = item.body[1:-1] if item.body.startswith("[") else item.body
                items[i] = _Item(item.start, item.end, "[" + inner + " kick]", max(item.velocity or 0, velocity))
            break
    try:
        return _emit(grid, unit, items)
    except Exception:
        return drums

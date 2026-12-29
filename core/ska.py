"""Lo ska dei brani rapidi: il tema del solista e la sezione dei fiati, che nel genere sono i protagonisti.

  - il riff del ritornello apre il brano (l'introduzione dei fiati) e torna armonizzato a blocchi sotto il solista;
  - nella strofa il solista chiama e i fiati rispondono nei buchi; le frasi partono in punti diversi della battuta (prima ogni
    battuta cominciava con la stessa pausa di croma), e la seconda strofa cambia la seconda meta';
  - nel ponte, dove il solista tace, il canto e' dei fiati, a note lunghe;
  - l'assolo parte basso, sviluppa un'idea e sale fino al culmine prima di chiudere;
  - nell'ultimo ritornello i fiati, oltre a suonare il riff, rispondono nei buchi.

Le figure sono di due battute, in semitoni sopra la tonica; le note che pesano vanno sull'accordo (core.rocknroll._Singer).
"""

import random
from typing import List, Optional, Tuple

from .rocknroll import CELL, _Singer

HOOKS = (
    ((0.0, 0.5, 7), (0.5, 0.5, 9), (1.0, 0.5, 12), (1.5, 1.0, 12), (2.5, 0.5, 9), (3.0, 0.5, 11), (3.5, 1.0, 12), (5.5, 0.5, 9),
     (6.0, 0.5, 7), (6.5, 1.0, 9)),
    ((0.5, 0.5, 12), (1.0, 0.5, 12), (1.5, 0.5, 11), (2.0, 0.5, 9), (2.5, 1.0, 7), (3.5, 0.5, 9), (4.0, 1.0, 11), (5.0, 1.0, 12)),
    ((0.0, 1.0, 12), (1.5, 0.5, 9), (2.0, 0.5, 11), (2.5, 0.5, 12), (3.0, 1.0, 14), (4.0, 0.5, 12), (4.5, 0.5, 11), (5.0, 1.0, 9)),
    ((0.0, 0.5, 4), (0.5, 0.5, 7), (1.0, 1.0, 12), (2.5, 0.5, 11), (3.0, 0.5, 9), (3.5, 0.5, 7), (4.5, 0.5, 9), (5.0, 0.5, 11),
     (5.5, 1.5, 12)),
)
HOOK_CLOSE = (
    ((0.0, 0.5, 12), (0.5, 0.5, 11), (1.0, 0.5, 9), (1.5, 1.0, 7), (2.5, 0.5, 9), (3.0, 0.5, 11), (3.5, 0.5, 9), (4.0, 2.0, 12)),
    ((0.0, 1.0, 7), (1.0, 0.5, 9), (1.5, 0.5, 11), (2.0, 1.0, 12), (3.0, 0.5, 11), (3.5, 0.5, 9), (4.0, 2.0, 12)),
)
# le chiamate della strofa: le prime cinque semiminime; il resto e' dei fiati
CALLS = (
    ((0.0, 0.5, 4), (0.5, 0.5, 5), (1.0, 1.0, 7), (2.0, 0.5, 5), (2.5, 0.5, 4), (3.0, 0.5, 2), (3.5, 1.0, 0)),
    ((0.5, 0.5, 7), (1.0, 0.5, 7), (1.5, 0.5, 5), (2.0, 0.5, 4), (2.5, 0.5, 5), (3.0, 1.0, 7), (4.0, 1.0, 4)),
    ((1.0, 0.5, 0), (1.5, 0.5, 2), (2.0, 0.5, 4), (2.5, 1.0, 5), (3.5, 0.5, 4), (4.0, 1.0, 2)),
    ((0.0, 1.0, 7), (1.5, 0.5, 9), (2.0, 0.5, 7), (2.5, 0.5, 5), (3.0, 0.5, 4), (3.5, 0.5, 5), (4.0, 1.0, 7)),
    ((0.0, 0.5, 0), (0.5, 0.5, 2), (1.0, 0.5, 4), (1.5, 0.5, 2), (2.0, 0.5, 4), (2.5, 0.5, 5), (3.0, 0.5, 7), (3.5, 1.0, 9)),
)
CALL_CLOSE = (
    ((0.0, 0.5, 7), (0.5, 0.5, 5), (1.0, 0.5, 4), (1.5, 0.5, 5), (2.0, 0.5, 4), (2.5, 0.5, 2), (3.0, 1.0, -1), (4.0, 1.0, 0)),
    ((0.5, 0.5, 4), (1.0, 0.5, 5), (1.5, 0.5, 7), (2.0, 1.0, 5), (3.0, 0.5, 4), (3.5, 0.5, 2), (4.0, 1.5, 0)),
)
# l'assolo: l'idea (in basso), il suo sviluppo, la corsa, il culmine e la chiusa
SOLO_LOW = (
    ((0.0, 0.5, 0), (0.5, 0.5, 2), (1.0, 0.5, 4), (1.5, 1.0, 7), (3.0, 0.5, 5), (3.5, 0.5, 4), (4.0, 1.0, 2)),
    ((1.0, 0.5, 7), (1.5, 0.5, 5), (2.0, 0.5, 4), (2.5, 0.5, 2), (3.0, 1.0, 4), (4.5, 0.5, 2), (5.0, 1.0, 0)),
)
SOLO_MID = (
    ((0.0, 0.5, 4), (0.5, 0.5, 5), (1.0, 0.5, 7), (1.5, 1.0, 9), (3.0, 0.5, 7), (3.5, 0.5, 5), (4.0, 0.5, 4), (4.5, 0.5, 5), (5.0, 1.5, 7)),
    ((0.5, 0.5, 7), (1.0, 0.5, 9), (1.5, 0.5, 7), (2.0, 0.5, 5), (2.5, 0.5, 7), (3.0, 0.5, 9), (3.5, 1.5, 11), (5.5, 0.5, 9), (6.0, 1.0, 7)),
)
SOLO_RUN = (
    ((0.0, 0.5, 4), (0.5, 0.5, 5), (1.0, 0.5, 7), (1.5, 0.5, 9), (2.0, 0.5, 5), (2.5, 0.5, 7), (3.0, 0.5, 9), (3.5, 0.5, 11),
     (4.0, 0.5, 7), (4.5, 0.5, 9), (5.0, 0.5, 11), (5.5, 1.5, 12)),
    ((0.0, 0.5, 12), (0.5, 0.5, 11), (1.0, 0.5, 9), (1.5, 0.5, 7), (2.0, 0.5, 9), (2.5, 0.5, 7), (3.0, 0.5, 5), (3.5, 0.5, 4),
     (4.0, 0.5, 5), (4.5, 0.5, 7), (5.0, 0.5, 9), (5.5, 1.5, 11)),
)
SOLO_TOP = (
    ((0.0, 1.0, 12), (1.5, 0.5, 12), (2.0, 0.5, 14), (2.5, 1.5, 16), (4.5, 0.5, 14), (5.0, 0.5, 12), (5.5, 1.5, 14)),
    ((0.0, 0.5, 12), (0.5, 0.5, 14), (1.0, 2.0, 16), (3.5, 0.5, 14), (4.0, 0.5, 12), (4.5, 0.5, 14), (5.0, 1.5, 12)),
)

# le risposte dei fiati nei buchi della strofa: (inizio, durata, accento) dall'inizio del buco
ANSWERS = (
    ((0.5, 0.5, False), (1.0, 0.5, True)),
    ((0.0, 0.5, False), (0.5, 0.5, False), (1.5, 0.5, True)),
    ((0.5, 1.0, True), (1.5, 0.5, False)),
    ((0.5, 0.5, True), (1.5, 0.5, True)),
)


def ska_notes(harmony_cls, chords, scale_pcs, tonic: int, total: float, bar_beats: float, range_low: int, range_high: int,
              comfort_high: Optional[int], role: str, seed, lift: int = 0):
    """Le note [(inizio, durata, MIDI, frase-B?)] su 'chords' per 'total' beat, l'armonia usata, gli inizi delle frasi e la
    lunghezza della frase in beat. 'role': "chorus", "end", "solo" o la strofa. 'seed': il seme del tema per otto, piu' quante volte la
    strofa e' gia' passata: il riff e la prima meta' della strofa restano, la seconda meta' cambia."""
    theme, turn = divmod(int(seed), 8)
    part = "chorus" if role in ("chorus", "end") else "solo" if role == "solo" else "verse"
    rng = random.Random(f"{theme}/ska/{part}")
    reach = min(range_high, comfort_high) if comfort_high else range_high
    home = 60 + tonic
    while home + 12 > reach and home - 12 >= range_low:
        home -= 12
    while home < range_low:
        home += 12
    home += 12 * (lift // 12)
    harmony = harmony_cls(chords, list(scale_pcs), max(range_low, home - 5), reach)
    minor = (tonic + 4) % 12 not in {pc % 12 for pc in scale_pcs}
    singer = _Singer(harmony, tonic, minor, harmony.low, harmony.high, sevenths=False)

    cells = max(1, int(round(total / CELL)))
    if part == "chorus":
        hook, close = rng.choice(HOOKS), rng.choice(HOOK_CLOSE)
        if turn % 2:                                       # dal secondo ritornello: la terza volta il riff va da un'altra parte
            close = HOOK_CLOSE[1 - HOOK_CLOSE.index(close)]
        other = HOOKS[(HOOKS.index(hook) + turn) % len(HOOKS)]
        plan = [close if k % 4 == 3 or (k == cells - 1 and cells > 1) else other if k % 4 == 2 else hook for k in range(cells)]
    elif part == "solo":
        low, mid, run, top = (rng.choice(t) for t in (SOLO_LOW, SOLO_MID, SOLO_RUN, SOLO_TOP))
        close = rng.choice(HOOK_CLOSE)
        other = SOLO_RUN[1 - SOLO_RUN.index(run)]
        plan = {1: [close], 2: [low, close], 3: [low, run, close], 4: [low, mid, top, close]}.get(cells) or [
            (low, low, mid, mid, run, other, top, close)[k % 8] for k in range(cells)]
        plan[-1] = close
    else:
        order = rng.sample(range(len(CALLS)), len(CALLS))
        # la seconda chiamata e quella della seconda strofa partono in un altro punto della battuta
        order[1:] = sorted(order[1:], key=lambda i: CALLS[i][0][0] == CALLS[order[0]][0][0])
        first, second, closing = CALLS[order[0]], CALLS[order[1]], rng.choice(CALL_CLOSE)
        if turn % 2:                                       # la seconda strofa: la stessa chiamata, poi un'altra risposta
            second, closing = CALLS[order[2]], CALL_CLOSE[1 - CALL_CLOSE.index(closing)]
        plan = [closing if k == cells - 1 and cells > 1 else (first, second)[k % 2] for k in range(cells)]
    notes: List[Tuple[float, float, int, bool]] = []
    for k, figure in enumerate(plan):
        notes += singer.write(figure, k * CELL, home, min(total, (k + 1) * CELL))
    return [_inside(note, harmony) for note in notes], harmony, [0.0], CELL


def _inside(note, harmony):
    """Una nota tenuta oltre il cambio d'accordo si ferma li' se l'accordo nuovo non ce l'ha."""
    from .melody_generate import _chord_pcs
    start, dur, pitch, b = note
    for span in harmony.chords:
        if start + 1e-6 < span.start_beat < start + dur - 1e-6 and pitch % 12 not in {pc % 12 for pc in _chord_pcs(span)}:
            return start, span.start_beat - start, pitch, b
    return note


def _block(top: int, span, scale) -> List[int]:
    """Le due voci sotto 'top': le note dell'accordo subito sotto; sotto una nota di passaggio, le terze della scala (niente
    accordi diminuiti, che sono della big band)."""
    from .melody_generate import _chord_pcs
    tones = {pc % 12 for pc in _chord_pcs(span)}
    if top % 12 in tones:
        return [m for m in range(top - 1, top - 17, -1) if m % 12 in tones][:2]
    below = [m for m in range(top - 1, top - 13, -1) if m % 12 in {pc % 12 for pc in scale}]
    return below[1:4:2]


def _harmonized(notes, chords, high: int, scale):
    """Il riff armonizzato a blocchi: tre voci sotto il solista, o un'ottava sopra di lui se suona basso (il trombone)."""
    from .bigband import _chord_at
    up = 12 if sum(p for _s, _d, p, _v in notes) / len(notes) < 66 and max(p for _s, _d, p, _v in notes) + 12 <= high else 0
    out = []
    for start, dur, pitch, vel in notes:
        voices = _block(pitch + up, _chord_at(chords, start), scale)
        out.append((start, dur, ([pitch + up] if up else []) + voices, int(vel * 1.1)))
    return out


def steady_bass(body: str, melody_body: Optional[str], chords, section=(), total: Optional[float] = None, reach: int = 5) -> str:
    """Il basso che cammina senza tritoni sotto il canto: il passo cromatico che ne farebbe uno prende la nota dell'accordo piu' vicina.
    'section': le note delle altre voci del tema (la sezione dei sassofoni), da scansare finche' si puo'; il tema viene prima.
    'reach': quanti semitoni lontano puo' andare la nota nuova."""
    from .bigband import _chord_at, _melody_notes, _on_grid, _write
    from .melody_generate import _chord_pcs
    low, sung = _melody_notes(body), _melody_notes(melody_body or "")
    if not low or not sung or not _on_grid(low, 0.25):
        return body
    out, changed = [], False
    for k, (t, d, p, v) in enumerate(low):
        over = {n[2] for n in sung if n[0] < t + d - 1e-6 and t < n[0] + n[1] - 1e-6}
        clash = lambda m: any((s - m) % 12 in (6, 1) for s in over)
        inner = {n[2] for n in section if n[0] < t + d - 1e-6 and t < n[0] + n[1] - 1e-6}
        beside = {out[-1][2][0] if out else None, low[k + 1][2] if k + 1 < len(low) else None} if section else set()
        rough = lambda m: sum((s - m) % 12 in (6, 1) for s in inner) + (m in beside)      # e non si ferma sulla nota accanto
        if clash(p) or inner and rough(p):
            pcs = {pc % 12 for pc in _chord_pcs(_chord_at(chords, t))}
            near = range(max(28, p - reach), p + reach + 1)
            pool = [m for m in near if m % 12 in pcs and not clash(m)]
            if not pool and reach > 5:                       # il canto corre sull'accordo: conta la nota che suona insieme al basso
                now = {n[2] for n in sung if n[0] <= t + 1e-6 < n[0] + n[1]}
                pool = [m for m in near if m % 12 in pcs and not any((s - m) % 12 in (6, 1) for s in now)]
            best = min(pool, key=lambda m: (rough(m), abs(m - p), m)) if pool else p
            if pool and (clash(p) or rough(best) < rough(p)):
                p, changed = best, True
        out.append((t, d, [p], v))
    end = max(t + d for t, d, _p, _v in low)
    return _write(out, total or max(end, 4.0 * round(end / 4.0)), 8 if _on_grid(low, 0.5) else 16) if changed else body


def _answers(notes, chords, total: float, bar_beats: float, figure, scale, every: int = 1):
    """La figura dei fiati nei buchi del solista (uno ogni 'every', contando dalla fine: l'ultimo c'e' sempre)."""
    from .bigband import _chord_at, _gaps, _lead
    out, prev = [], None
    gaps = [g for g in _gaps(notes, total, bar_beats) if g[1] - g[0] >= 2.0 - 1e-6]
    for n, (a, b) in enumerate(gaps):
        if (len(gaps) - 1 - n) % every:
            continue
        for start, dur, accent in figure:
            t = a + start
            if t + dur > b + 1e-6:
                break
            span = _chord_at(chords, t)
            prev = _lead(span, prev)
            out.append((t, dur, [prev] + _block(prev, span, scale), 104 if accent else 92))
    return out


def horns(role: str, melody_body: Optional[str], chords, scale_pcs, tonic: int, total: float, bar_beats: float, theme_seed: int,
          horn_seed: int, turn: int = 0, last_chorus: bool = False) -> Optional[str]:
    """La sezione dei fiati di una sezione del brano, o None se resta quella di prima (il break, una melodia che non si legge)."""
    from .bigband import _chord_at, _lead, _melody_notes, _write
    from .melody_generate import _Harmony
    if not chords or role not in ("intro", "verse", "chorus", "bridge", "solo", "end", "loop"):
        return None
    rng = random.Random(f"{horn_seed}/ska")
    figures = rng.sample(ANSWERS, len(ANSWERS))
    events: list = []
    if role == "intro":                                       # il riff del ritornello, annunciato dai fiati
        made = ska_notes(_Harmony, chords, scale_pcs, tonic, total, bar_beats, 58, 82, 80, "chorus", theme_seed)[0]
        notes = [(s, d, p, 108) for s, d, p, _b in made]
        for start, dur, pitch, vel in notes:
            events.append((start, dur, [pitch] + _block(pitch, _chord_at(chords, start), scale_pcs), vel))
    elif role == "bridge":                                    # il canto dei fiati: una nota lunga e il suo levare
        prev = None
        for k in range(int(round(total / bar_beats))):
            for start, dur in ((0.0, 2.5), (2.5, 1.0)) if k % 2 == 0 else ((0.0, 3.0),):
                span = _chord_at(chords, k * bar_beats + start)
                prev = _lead(span, (prev + (2 if k % 4 < 2 else -2)) if prev else None)
                events.append((k * bar_beats + start, dur, [prev] + _block(prev, span, scale_pcs), 92))
    else:
        notes = _melody_notes(melody_body or "")
        if not notes:
            return None
        if role == "verse":
            events = _answers(notes, chords, total, bar_beats, figures[turn % 2], scale_pcs, every=2 if turn == 0 else 1)
        elif role == "solo":                                  # dietro l'assolo: due colpi ogni quattro battute, poi ogni due
            for k in range(int(round(total / bar_beats))):
                if k % 4 == 3 or (k >= total / bar_beats / 2 and k % 2 == 1):
                    for start, dur, accent in figures[2]:
                        span = _chord_at(chords, k * bar_beats + 2 + start)
                        lead = _lead(span, None)
                        events.append((k * bar_beats + 2 + start, dur, [lead] + _block(lead, span, scale_pcs), 98 if accent else 88))
        else:
            events = _harmonized(notes, chords, 82, scale_pcs)
            if last_chorus:
                events += _answers(notes, chords, total, bar_beats, figures[3], scale_pcs)
    if not events:
        return None
    return _write(events, total, 8)

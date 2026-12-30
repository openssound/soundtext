"""Le sezioni che tornano: il tema della prima volta con qualche nota in piu', e il gruppo che non gli sta addosso.

  - la prima frase torna uguale, cosi' il tema si riconosce; dalla seconda in poi qualche nota lunga diventa un giro sulla nota
    sopra, un salto si riempie col grado che ci sta in mezzo, due crome uguali diventano una nota sola;
  - i buchi del tema restano buchi: li' rispondono gli altri;
  - l'ultima nota di ogni frase non si tocca.
"""

import random
from typing import List, Optional


def varied(notes: list, harmony, scale_pcs, turn: int, total: float, phrase: float, low: int, high: int) -> list:
    """Le note [(inizio, durata, MIDI, frase-B?)] della ripresa numero 'turn' (1 = la prima volta che la sezione torna). 'phrase':
    i beat della prima frase, che resta com'e'."""
    from .newwave import _pcs
    if turn < 1 or len(notes) < 4:
        return notes
    notes = sorted(notes, key=lambda n: n[0])
    keep = min(phrase, total / 2.0)
    home = {pc % 12 for pc in scale_pcs}
    rng = random.Random(f"ripresa/{turn}/{len(notes)}/{notes[0][2]}")

    def ladder(t: float) -> List[int]:
        """I gradi della scala che non fanno un semitono con le note dell'accordo, piu' le note dell'accordo."""
        pcs = _pcs(harmony.chord_at(t))
        return [p for p in range(low, high + 1) if p % 12 in pcs or p % 12 in home and not any((p - q) % 12 == 1 for q in pcs)]

    def options(k: int) -> list:
        """I modi di variare la nota 'k': ognuno e' (note nuove, quante note vecchie sostituisce)."""
        t, d, p, mark = notes[k]
        if t < keep - 1e-6 or k == len(notes) - 1:
            return []
        after = notes[k + 1]
        joined = abs(after[0] - t - d) < 1e-6                # la nota dopo parte dove questa finisce: siamo dentro la frase
        if not joined:
            return []
        out, steps = [], ladder(t + d - 0.5)
        between = [q for q in steps if min(p, after[2]) < q < max(p, after[2])]
        if 1.0 - 1e-6 <= d <= 1.5 + 1e-6 and 3 <= abs(after[2] - p) <= 7 and between:
            out.append(([(t, d - 0.5, p, mark), (t + d - 0.5, 0.5, min(between, key=lambda q: abs(q - after[2])), mark)], 1))
        above = next((q for q in steps if 0 < q - p <= 3), None)
        if 1.0 - 1e-6 <= d <= 2.0 + 1e-6 and above is not None and above != after[2]:
            out.append(([(t, d - 0.5, p, mark), (t + d - 0.5, 0.5, above, mark)], 1))
        if abs(d - 0.5) < 1e-6 and abs(after[1] - 0.5) < 1e-6:
            if after[2] == p:
                out.append(([(t, 1.0, p, mark)], 2))
            elif above is not None and t % 1 < 1e-6 and k + 2 < len(notes) and abs(notes[k + 2][0] - t - 1.0) < 1e-6:
                far = notes[k + 2][2]                        # due crome che scendono o salgono: la seconda prende l'altra strada
                turned = [q for q in ladder(t + 0.5) if q != after[2] and 0 < abs(q - p) <= 4 and 0 < abs(q - far) <= 4]
                if turned:
                    out.append(([(t, 0.5, p, mark), (t + 0.5, 0.5, min(turned, key=lambda q: abs(q - after[2])), mark)], 2))
        return out

    def riff_options(k: int) -> list:
        """I modi di variare un riff, che ha poche note e tanti buchi: la nota si ribatte, o va su un'altra nota dell'accordo."""
        t, d, p, mark = notes[k]
        if t < keep - 1e-6 or k == len(notes) - 1:
            return []
        out = [([(t, 0.5, p, mark), (t + 0.5, d - 0.5, p, mark)], 1)] if 1.0 - 1e-6 <= d <= 2.0 + 1e-6 else []
        pcs, near = _pcs(harmony.chord_at(t)), (notes[k - 1][2], notes[k + 1][2])
        tones = [q for q in range(low, high + 1) if q % 12 in pcs and q != p and abs(q - p) <= 4 and all(0 < abs(q - n) <= 5 for n in near)]
        return out + [([(t, d, q, mark)], 1) for q in tones]

    ways = {k: options(k) for k in range(len(notes))}
    if sum(1 for w in ways.values() if w) < 4 * turn:        # piu' la sezione torna, piu' posti servono per non ripetersi
        ways = {k: w + riff_options(k) for k, w in ways.items()}
    places = [k for k, w in ways.items() if w]
    if not places:
        return notes
    want = max(1, min(len(places), int(round((total - keep) / 6.0))))
    random.Random(f"ripresa/{len(notes)}/{notes[0][2]}").shuffle(places)      # a ogni ritorno tocca ad altre note
    chosen = {places[(i + (turn - 1) * want) % len(places)] for i in range(want)}
    out, k = [], 0
    while k < len(notes):
        if k in chosen:
            new, used = rng.choice(ways[k])
            out += new
            k += used
        else:
            out.append(notes[k])
            k += 1
    return out


def sounding(texts: dict, instruments: dict) -> list:
    """Le note [(inizio, durata, MIDI, velocity)] che suonano davvero le parti 'texts' {parte: testo}, accordi compresi."""
    from st_language.midi import resolve_event_notes
    from .bigband import _events
    from .instruments import get_instrument
    out = []
    for part, text in texts.items():
        instrument = get_instrument(instruments[part])
        for e in _events(text, instrument.default_octave) or []:
            if e.kind != "rest" and e.duration > 0:
                out.extend((float(e.start), float(e.duration), n, int(e.velocity or 90)) for n in resolve_event_notes(e, instrument)[0])
    return out


def clear_text(text: str, melody: Optional[str], instrument_name: str, total: float, section=()) -> str:
    """Il testo di un accompagnamento senza le note a un semitono dal canto (scendono d'ottava o tacciono) e dentro l'estensione
    dello strumento; com'era se non c'e' niente da togliere o se il ritmo non sta sui sedicesimi.
    'section': le note di altre voci da scansare come il canto."""
    from st_language.midi import resolve_event_notes
    from .bigband import _events, _melody_notes, _on_grid, _write
    from .instruments import get_instrument
    from .soul import _clear
    instrument = get_instrument(instrument_name)
    events, sung = _events(text, instrument.default_octave), (_melody_notes(melody or "") or []) + list(section)
    if not events:
        return text
    low, high = instrument.range_low, instrument.range_high
    plain = [(float(e.start), float(e.duration), sorted(resolve_event_notes(e, instrument)[0]), int(e.velocity or 90)) for e in events if e.kind != "rest"]

    def inside(p: int) -> int:
        while p > high and p - 12 >= low:
            p -= 12
        while p < low and p + 12 <= high:
            p += 12
        return p
    made = [(t, d, sorted({inside(p) for p in n}), v) for t, d, n, v in plain if n]
    # 'inside' puo' riportare la nota scesa d'ottava accanto al canto: allora tace
    made = [(t, d, [p for p in n if low <= p <= high], v) for t, d, n, v in _clear(made, sung)]
    made = [e for e in made if e[2]]
    if made == plain:
        return text
    grid = 8 if _on_grid(made, 0.5) else 16 if _on_grid(made, 0.25) else None
    return _write(made, total, grid) if grid and made else text


def run_up(events: list, chords, scale, turn: int, total: float, sung=()) -> list:
    """Il basso [(inizio, durata, [nota], velocity)] di una sezione che torna: sull'ultimo tempo di una frase di quattro battute due
    crome per grado portano all'accordo dopo, da sotto o da sopra; a ogni ritorno in un altro punto. 'turn' 0: com'era."""
    from .bigband import _chord_at
    from .newwave import _pcs, _scale_on
    if turn < 1 or not events:
        return events
    ends = [t for t in (16.0, 8.0, 24.0, 32.0) if t < total - 1e-6] or [t for t in (4.0,) if t < total - 1e-6]
    if not ends:
        return events
    goal_at = ends[(turn - 1) % len(ends)]
    arrival = next((e[2][0] for e in sorted(events, key=lambda e: e[0]) if e[0] >= goal_at - 1e-6), None)
    if arrival is None or not any(goal_at - 1.0 - 1e-6 <= e[0] < goal_at for e in events):
        return events
    pcs = _scale_on(_pcs(_chord_at(chords, goal_at - 1.0)), sorted(pc % 12 for pc in scale))
    lowest = min(e[2][0] for e in events)
    below = [m for m in range(arrival - 5, arrival) if m % 12 in pcs and m >= lowest - 2 and m >= 28][-2:]
    above = [m for m in range(arrival + 1, arrival + 6) if m % 12 in pcs][:2][::-1]
    run = next((r for r in ((below, above) if turn % 2 else (above, below)) if len(r) == 2), None)
    if run is None:
        return events
    for k, note in enumerate(run):                           # niente tritono fra la corsa e il canto
        t = goal_at - 1.0 + 0.5 * k
        if any(n[0] < t + 0.5 - 1e-6 and t < n[0] + n[1] - 1e-6 and (n[2] - note) % 12 == 6 for n in sung):
            return events
    velocity = next(e[3] for e in events if goal_at - 1.0 - 1e-6 <= e[0] < goal_at)
    kept = [(t, min(d, goal_at - 1.0 - t) if t < goal_at - 1.0 - 1e-6 else d, n, v) for t, d, n, v in events
            if not goal_at - 1.0 - 1e-6 <= t < goal_at - 1e-6]
    return sorted(kept + [(goal_at - 1.0 + 0.5 * k, 0.5, [note], velocity) for k, note in enumerate(run)], key=lambda e: e[0])


def clear_voice(voice: str, melody: Optional[str], others: dict, instruments: dict, chords, scale, total: float,
                lifted: bool = False, blue: bool = False) -> str:
    """La seconda voce senza semitoni col gruppo (che si scrive dopo di lei) e senza tritoni col basso ('blue': i generi dove il
    tritono e' di casa li tengono). Una nota che urta va sulla piu' vicina che sta bene, sotto il tema; se non ce n'e', tace.
    'lifted': l'ultimo ritornello puo' salire d'ottava, e deve stare bene anche li'."""
    from st_language.midi import resolve_event_notes
    from .bigband import _chord_at, _events, _melody_notes, _write
    from .instruments import get_instrument
    from .newwave import _pcs
    lines, sung = _melody_notes(voice), _melody_notes(melody or "") or []
    if not lines or not chords:
        return voice
    band, bass = [], []
    for part, text in others.items():
        instrument = get_instrument(instruments[part])
        for e in _events(text, instrument.default_octave) or []:
            if e.kind == "rest" or e.duration <= 0 or getattr(e, "grace", None):
                continue
            try:
                notes = resolve_event_notes(e, instrument)[0]
            except Exception:
                continue
            (bass if part == "bass" else band).extend((float(e.start), float(e.start + e.duration), n) for n in notes)
    home = {pc % 12 for pc in scale}
    lifts = (0, 12) if lifted else (0,)

    def rubs(p: int, t: float, d: float) -> bool:
        return any(a < t + d - 1e-6 and t < b - 1e-6 and abs(p + up - n) == 1 for up in lifts for a, b, n in band + bass)

    def dark(p: int, t: float) -> bool:
        return not blue and any(a <= t + 1e-6 < b and (p - n) % 12 == 6 for a, b, n in bass)
    out, changed = [], False
    for t, d, p, v in lines:
        if not rubs(p, t, d) and not dark(p, t):
            out.append((t, d, [p], v))
            continue
        changed = True
        top = min((n[2] for n in sung if n[0] < t + d - 1e-6 and t < n[0] + n[1] - 1e-6), default=p + 4)
        pcs = _pcs(_chord_at(chords, t))
        pool = [q for q in range(max(p - 5, top - 10), top - 2) if (q % 12 in pcs or d <= 0.5 + 1e-6 and q % 12 in home)
                and not rubs(q, t, d) and not dark(q, t)]
        lowest = get_instrument(instruments["harm"]).range_low
        pool = [q for q in pool if q >= lowest]
        if pool:
            out.append((t, d, [min(pool, key=lambda q: (abs(q - p), -q))], v))
    return _write(out, total, 16) if changed and out else voice

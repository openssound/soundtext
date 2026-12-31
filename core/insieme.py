"""Quello che serve a ogni gruppo scritto a mano: le parti libere, i colpi del finale, il testo dentro l'estensione."""

import random
from typing import List, Sequence, Tuple

from .marcia import within


def spliced(first, second, half: float) -> tuple:
    """La testa di una figura e la coda di un'altra; la nota che le scavalca finisce dove comincia la coda."""
    tail = tuple(n for n in second if n[0] >= half - 1e-6)
    return (*((s, min(d, tail[0][0] - s) if tail else d, g) for s, d, g in first if s < half - 1e-6), *tail)


def tale(name: str, bank: dict, rungs: Sequence[int] = tuple(range(-3, 13))) -> tuple:
    """Le quattro figure di un tema dal vocabolario 'bank' di un genere: "a" chi comincia, "b" chi risponde, "z" chi chiude. 'name' decide
    quali figure, in che ordine tornano e il piccolo gesto che le cambia (kindred): lo stesso nome rifa' lo stesso tema."""
    rng = random.Random(f"{name}/racconto")
    first, second, close = spliced(rng.choice(bank["a"]), rng.choice(bank["a"]), 4.0), rng.choice(bank["b"]), rng.choice(bank["z"])
    up = lambda figure, by: tuple((s, d, g + by) for s, d, g in figure)
    plan = rng.choice(((first, up(first, -1), second), (first, second, first), (first, up(first, 1), up(first, 2)), (first, second, up(second, -1)), (first, up(first, 1), second)))
    return (*kindred(plan, name, rungs), close)


def with_octave(sung: list, lifted: bool) -> list:
    """Il canto da scansare: nell'ultimo ritornello sale di un'ottava, e chi accompagna non deve stare a un semitono nemmeno da li'."""
    return [*sung, *((t, d, p + 12, v) for t, d, p, v in sung)] if lifted else sung


def turned(name: str, number: int, table: Sequence):
    """La voce di 'table' che il seme 'name' sceglie; il numero della variante ne fa sentire un'altra."""
    return table[(random.Random(name).randrange(len(table)) + number) % len(table)]


def thirds(notes: list, chords, scale, low: int = 55) -> list:
    """Ogni nota del canto con la seconda voce una terza (o una quarta, o una sesta) sotto, sull'accordo se la nota pesa: [(inizio, durata, [note], forza)]."""
    from .newwave import _pcs, _scale_on
    from .rock import _span_at
    out = []
    for t, d, p, v in notes:
        pcs = _pcs(_span_at(chords, t))
        allowed = set(pcs) if d >= 1.0 or t % 1 < 1e-6 else set(_scale_on(pcs, scale))
        under = next((p - k for k in (3, 4, 5, 8, 9) if (p - k) % 12 in allowed and p - k >= low), None)
        out.append((t, d, [p] if under is None else [under, p], v))
    return out


def free_part(c: dict, part: str) -> bool:
    """La parte c'e' e non ha uno stile scelto a mano."""
    return part in c["instruments"] and not (c["parts"].get(part) or {}).get("style")


def writer(c: dict, sung, chords, total: float, stop: float, grid: int, hits: Sequence[Tuple[float, float, int]]):
    """La funzione che scrive una parte: se il brano finisce qui ('stop' prima di 'total') le note si fermano e arrivano i colpi
    [(inizio, durata, peso)] sulle note di 'final'."""
    from .bigband import _write
    from .rock import _span_at

    def line(part: str, events: list, final) -> str:
        if stop < total - 1e-6:
            events = [(t, min(d, stop - t), *more) for t, d, *more in events if t < stop - 1e-6]
            events += [(stop + t, d, final(_span_at(chords, stop)), v) for t, d, v in hits]
        events = within(events, c["instruments"][part], sung)
        return _write(events, total, grid) if events else ""
    return line


def guests(c: dict, out: dict, line, chords, sung, total: float, velocity: int) -> dict:
    """Gli strumenti che il genere non ha (un altro organico, una scelta a mano): accordi tenuti sotto il tema, mai a un semitono da lui."""
    from .newwave import _at, _pcs
    from .rock import _span_at
    from .soul import _clear
    hand = lambda span, low=57: sorted(_at(pc, low) for pc in _pcs(span)[:3])
    for part in ("comp2", "horn", "pad"):
        if part in out or not free_part(c, part):
            continue
        events, t = [], 0.0
        while t < total - 1e-6:
            stop = min(until_change(chords, t, total), (t // 4 + 1) * 4)
            events.append((t, stop - t, hand(_span_at(chords, t)), velocity))
            t = stop
        out[part] = line(part, _clear(events, sung), hand)
    return out


def until_change(chords, t: float, total: float) -> float:
    """Dove cambia l'accordo dopo 't'."""
    return min([s.start_beat for s in chords if s.start_beat > t + 1e-6] or [total])


def approach(chords, t: float, total: float, here: int, scale, low: int, high: int):
    """Il passo che porta il basso all'accordo di 't': il gradino della scala vicino alla sua fondamentale, dalla parte di 'here'. None
    se il basso e' gia' li' o il brano finisce."""
    from .newwave import _at
    from .rock import _span_at
    if t >= total - 1e-6:
        return None
    goal = min((m for m in range(low, high + 1) if m % 12 == _span_at(chords, t).root_pc), key=lambda m: (abs(m - here), m), default=_at(_span_at(chords, t).root_pc, low))
    if goal == here:
        return None
    way = range(goal - 1, goal - 3, -1) if here < goal else range(goal + 1, goal + 3)
    return next((m for m in way if m % 12 in scale and low <= m <= high and m != here), None)


def led_grip(span, before, low: int, high: int, only=None) -> List[int]:
    """Le tre voci dell'accordo nel rivolto piu' vicino a quello di prima: chi puo' resta ferma, le altre fanno un passo.
    'only': le tre note da suonare, se non sono fondamentale, terza e quinta."""
    from .newwave import _pcs
    pcs = list(only or _pcs(span)[:3])
    grips = []
    for bottom in range(low, high - 5):
        if bottom % 12 in pcs:
            grip = [bottom]
            while len(grip) < len(pcs):
                grip.append(next(m for m in range(grip[-1] + 1, grip[-1] + 13) if m % 12 in pcs))
            if grip[-1] <= high:
                grips.append(grip)
    if not grips:
        return sorted(next(m for m in range(low, low + 12) if m % 12 == pc) for pc in pcs)
    if not before:
        return min(grips, key=lambda g: abs(sum(g) / len(g) - (low + high) / 2))
    return min(grips, key=lambda g: (sum(min(abs(m - b) for b in before) for m in g) + abs(g[-1] - before[-1]) + 0.2 * abs(sum(g) / len(g) - (low + high) / 2), g))


def cell_text(names: List[str]) -> str:
    return names[0] if len(names) == 1 else "[" + " ".join(names) + "]"


def soften(notes: list, harmony) -> list:
    """Il canto senza la quarta aumentata sopra il basso (il settimo grado sull'accordo di quarta): va alla quinta o alla terza, dove
    la frase sta andando. Le note dell'accordo e i sedicesimi di passaggio restano."""
    from .newwave import _pcs
    out = []
    for k, (t, d, p, mark) in enumerate(notes):
        span = harmony.chord_at(t)
        if (p - span.root_pc) % 12 == 6 and p % 12 not in _pcs(span) and (d >= 0.5 or t % 1 < 1e-6):
            goal = notes[k + 1][2] if k + 1 < len(notes) else p - 1
            third = next((p - s for s in (2, 3) if (p - s) % 12 in _pcs(span)), p + 1)
            p = third if goal < p or p + 1 > harmony.high else p + 1
        out.append((t, d, p, mark))
    return out


def slowing(c: dict, bars: int, ring: bool) -> dict:
    """Il rallentando delle ultime tre battute di una parte a due voci: {battuta: tempo}."""
    if not ring or c["ending"] != "rallentando" or bars < 4:
        return {}
    return {bars - 3: c["bpm"] * 0.96, bars - 2: c["bpm"] * 0.9, bars - 1: c["bpm"] * 0.74}


def two_voices(low: list, high: list, bars: int, tempos=None) -> str:
    """Una chitarra a due voci, il pollice e le dita: due elenchi [(inizio, durata, note, velocity)], una battuta di quattro quarti
    alla volta. Una nota che entra prima della fine di quella prima la accorcia. 'tempos': il tempo da scrivere a inizio battuta."""
    from .chitarra import _voice
    texts, shown = [], None
    for bar in range(bars):
        t0, voices = 4.0 * bar, []
        for events in (low, high):
            mine = sorted((e for e in events if t0 - 1e-6 <= e[0] < t0 + 4.0 - 1e-6), key=lambda e: e[0])
            cut = [(t, min([d, t0 + 4.0 - t] + [x[0] - t for x in mine if x[0] > t + 1e-6][:1]), n, max(1, min(127, v)), "") for t, d, n, v in mine]
            if cut:
                voices.append(cut)
        fine = any(abs(2 * x - round(2 * x)) > 1e-6 for v in voices for e in v for x in e[:2])
        unit, grid = (0.25, "16:") if fine else (0.5, "8:")
        written = [_voice(v, t0, 4.0, unit) for v in voices]
        text = "{ " + " ; ".join(written) + " }" if len(written) > 1 else written[0] if written else ("16r" if fine else "8r")
        if tempos and bar in tempos:
            text = f"tempo={round(tempos[bar], 1):g} " + text
        texts.append((grid + " " if grid != shown else "") + text + (" |" if bar + 1 < bars else ""))
        shown = grid
    return " ".join(texts)


def kindred(tune, seed: str, rungs: Sequence[int] = tuple(range(-3, 13)), bar: float = 4.0,
            ways: Sequence[str] = ("puntato", "pari", "doppio", "volta", "unito")) -> tuple:
    """Un tema parente di 'tune' (le figure [(inizio, durata, grado)] di due battute): una scelta di ritmo e una di profilo, le stesse
    in tutte le frasi, cosi' la risposta resta la risposta di quella proposta. L'ultima nota di ogni frase non si tocca.
    'rungs': i gradini su cui si sposta una nota (nel blues i semitoni della sua scala); 'bar': i beat della battuta; 'ways': i ritmi
    ammessi (nel 6/8 solo "doppio" e "volta", che non spostano gli accenti)."""
    rng = random.Random(f"{seed}/parente")
    rhythms = rng.sample(ways, rng.choice((0, 1, 1, 2)))
    bend, spot, lean = rng.choice((0, 0, 1, -1, 2, -2)), rng.choice((.25, .5, .75)), rng.choice((1, -1))

    def move(g, by):
        at = min(range(len(rungs)), key=lambda k: abs(rungs[k] - g)) + by
        return rungs[max(0, min(len(rungs) - 1, at))] if by else g

    def shape(figure):
        notes = [list(n) for n in figure]
        for how in rhythms:
            for k in range(len(notes) - 1):
                (s, d, g), (s2, d2, g2) = notes[k], notes[k + 1]
                close = abs(s + d - s2) < 1e-6 and k + 1 < len(notes) - 1
                if how == "puntato" and close and d == d2 == 1.0 and s % 2 == 0 and s % bar + 2 <= bar:
                    notes[k][1], notes[k + 1][0], notes[k + 1][1] = 1.5, s + 1.5, .5
                elif how == "pari" and close and (d, d2) == (1.5, .5) and s % 1 == 0:
                    notes[k][1], notes[k + 1][0], notes[k + 1][1] = 1.0, s + 1.0, 1.0
                elif how == "doppio" and d == 1.0 and s % 1 == 0:
                    notes[k:k + 1] = [[s, .5, g], [s + .5, .5, move(g, 0 if lean > 0 else 1 if g2 >= g else -1)]]
                elif how == "volta" and d >= 1.5 and s % 1 == 0:
                    notes[k:k + 1] = [[s, d - .5, g], [s + d - .5, .5, move(g, lean)]]
                elif how == "unito" and close and d == d2 == .5 and s % 1 == 0:
                    notes[k:k + 2] = [[s, 1.0, g]]
                else:
                    continue
                break
        if bend and len(notes) > 2:
            at = min(range(len(notes) - 1), key=lambda k: abs(notes[k][0] - spot * notes[-1][0]))
            notes[at][2] = move(notes[at][2], bend)
        return tuple(tuple(n) for n in notes)
    return tuple(shape(f) for f in tune)


def led(notes: list, harmony, scale, lydian: bool = False, bar: float = 4.0, still=(), pull: float = 0.45, pure: float = 1.0, only=None,
        flowing: bool = False, hold: float = 1.5) -> list:
    """La melodia condotta per gradi: fra tutte le linee vicine a 'notes' [(inizio, durata, MIDI, frase-B?)] quella che salta di meno
    e ribatte solo dove ribatteva. A inizio battuta e nelle note tenute restano note dell'accordo, altrove della scala sopra quell'accordo;
    l'ultima nota non si tocca. Senza 'lydian' una nota lunga almeno 'pure' beat non sta mai in tritono con la fondamentale.
    'bar': i beat della battuta; 'still': gli indici delle note che non si spostano; 'pull': quanto pesa allontanarsi dalla nota scritta;
    'only': le classi di altezza permesse, nota per nota, al posto di quelle dell'accordo; 'hold': da che durata una nota e' tenuta; 'flowing': il canto che scorre, dove ribattere
    costa sempre (posate sull'accordo, due note diverse del tema finivano spesso sulla stessa)."""
    from .newwave import _pcs, _scale_on
    if len(notes) < 3:
        return notes
    rows = []
    for k, (t, d, p, _mark) in enumerate(notes):
        pcs = _pcs(harmony.chord_at(t))
        allowed = set(pcs) if t % bar < 1e-6 or d >= hold else set(_scale_on(pcs, scale)) | {p % 12}
        if not lydian and d >= pure:
            allowed -= {(harmony.chord_at(t).root_pc + 6) % 12} - set(pcs)
        if only is not None:
            allowed = only[k]
        near = [m for m in range(max(harmony.low, p - 4), min(harmony.high, p + 4) + 1) if m % 12 in allowed]
        rows.append([p] if k == len(notes) - 1 or k in still or not near else near)

    def jump(a: int, b: int, same: bool) -> float:
        gap = abs(a - b)
        return (0.2 if same else 1.4) if gap == 0 else 0.0 if gap <= 2 else 1.0 if gap <= 4 else 2.0 if gap <= 7 else 3.5
    best = [{m: (pull * abs(m - notes[0][2]), None) for m in rows[0]}]
    for k in range(1, len(notes)):
        want, same = notes[k][2], not flowing and notes[k][2] == notes[k - 1][2]
        best.append({m: min((cost + jump(a, m, same) + pull * abs(m - want), a) for a, (cost, _from) in best[-1].items()) for m in rows[k]})
    at, line = min(best[-1], key=lambda m: (best[-1][m][0], m)), []
    for step in reversed(best):
        line.append(at)
        at = step[at][1]
    return [(t, d, m, mark) for (t, d, _p, mark), m in zip(notes, reversed(line))]

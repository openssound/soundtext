"""Il concerto barocco dei brani rapidi: il ritornello dell'orchestra e gli episodi del solista.

Le proporzioni vengono dai concerti di primo Settecento, liberi da ogni diritto, misurati battuta per battuta: il solista va a
semicrome (due o tre note per quarto), il basso cammina a crome senza fermarsi, il clavicembalo realizza l'accordo; nel ritornello
suonano tutti, nell'episodio gli archi si diradano o tacciono. I temi nascono qui, dalla fantasia del seme.

  - il ritornello torna ogni volta in un'altra tonalita' e chiude a casa; l'episodio di mezzo passa nell'altro modo;
  - una melodia e' una cellula di una battuta che poi si ripete un gradino piu' sotto (la progressione), fino alla cadenza.

I gradi si contano sulla scala (0 = la tonica, 7 = l'ottava).
"""

import random
from typing import Dict, List, Optional

from .insieme import free_part, guests, led, until_change
from .marcia import within
from .newwave import _at, _pcs, _scale_on
from .orchestrale import _grip
from .reggae import sing
from .rock import _span_at
from .soul import _clear, _seven

CELL = 8.0
# le cellule di un quarto: (inizio, durata, gradino)
RUNS = (((0, .25, 0), (.25, .25, 1), (.5, .25, 2), (.75, .25, 1)), ((0, .25, 0), (.25, .25, -1), (.5, .25, 0), (.75, .25, 1)),
        ((0, .25, 2), (.25, .25, 1), (.5, .25, 0), (.75, .25, 1)), ((0, .25, 4), (.25, .25, 2), (.5, .25, 1), (.75, .25, 0)),
        ((0, .25, 0), (.25, .25, 2), (.5, .25, 1), (.75, .25, 3)), ((0, .25, 0), (.25, .25, 1), (.5, .25, 2), (.75, .25, 3)))
BROKEN = (((0, .25, 0), (.25, .25, 4), (.5, .25, 2), (.75, .25, 4)), ((0, .25, 4), (.25, .25, 2), (.5, .25, 0), (.75, .25, 2)),
          ((0, .25, 0), (.25, .25, 2), (.5, .25, 4), (.75, .25, 2)))
STEPS = (((0, .5, 0), (.5, .5, 1)), ((0, .5, 2), (.5, .5, 0)), ((0, .5, 0), (.5, .25, 1), (.75, .25, 2)), ((0, .5, 0), (.5, .5, 0)),
         ((0, .25, 0), (.25, .25, 1), (.5, .5, 2)))
# la testa del ritornello: una battuta che si riconosce
HEADS = (((0, .5, 7), (.5, .25, 7), (.75, .25, 8), (1, .5, 9), (1.5, .5, 7), (2, .5, 11), (2.5, .5, 9), (3, .5, 7), (3.5, .5, 4)),
         ((0, 1, 7), (1, .5, 4), (1.5, .5, 7), (2, .25, 9), (2.25, .25, 8), (2.5, .25, 7), (2.75, .25, 8), (3, 1, 9)),
         ((0, .5, 4), (.5, .5, 7), (1, .5, 7), (1.5, .25, 8), (1.75, .25, 7), (2, .5, 9), (2.5, .5, 9), (3, .5, 9), (3.5, .5, 8)),
         ((.5, .5, 7), (1, .5, 7), (1.5, .5, 7), (2, .25, 9), (2.25, .25, 8), (2.5, .25, 9), (2.75, .25, 10), (3, .5, 11), (3.5, .5, 9)),
         ((0, .5, 11), (.5, .25, 10), (.75, .25, 9), (1, .5, 8), (1.5, .5, 7), (2, .5, 9), (2.5, .25, 8), (2.75, .25, 7), (3, 1, 4)))
CLOSE = (((0, .5, 9), (.5, .5, 8), (1, .5, 7), (1.5, .5, 9), (2, 1, 8), (3, 1, 6), (4, 2, 7)),
         ((0, .25, 7), (.25, .25, 8), (.5, .25, 9), (.75, .25, 10), (1, .5, 9), (1.5, .5, 7), (2, 1, 8), (3, .5, 8), (3.5, .5, 6), (4, 2, 7)),
         ((0, .5, 5), (.5, .5, 7), (1, .5, 9), (1.5, .5, 7), (2, .5, 6), (2.5, .5, 8), (3, 1, 6), (4, 2, 7)))


# gli archi nel tutti: due battute sorelle (inizio, durata) sotto il tema, e la battuta della cadenza
TUTTI = (
    (tuple((k / 2, .5) for k in range(7)), ((0, .5), (.5, .5), (1, 1), (2, .5), (2.5, .5), (3, 1))),
    (((0, 1), (1, .5), (1.5, .5), (2, 1), (3, .5), (3.5, .5)), ((0, .5), (1, .5), (1.5, .5), (2, .5), (3, .5), (3.5, .5))),
    (((0, .5), (1, .5), (2, .5), (3, .5)), tuple((k / 2, .5) for k in range(8))),
)
CADENCE = (((0, 1), (1, 1), (2, 2)), ((0, .5), (1, 1), (2, 1.5)))


def layout(target: int, names: dict) -> list:
    """Le sezioni [(nome, ruolo, battute)]: il ritornello (il ruolo del ritornello), gli episodi (la strofa e il ponte), la cadenza."""
    r, e, m = (names["tutti"], "chorus", 8), (names["solo"], "verse", 8), (names["other"], "bridge", 8)
    body = {24: [r, e, r], 32: [r, e, m, r], 40: [r, e, r, m, r], 56: [r, e, r, m, r, e, r], 72: [r, e, r, m, r, e, e, m, r],
            104: [r, e, r, m, r, e, r, m, e, r, m, e, r]}
    return [*body[min(body, key=lambda n: abs(n + 4 - target))], (names["cadence"], "end", 4)]


def journey(sections: list, idx: int, minor: bool) -> tuple:
    """La tonalita' della sezione: (semitoni sopra quella del brano, il modo o "" se e' quello del brano)."""
    role = sections[idx][1]
    if role == "bridge":
        return (3, "major") if minor else (9, "minor")
    turns = [k for k, s in enumerate(sections) if s[1] == "chorus"]
    if role == "chorus" and idx not in (turns[0], turns[-1]):
        return (7, 5)[(turns.index(idx) - 1) % 2], ""
    if role == "verse" and sum(1 for s in sections[:idx] if s[1] == "verse") % 3 == 1:
        return 5, ""
    return 0, ""


def _spun(rng: random.Random, dense: float) -> tuple:
    """Una battuta di fantasia: quattro cellule, le corse e gli arpeggi piu' spesso quanto piu' 'dense'."""
    beats = [rng.choice(BROKEN if rng.random() < 0.4 else RUNS) if rng.random() < dense else rng.choice(STEPS) for _k in range(2)]
    order = rng.choice(((0, 0, 1, 1), (0, 1, 0, 1), (0, 0, 0, 1), (0, 1, 1, 0)))
    rise = rng.choice(((0, 1, 2, 1), (0, -1, 0, 1), (0, 0, 2, 0), (0, 2, 1, 0)))
    base = rng.choice((4, 5, 7))
    return tuple((k + s, d, base + rise[k] + g) for k in range(4) for s, d, g in beats[order[k]])


def concerto_notes(harmony_cls, chords, scale_pcs, tonic: int, total: float, bar_beats: float, range_low: int, range_high: int,
                   comfort_high: Optional[int], role: str, seed, lift: int = 0):
    """Le note [(inizio, durata, MIDI, frase-B?)] su 'chords' per 'total' beat, l'armonia usata, gli inizi delle frasi e la
    lunghezza della frase in beat. 'seed': il seme del tema per otto, piu' quante volte l'episodio e' gia' passato."""
    theme, turn = divmod(int(seed), 8)
    cells = max(1, int(round(total / CELL)))
    tutti = role in ("chorus", "loop", "end")
    rng = random.Random(f"{theme}/concerto/{'tutti' if tutti else f'{role}/{turn}'}")
    down = lambda bar, k: tuple((s, d, g - k) for s, d, g in bar)
    join = lambda a, b: (*a, *((4 + s, d, g) for s, d, g in b))
    close = rng.choice(CLOSE)
    if tutti:                                                # la testa, la sua eco, la progressione che scende, la cadenza
        head, spin = rng.choice(HEADS), _spun(rng, 0.6)
        phrase = [join(head, down(head, rng.choice((0, 1)))), join(spin, down(spin, 1)), join(down(spin, 2), down(spin, 3)), close]
    else:                                                    # il solista: due cellule, tutte e due in progressione
        one, two = _spun(rng, 0.92), _spun(rng, 0.92)
        way = rng.choice((1, 1, -1))
        phrase = [join(one, down(one, way)), join(down(one, 2 * way), two), join(down(two, 1), down(two, 2)), close]
    plan = [close if k == cells - 1 else phrase[k % 4] for k in range(cells)]
    scale = _seven(scale_pcs, tonic)
    made, harmony, *rest = sing(harmony_cls, chords, scale, tonic, total, range_low, range_high, comfort_high, plan,
                                total - 4.0 if role == "end" else total, lift, 0, role == "end")
    return (led(made, harmony, scale, pull=1.6, pure=0.25), harmony, *rest)


# ------------------------------------------------------------ l'orchestra e il basso continuo

def walking(chords, total: float, scale, sung, velocity) -> list:
    """Il basso a crome: la fondamentale, i gradi della scala verso l'accordo che arriva; mai in tritono col tema."""
    out, last = [], None
    for k in range(int(round(2 * total))):
        t = k / 2.0
        span = _span_at(chords, t)
        pcs = _pcs(span)
        ahead = _at(_span_at(chords, min(total - 0.5, (t // 4 + 1) * 4)).root_pc, 36)
        if k % 2 == 0:                                       # sul battito una nota dell'accordo, quella piu' vicina alla strada
            root = _at(span.root_pc, 36)
            wide = (k // 8 + k // 2) % 3 == 1                # ogni tanto un salto dentro l'accordo, poi si torna indietro
            goal = root if k % 8 == 0 or last is None else last + ((7 if last < 48 else -7) if wide else (2 if ahead > last else -2))
            note = min((root, root + 12 if root + 12 <= 55 else root), key=lambda m: abs(m - (last or 48))) if k % 8 == 0 else min((m for m in range(36, 61) if m % 12 in pcs and m != last), key=lambda m: (abs(m - goal), m))
        elif k % 8 in (1, 5) and (k // 8) % 2 == 0 and out[-1][2][0] % 12 == span.root_pc:       # l'ottava spezzata
            note = last + 12 if last + 12 <= 57 else last - 12 if last - 12 >= 36 else last
        else:
            inside = set(_scale_on(pcs, scale))
            step = 1 if ahead >= last else -1
            note = next((m for m in range(last + step, last + 4 * step, step) if m % 12 in inside and 36 <= m <= 60), last)
            if k % 8 in (3, 7) and note == last:
                note = last - 12 if last - 12 >= 36 else last
        if any((p - note) % 12 in (1, 6, 11) for a, d, p, _v in sung if a < t + 0.5 - 1e-6 and t < a + d - 1e-6):
            note = min((m for m in range(36, 61) if m % 12 in pcs and not any((p - m) % 12 in (1, 6, 11) for a, d, p, _v in sung if a < t + 0.5 - 1e-6 and t < a + d - 1e-6)),
                       key=lambda m: abs(m - (last or 48)), default=_at(span.root_pc, 36))
        last = note
        out.append((t, 0.5, [note], velocity(t) - (0 if k % 8 == 0 else 5 if k % 2 == 0 else 9)))
    return out


def band(c: dict, bodies: Dict[str, str], chords, role: str, scale_pcs, tonic: int, total: float, level: str, turn: int = 0,
         last_chorus: bool = False, fill_last: bool = True, crash: bool = False, ring: bool = False, opened: bool = False) -> Dict[str, str]:
    """Gli archi, il clavicembalo e il basso di una sezione. 'ring': il brano finisce qui, sulla cadenza larga."""
    from .bigband import _melody_notes, _write
    sung = _melody_notes(bodies.get("melody") or "") or []
    scale, tutti = _seven(scale_pcs, tonic), role in ("chorus", "end", "loop")
    down = {"light": 6, "normal": 3}.get(level, 0)
    stop, out = total - 4.0 if ring else total, {}

    def line(part: str, events: list, final) -> str:
        if ring:
            events = [(t, min(d, stop - t), n, v) for t, d, n, v in events if t < stop - 1e-6] + [(stop, 4.0, final(_span_at(chords, stop)), 92 - down)]
        events = within(events, c["instruments"][part], sung)
        return _write(events, total, 8) if events else ""
    force = lambda t: (88 if tutti else 76) - down
    if free_part(c, "bass"):
        out["bass"] = line("bass", walking(chords, total, scale, sung, force), lambda span: [_at(span.root_pc, 36)])
    if free_part(c, "comp"):                                 # gli archi: nel tutti le crome col basso, negli episodi rintocchi, e una frase di silenzio
        song = random.Random(f"{c['seeds']['comp']}/concerto")
        ways, blows, cadence = song.sample(("rintocchi", "levare", "tenute"), 3), song.sample(TUTTI, 3), song.choice(CADENCE)
        way = ways[(turn + (role == "bridge")) % 3]          # ogni episodio ha il suo accompagnamento, ogni ritornello il suo passo
        events: List[tuple] = []
        for bar in range(int(round(total / 4.0))) if tutti else ():
            for s, d in cadence if bar % 8 == 7 else blows[turn % 3][bar % 2]:
                t = 4.0 * bar + s
                events.append((t, d, _grip(_span_at(chords, t), scale, 55), force(t) - (0 if s == 0 else 4 if s % 1 == 0 else 8)))
        for beat in range(int(round(total))):
            grip = _grip(_span_at(chords, float(beat)), scale, 55)
            if tutti:
                break
            if beat % 16 < 8 and role == "verse" and turn % 2 == 0:
                continue                                     # il solista col solo basso continuo
            elif way == "rintocchi" and beat % 2 == 0:
                events.append((float(beat), 0.5, grip, 66 - down))
            elif way == "levare":
                events.append((beat + 0.5, 0.5, grip, 62 - down))
            elif way == "tenute" and beat % 2 == 0:
                events.append((float(beat), min(2.0, until_change(chords, float(beat), total) - beat), grip, 60 - down))
        out["comp"] = line("comp", _clear(events, sung), lambda span: _grip(span, scale, 55)) if events or ring else ""
    if free_part(c, "comp2"):                                # il clavicembalo: l'accordo sul battito, e spezzato dove il solista e' solo
        events = []
        for k in range(int(round(2 * total))):
            t = k / 2.0
            grip = _grip(_span_at(chords, t), scale, 57)
            if (tutti or role == "bridge") and (k // 8) % 4 == 2:         # la terza battuta della frase si apre in arpeggio
                events.append((t, 0.5, grip if k % 8 == 0 else [grip[(0, 1, 2, 1)[k % 4] % len(grip)]], 68 - down - (0 if k % 8 == 0 else 7)))
            elif tutti or role == "bridge":
                if k % 2 == 0:
                    events.append((t, 0.5 if k % 4 else 1.0, grip, 70 - down - (0 if k % 8 == 0 else 6)))
            else:
                events.append((t, 0.5, grip if k % 4 == 0 else [grip[(k % 4) % len(grip)]], 66 - down - (0 if k % 8 == 0 else 7)))
        out["comp2"] = line("comp2", _clear(events, sung), lambda span: _grip(span, scale, 57))
    return guests(c, out, line, chords, sung, total, 60 - down)

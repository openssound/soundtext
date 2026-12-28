"""Il folk d'autore dei brani rapidi: una voce che racconta, la chitarra a pizzico e poco altro.

I modelli sono le ballate e i canti tradizionali, senza autore: strofe di quattro versi che salgono e tornano a casa, melodie quasi
tutte su cinque note, il settimo grado abbassato, il ritornello che apre un poco piu' in alto. Se ne prendono la forma e il modo di
muoversi; le frasi sono scritte qui.

  - quante note, quanto lunghe e quanto sotto la tonica viene da duecentosessanta canti e arie tradizionali misurati: quasi una nota e
    mezza per battito, poche note tenute, e i versi che scendono fino alla quinta sotto prima di tornare a casa;
  - la chitarra accompagna a due voci: il pollice alterna due bassi, le dita rispondono in levare; nel ritornello passa al plettro;
  - il gruppo entra un poco alla volta: il contrabbasso dalla seconda strofa, le spazzole dal primo ritornello;
  - fra un verso e l'altro risponde l'armonica (o il violino), che nell'intermezzo prende il tema.

I gradi si contano sulla scala di sette note (0 = la tonica, 7 = l'ottava).
"""

import random
from typing import Dict, List, Optional

from .insieme import free_part, kindred, led, slowing, two_voices, until_change, writer
from .newwave import _at, _pcs, _settle
from .reggae import sing
from .rock import _span_at
from .soul import _clear, _seven

CELL = 8.0

# le strofe: quattro versi di due battute; la levata del verso dopo sta in fondo a quello prima
VERSES = (
    (((0, 1, 0), (1, .5, 1), (1.5, .5, 2), (2, 1, 4), (3, .5, 4), (3.5, .5, 2), (4, .5, 4), (4.5, .5, 5), (5, 1, 4), (6, 1.5, 2), (7.5, .5, 1)),
     ((0, 1, 2), (1, .5, 1), (1.5, .5, 0), (2, .5, -2), (2.5, .5, -3), (3, 1, -2), (4, .5, 0), (4.5, .5, 1), (5, 1.5, 1), (7, .5, 1), (7.5, .5, 2)),
     ((0, 1, 4), (1, .5, 4), (1.5, .5, 5), (2, 1, 7), (3, .5, 5), (3.5, .5, 4), (4, .5, 5), (4.5, .5, 4), (5, 1, 2), (6, 1.5, 4), (7.5, .5, 2)),
     ((0, 1, 1), (1, .5, 2), (1.5, .5, 1), (2, 1, 0), (3, .5, -2), (3.5, .5, -3), (4, .5, -2), (4.5, 2.5, 0))),
    (((.5, .5, 4), (1, .5, 4), (1.5, .5, 2), (2, .5, 4), (2.5, .5, 5), (3, 1, 4), (4, .5, 2), (4.5, .5, 1), (5, 1, 2), (7, .5, 2), (7.5, .5, 1)),
     ((0, 1, 0), (1, .5, 0), (1.5, .5, 1), (2, .5, 2), (2.5, .5, 0), (3, 1, -2), (4, .5, -3), (4.5, .5, -2), (5, 1, 0), (7, .5, 2), (7.5, .5, 4)),
     ((0, 1, 7), (1, .5, 5), (1.5, .5, 4), (2, .5, 5), (2.5, .5, 4), (3, 1, 2), (4, .5, 1), (4.5, .5, 2), (5, 1, 4), (7, .5, 2), (7.5, .5, 1)),
     ((0, 1, 0), (1, .5, 1), (1.5, .5, 2), (2, .5, 1), (2.5, .5, 0), (3, 1, -2), (4, .5, -3), (4.5, .5, -2), (5, 2, 0))),
    (((0, 1.5, 7), (1.5, .5, 5), (2, .5, 4), (2.5, .5, 5), (3, 1, 4), (4, .5, 2), (4.5, .5, 1), (5, 1, 2), (6, .5, 0), (6.5, .5, 1), (7, 1, 2)),
     ((0, 1.5, 4), (1.5, .5, 2), (2, .5, 1), (2.5, .5, 0), (3, 1, 1), (4, .5, 0), (4.5, .5, -2), (5, 1, -3), (7, .5, -3), (7.5, .5, -2)),
     ((0, 1.5, 0), (1.5, .5, 2), (2, .5, 4), (2.5, .5, 5), (3, 1, 7), (4, .5, 5), (4.5, .5, 4), (5, 1, 2), (6, .5, 4), (6.5, .5, 2), (7, 1, 1)),
     ((0, 1.5, 0), (1.5, .5, 1), (2, .5, 2), (2.5, .5, 1), (3, 1, 0), (4, .5, -2), (4.5, .5, -3), (5, 2, 0))),
    (((0, .5, 0), (.5, .5, 0), (1, .5, 2), (1.5, .5, 4), (2, .5, 2), (2.5, .5, 1), (3, 1, 0), (4, .5, 1), (4.5, .5, 2), (5, 1, 1), (7, .5, -3), (7.5, .5, -2)),
     ((0, .5, 0), (.5, .5, 0), (1, .5, 2), (1.5, .5, 4), (2, .5, 5), (2.5, .5, 4), (3, 1, 2), (4, .5, 4), (4.5, .5, 5), (5, 1, 4), (7, 1, 4)),
     ((0, .5, 7), (.5, .5, 7), (1, .5, 5), (1.5, .5, 4), (2, .5, 5), (2.5, .5, 4), (3, 1, 2), (4, .5, 1), (4.5, .5, 2), (5, 1, 4), (7, .5, 2), (7.5, .5, 1)),
     ((0, .5, 0), (.5, .5, 1), (1, .5, 2), (1.5, .5, 1), (2, .5, 0), (2.5, .5, -2), (3, 1, -3), (4, .5, -2), (4.5, 2.5, 0))),
    (((0, 1.5, 2), (1.5, .5, 4), (2, 1, 4), (3, .5, 2), (3.5, .5, 1), (4, 1, 0), (5, .5, 1), (5.5, .5, 0), (6, 1, -2), (7, .5, -3), (7.5, .5, -2)),
     ((0, 1.5, 0), (1.5, .5, 2), (2, 1, 4), (3, .5, 5), (3.5, .5, 4), (4, 1, 2), (5, .5, 1), (5.5, .5, 2), (6, 1, 4)),
     ((0, 1.5, 7), (1.5, .5, 7), (2, 1, 5), (3, .5, 4), (3.5, .5, 2), (4, 1, 4), (5, .5, 5), (5.5, .5, 4), (6, 1, 2), (7, .5, 1), (7.5, .5, 2)),
     ((0, 1.5, 4), (1.5, .5, 2), (2, 1, 1), (3, .5, 0), (3.5, .5, -2), (4, .5, -3), (4.5, .5, -2), (5, 2, 0))),
)
# i ritornelli: due versi, ripetuti con un'altra chiusa
REFRAINS = (
    (((0, 1.5, 7), (1.5, .5, 7), (2, 1, 7), (3, .5, 8), (3.5, .5, 7), (4, 1.5, 9), (5.5, .5, 8), (6, 1, 7), (7, .5, 5), (7.5, .5, 7)),
     ((0, 1, 5), (1, .5, 7), (1.5, .5, 5), (2, 1, 4), (3, .5, 2), (3.5, .5, 4), (4, 1, 5), (5, 2, 4), (7.5, .5, 4)),
     ((0, 1, 5), (1, .5, 4), (1.5, .5, 2), (2, 1, 4), (3, .5, 2), (3.5, .5, 1), (4, 1, -2), (5, 2, 0))),
    (((0, 1.5, 4), (1.5, .5, 5), (2, 1.5, 7), (3.5, .5, 7), (4, 1, 9), (5, .5, 7), (5.5, .5, 5), (6, 1.5, 4), (7.5, .5, 4)),
     ((0, 1.5, 5), (1.5, .5, 7), (2, 1.5, 9), (3.5, .5, 9), (4, .5, 8), (4.5, .5, 7), (5, 1.5, 8), (7, .5, 8), (7.5, .5, 9)),
     ((0, 1.5, 7), (1.5, .5, 5), (2, .5, 4), (2.5, .5, 2), (3, 1, 1), (4, .5, 2), (4.5, .5, 1), (5, 2, 0))),
    (((0, .5, 7), (.5, 1, 9), (1.5, .5, 8), (2, 1, 7), (3, .5, 5), (3.5, .5, 7), (4, .5, 5), (4.5, 1, 7), (5.5, .5, 5), (6, 1.5, 4), (7.5, .5, 4)),
     ((0, .5, 5), (.5, 1, 7), (1.5, .5, 5), (2, .5, 4), (2.5, .5, 5), (3, 1, 4), (4, .5, 2), (4.5, .5, 1), (5, 1, 2), (6, 1.5, 1), (7.5, .5, 1)),
     ((0, .5, 2), (.5, 1, 4), (1.5, .5, 2), (2, .5, 1), (2.5, .5, 2), (3, 1, 1), (4, .5, -2), (4.5, .5, -3), (5, 2, 0))),
    (((0, 2, 7), (2, .5, 7), (2.5, .5, 5), (3, .5, 4), (3.5, .5, 5), (4, 1.5, 7), (5.5, .5, 5), (6, 1, 4), (7, .5, 5), (7.5, .5, 7)),
     ((0, 2, 9), (2, .5, 9), (2.5, .5, 8), (3, .5, 7), (3.5, .5, 8), (4, 1, 9), (5, 2, 7)),
     ((0, 1.5, 4), (1.5, .5, 5), (2, .5, 4), (2.5, .5, 2), (3, 1, 1), (4, .5, -2), (4.5, .5, 1), (5, 2, 0))),
)
LAST = (((0, 1, 4), (1, 1, 2), (2, 1, 1), (3, 1, 0), (4, 4, 0)), ((0, 1.5, 7), (1.5, .5, 5), (2, 2, 4), (4, 1, 2), (5, 1, 1), (6, 2, 0)))

# le dita (sopra due bassi alternati): (inizio, durata, voce)
PICKS = (
    ((.5, .5, 2), (1.5, .5, 1), (2.5, .5, 2), (3.5, .5, 1)), ((0, 1, 2), (1.5, .5, 1), (2.5, .5, 2), (3, .5, 0), (3.5, .5, 1)),
    ((.5, .5, 0), (1, .5, 1), (1.5, .5, 2), (2.5, .5, 1), (3, .5, 2), (3.5, .5, 1)), ((.5, 1, 2), (1.5, .5, 0), (2.5, 1, 1), (3.5, .5, 2)),
)
# il plettro del ritornello: (inizio, durata, forza)
STRUMS = (((0, 1, 6), (1, .5, 0), (1.5, .5, -6), (2.5, .5, 0), (3, .5, 2), (3.5, .5, -6)), ((0, 1.5, 6), (1.5, .5, -4), (2, 1, 2), (3, .5, 0), (3.5, .5, -6)),
          ((0, 1, 6), (1, .5, 0), (1.5, .5, -6), (2, 1, 2), (3, .5, 0), (3.5, .5, -6)))


def layout(target: int, names: dict) -> list:
    """Le sezioni [(nome, ruolo, battute)]: due strofe, il ritornello, l'intermezzo."""
    v, c, s = (names["verse"], "verse", 8), (names["chorus"], "chorus", 8), (names["between"], "solo", 8)
    body = {24: [v, c], 32: [v, v, c], 40: [v, c, v, c], 48: [v, v, c, v, c], 56: [v, v, c, s, v, c], 80: [v, v, c, v, c, s, v, v, c],
            112: [v, v, c, v, v, c, s, v, v, c, s, v, c]}
    return [(names["intro"], "intro", 4), *body[min(body, key=lambda n: abs(n - target))], (names["end"], "end", 4)]


def ballad_song(harmony_cls, chords, scale_pcs, tonic: int, total: float, bar_beats: float, range_low: int, range_high: int,
                comfort_high: Optional[int], role: str, seed, lift: int = 0):
    """Le note [(inizio, durata, MIDI, frase-B?)] su 'chords' per 'total' beat, l'armonia usata, gli inizi delle frasi e la
    lunghezza della frase in beat. 'seed': il seme del tema per otto, piu' quante volte la strofa e' gia' passata."""
    theme, turn = divmod(int(seed), 8)
    cells = max(1, int(round(total / CELL)))
    verse = kindred(random.Random(f"{theme}/folk/strofa").choice(VERSES), f"{theme}/folk/strofa")
    refrain = kindred(random.Random(f"{theme}/folk/ritornello").choice(REFRAINS), f"{theme}/folk/ritornello")
    if role == "end" and cells < 4:
        plan = [random.Random(f"{theme}/folk/fine").choice(LAST)] * cells
    elif role in ("chorus", "loop"):
        plan = [refrain[2] if k == cells - 1 else refrain[k % 2] for k in range(cells)]
    else:
        plan = [verse[3] if k == cells - 1 else verse[k % 4] for k in range(cells)]
    made, harmony, *rest = sing(harmony_cls, chords, _seven(scale_pcs, tonic), tonic, total, range_low, range_high, comfort_high, plan,
                total - 4.0 if role == "end" else total, lift, turn if role in ("verse", "solo") else 0, role == "end")
    return (led(made, harmony, _seven(scale_pcs, tonic), pure=0.5), harmony, *rest)


# ------------------------------------------------------------ il gruppo

def _frets(span, low: int = 52) -> List[int]:
    pcs = _pcs(span)[:3]
    return sorted(_at(pc, low) for pc in pcs)


def picking(chords, bars: int, figures, velocity: int, sung, ring: bool, tempos) -> str:
    """Il pollice alterna fondamentale e quinta, le dita rispondono."""
    low, high = [], []
    for bar in range(bars):
        t0 = 4.0 * bar
        if ring and bar == bars - 1:
            span = _span_at(chords, t0)
            low.append((t0, 4.0, [_at(span.root_pc, 40)], velocity))
            high.append((t0, 4.0, [*_frets(span), _at(span.root_pc, 64)], velocity - 8))
            continue
        for beat in range(4):
            span = _span_at(chords, t0 + beat)
            root, fifth = _at(span.root_pc, 40), (span.root_pc + 7) % 12
            other = _at(fifth, 40) if fifth in _pcs(span) else root
            fresh = beat == 0 or _span_at(chords, t0 + beat - 1) is not span
            low.append((t0 + beat, 1.0, [root if beat % 2 == 0 and (beat == 0 or fresh) else other if beat == 2 else _frets(span)[0] if beat % 2 else root],
                        velocity - (0 if beat % 2 == 0 else 7)))
        for s, d, k in figures[bar % len(figures)]:
            high.append((t0 + s, d, [_at(_frets(_span_at(chords, t0 + s))[k], 57)], velocity - 8 + (3 if s in (0, 2.5) else 0)))
    return two_voices(_clear(low, sung), _clear(high, sung), bars, tempos)


def strumming(chords, total: float, figure, velocity: int) -> list:
    out = []
    for bar in range(int(round(total / 4.0))):
        for s, d, force in figure:
            t = 4.0 * bar + s
            span = _span_at(chords, t)
            notes = [_at(span.root_pc, 40), *_frets(span, 50), _at(span.root_pc, 62)] if s in (0, 2) else [*_frets(span, 52), _at(span.root_pc, 62)]
            out.append((t, min(d, until_change(chords, t, total) - t), sorted(set(notes)), velocity + force))
    return out


def reply(chords, sung, total: float, scale, seed: str, velocity: int) -> list:
    """L'armonica: in fondo ai versi lunghi, tre o quattro note che scendono sull'accordo."""
    from .bigband import _gaps
    rng, out = random.Random(f"{seed}/risposta"), []
    for a, b in _gaps([(t, min(d, 1.5), p, v) for t, d, p, v in sung], total, 4.0):
        if b - a < 1.5 or a % 8 < 4:
            continue
        steps = rng.choice(((2, 1, 0), (4, 2, 1), (0, 1, 2), (2, 4, 2)))
        top = _at(_span_at(chords, a).root_pc, 62)
        pool = [m for m in range(62, 85) if m % 12 in scale]
        at = min(range(len(pool)), key=lambda k: abs(pool[k] - top))
        for k, g in enumerate(steps):
            t, d = a + k / 2.0, 0.5 if k < 2 else min(2.0, b - a - 1.0)
            if d > 0 and t + d <= b + 1e-6:
                out.append((t, d, [_settle(pool[min(len(pool) - 1, at + g)], _pcs(_span_at(chords, t)), scale, 60, 84, k == 2)], velocity - 4 * (k < 2)))
    return out


def brushes(bars: int, full: bool, velocity: int, ring: bool) -> dict:
    cells = {}
    for bar in range(bars - (1 if ring else 0)):
        for k in range(8):
            slot = 16 * bar + 2 * k
            if k in (2, 6):
                cells[slot] = (2, "snare", velocity - 14 if full else velocity - 26)
            elif k == 0 or k == 4 and full:
                cells[slot] = (2, "[kick hihat]" if full else "kick", velocity - 8)
            elif full:
                cells[slot] = (2, "hihat", velocity - 30 + (6 if k % 2 == 0 else 0))
    if ring:
        cells[16 * (bars - 1)] = (4, "[kick ride]", velocity - 14)
    return cells


def band(c: dict, bodies: Dict[str, str], chords, role: str, scale_pcs, tonic: int, total: float, level: str, turn: int = 0,
         last_chorus: bool = False, fill_last: bool = True, crash: bool = False, ring: bool = False, opened: bool = False) -> Dict[str, str]:
    """Le parti riscritte di una sezione; "" se la parte tace. 'ring': il brano finisce qui, sull'accordo lasciato suonare."""
    from .bigband import _melody_notes
    from .metal import _write as _write_cells
    scale, bars = _seven(scale_pcs, tonic), int(round(total / 4.0))
    sung = _melody_notes(bodies.get("melody") or "") or []
    loud = role in ("chorus", "loop")
    down = {"light": 6, "normal": 2}.get(level, 0) + (0 if loud else 4)
    early = role == "intro" or role == "verse" and not turn and not opened      # la prima strofa e' voce e chitarra
    line = writer(c, sung, chords, total, total - 4.0 if ring else total, 8, ((0.0, 4.0, 80),))
    out: Dict[str, str] = {}
    if free_part(c, "comp"):
        song = random.Random(f"{c['seeds']['comp']}/folk")
        figures, strum = song.sample(PICKS, 2), song.choice(STRUMS)
        if loud:
            out["comp"] = line("comp", _clear(strumming(chords, total, strum, 80 - down), sung), lambda span: [_at(span.root_pc, 40), *_frets(span)])
        else:
            out["comp"] = picking(chords, bars, figures if turn % 2 == 0 else figures[::-1], 86 - down, sung, ring, slowing(c, bars, ring))
    if free_part(c, "comp2"):                                # la seconda chitarra (o la fisarmonica): accordi larghi, dalla seconda strofa
        events = []
        if not early:
            t = 0.0
            while t < total - 1e-6:
                stop = min(until_change(chords, t, total), t + 4.0)
                events.append((t, stop - t, _frets(_span_at(chords, t), 59), 68 - down))
                t = stop
        out["comp2"] = line("comp2", _clear(events, sung), lambda span: _frets(span, 59)) if events else ""
    if free_part(c, "bass"):
        events = []
        for t in range(0, int(round(total)), 2):
            span = _span_at(chords, float(t))
            fifth = (span.root_pc + 7) % 12
            half = t % 4 and _span_at(chords, t - 2.0) is span and fifth in _pcs(span) \
                and not any((p - fifth) % 12 == 6 for s, d, p, _v in sung if s < t + 2 and s + d > t)      # la voce non sta in tritono col basso
            events.append((float(t), 2.0, [_at(fifth if half else span.root_pc, 28 if half else 31)], 88 - down - (6 if t % 4 else 0)))
        out["bass"] = "" if early else line("bass", events, lambda span: [_at(span.root_pc, 28)])
    if free_part(c, "horn"):
        events = reply(chords, sung, total, scale, f"{c['seeds']['horn']}/{role}/{turn}", 80 - down) if role in ("verse", "chorus") else []
        if role == "intro":                                  # il motivo della strofa, annunciato
            tune = random.Random(f"{c['seeds']['horn']}/folk").choice(LAST)
            home = _at(tonic, 62)
            events = [(8.0 * (bars // 2 - 1) + s, d, [_settle(home + 12 * (g // 7) + sorted((p - tonic) % 12 for p in scale)[g % 7],
                       _pcs(_span_at(chords, 8.0 * (bars // 2 - 1) + s)), scale, 60, 84, d >= 1)], 76 - down) for s, d, g in tune]
        out["horn"] = line("horn", _clear(events, sung), lambda span: [_at(span.root_pc, 67)]) if events else ""
    if free_part(c, "drums"):
        cells = {} if early or role == "verse" and not opened else brushes(bars, loud or role == "solo" and turn > 0, 84 - down, ring)
        out["drums"] = _write_cells(cells, bars) if cells else ""
    return out

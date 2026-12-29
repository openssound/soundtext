"""Il gruppo dello swing e la ritmica della big band: il basso che cammina, la chitarra in quattro, il pianoforte che punteggia.

- la prima A respira in due (fondamentale e quinta), poi, anche sotto gli assoli, il contrabbasso cammina: note dell'accordo, e un passo verso l'accordo dopo;
- la chitarra batte i quattro tempi, corta e piano, con l'accento sul due e sul quattro; il pianoforte mette pochi accordi senza
  fondamentale, con una figura di due battute che cambia a ogni giro;
- i fiati dello swing tacciono la prima volta, poi rispondono al tema; sotto l'assolo ripetono un riff corto.

Prima il pianoforte suonava basso e accordo a crome come in una marcia e ogni A era la copia della prima.
"""

import random
from typing import Dict, List

from .insieme import free_part, led_grip, writer
from .newwave import _at, _pcs
from .rock import _span_at
from .soul import _clear, _seven, _voicing

# il pianoforte: (inizio, durata) su due battute
PIANO = (((0.0, 0.5), (1.5, 1.5), (4.5, 0.5), (6.0, 1.0)), ((0.0, 1.0), (2.5, 0.5), (5.5, 1.0)), ((1.0, 0.5), (1.5, 1.0), (5.5, 0.5), (6.5, 1.0)),
         ((0.0, 0.5), (2.5, 1.0), (4.0, 0.5), (5.5, 1.5)))
RIFFS = (((0.5, 0.5), (1.5, 0.5), (2.5, 1.0)), ((0.0, 0.5), (1.5, 0.5), (4.0, 0.5), (5.5, 1.0)), ((2.5, 0.5), (3.0, 0.5), (4.5, 1.0)))


def walk(chords, total: float, scale, seed, velocity: int, two: bool = False, sung=()) -> list:
    """Il contrabbasso: in due, o un passo per tempo; l'ultimo tempo prima di un accordo nuovo gli arriva accanto."""
    rng, out, prev = random.Random(f"{seed}/passi"), [], 36
    for beat in range(int(round(total))):
        span, before = _span_at(chords, float(beat)), _span_at(chords, beat - 0.01) if beat else None
        after = _span_at(chords, beat + 1.0) if beat + 1 < total - 1e-6 else span
        tones = [p for p in range(28, 53) if p % 12 in _pcs(span)]
        roots = [p for p in tones if p % 12 == span.root_pc]
        if two:
            if beat % 2:
                continue
            fifth = (span.root_pc + 7) % 12
            note = min(roots if beat % 4 == 0 or span is not _span_at(chords, beat - 2.0) or fifth not in _pcs(span) else [p for p in tones if p % 12 == fifth],
                       key=lambda p: (abs(p - prev), p))
            out.append((float(beat), 2.0, [note], velocity - (0 if beat % 4 == 0 else 6)))
        else:
            if span is not before:
                note = min(roots, key=lambda p: (abs(p - prev), p))
            elif after is not span:                          # il passo verso la fondamentale dopo
                goal = min((p for p in range(28, 53) if p % 12 == after.root_pc), key=lambda p: (abs(p - prev), p))
                near = [goal + s for s in ((-1, 1, 2, -2) if rng.random() < 0.4 else (2, -2, 1, -1)) if 28 <= goal + s <= 52]
                voice = [n[2] for n in sung if n[0] < beat + 1 - 1e-6 and beat < n[0] + n[1] - 1e-6]
                calm = [p for p in near if not any((v - p) % 12 in (1, 6, 11) for v in voice)]           # ne' tritono ne' semitono col canto
                note = next((p for p in calm if p != prev and (p % 12 in scale or abs(p - goal) == 1)), None)
                if note is None:
                    note = min((p for p in tones if p != prev), key=lambda p: abs(p - goal))
            else:
                climb = 1 if prev < 36 or prev < 44 and rng.random() < 0.6 else -1
                note = min((p for p in tones if p != prev), key=lambda p: (abs(p - prev - 4 * climb), p))
            out.append((float(beat), 1.0, [note], velocity - (0 if beat % 4 in (0, 2) else 4)))
        prev = note
    return out


def four(chords, total: float, velocity: int) -> list:
    """La chitarra ritmica: quattro accordi corti per battuta, tre note strette nel rivolto piu' vicino a quello di prima; il due e
    il quattro piu' forti."""
    out, grip, before = [], None, None
    for b in range(int(round(total))):
        span = _span_at(chords, float(b))
        if span is not before:
            pcs = _pcs(span)
            grip, before = led_grip(span, grip, 50, 67, pcs[1:4] if len(pcs) > 3 else None), span
        out.append((float(b), 0.5, grip, velocity + (6 if b % 2 else 0)))
    return out


def punctuate(chords, total: float, figure, velocity: int, low: int = 55) -> list:
    """Il pianoforte: la figura di due battute, e sempre l'accordo di chi suona in quel momento."""
    out = []
    for cell in range(int(round(total / 8.0)) or 1):
        for s, d in figure:
            t = 8.0 * cell + s
            if t < total - 1e-6:
                end = min([x.start_beat for x in chords if x.start_beat > t + 1e-6] + [t + d, total])
                out.append((t, max(0.5, end - t), _voicing(_span_at(chords, t), low), velocity - (0 if s % 1 else 5)))
    return out


def _home(span) -> list:
    """L'accordo finale: la triade dalla fondamentale; la sesta la aggiunge core.quicksong (il colore finale del genere)."""
    root = _at(span.root_pc, 48)
    return [root, root + (span.third or 4), root + 7]


def band(c: dict, bodies: Dict[str, str], chords, role: str, scale_pcs, tonic: int, total: float, level: str, turn: int = 0,
         last_chorus: bool = False, fill_last: bool = True, crash: bool = False, ring: bool = False, opened: bool = False) -> Dict[str, str]:
    """Le parti riscritte di una sezione; "" se la parte tace. 'ring': il brano finisce qui, coi due colpi. La batteria resta la sua."""
    from .bigband import _gaps, _melody_notes, brass_part
    big, scale = c["genre"] == "bigband", _seven(scale_pcs, tonic)
    sung = _melody_notes(bodies.get("melody") or "") or []
    down = {"light": 5, "normal": 2}.get(level, 0) + (4 if role == "verse" and not turn else 0)
    line = writer(c, sung, chords, total, total - 4.0 if ring else total, 8, ((0.0, 4.0, 84),) if c["genre"] == "jazz" else ((0.0, 0.5, 100), (1.5, 1.0, 106)))
    out: Dict[str, str] = {}
    lap = turn + (1 if role in ("solo", "end") else 0)
    start = lambda part, pool: pool[(random.Random(f"{c['seeds'][part]}/swing").randrange(len(pool)) + lap) % len(pool)]

    if free_part(c, "bass"):
        # il primo tema in due, poi si cammina; con la terza variante dell'accompagnamento anche il primo ponte resta in due
        two = not big and not turn and (role == "verse" or role == "bridge" and (c.get("variants") or (0, 0))[1] == 3)
        out["bass"] = line("bass", walk(chords, total, scale, f"{c['seeds']['bass']}/{role}/{turn}", 98 - down, two, sung), lambda span: [_at(span.root_pc, 28)])
    if free_part(c, "comp") and not (role == "solo" and not big):
        if "Guitar" in c["instruments"]["comp"]:
            events = four(chords, total, 80 - down)
        else:
            events = punctuate(chords, total, start("comp", PIANO), 86 - down)
        out["comp"] = line("comp", _clear(events, sung), _home if c["genre"] in ("jazz", "swing") else lambda span: _voicing(span, 52))
    if free_part(c, "comp2"):
        if big and sung and role not in ("intro", "solo"):   # il pianoforte della big band: due tocchi nei buchi del tema
            figure = ((0.5, 0.5), (1.0, 0.5)) if lap % 2 else ((0.0, 0.5), (1.5, 0.5))
            events = [(a + s, d, _voicing(_span_at(chords, a + s), 64), 84 - down) for a, b in _gaps(sung, total, 4.0) for s, d in figure if a + s + d <= b + 1e-6]
        else:
            events = punctuate(chords, total, start("comp2", PIANO), 78 - down, 60)
        out["comp2"] = line("comp2", _clear(events, sung), lambda span: _voicing(span, 57)) if events else ""
    if c["genre"] == "swing" and bodies.get("melody"):       # il canto respira: gli accenti piu' lontani dalla media
        from .reggae import with_accents
        out["melody"] = with_accents(bodies["melody"], 1.9)
    if free_part(c, "horn") and not big:
        events: List[tuple] = []
        if role == "solo":
            riff = start("horn", RIFFS)
            events = [(8.0 * k + s, d, _voicing(_span_at(chords, 8.0 * k + s), 60), 78 - down) for k in range(int(total // 8)) for s, d in riff]
        elif role == "bridge" and turn:
            events = [(x.start_beat, min(x.duration_beats, total - x.start_beat), _voicing(x, 58), 70 - down) for x in chords if x.start_beat < total - 1e-6]
        elif role == "chorus" or role == "verse" and turn or role == "end":
            made = brass_part("chorus", bodies.get("melody"), chords, total, 4.0, f"{c['seeds']['horn']}/{lap}")
            events = [(t, d, [p for p in n], v - 18) for t, d, n, v in _chords_in(made[0])] if made else []
        out["horn"] = line("horn", _clear(events, sung), lambda span: _voicing(span, 60)) if events else ""
    return out


def _chords_in(text: str) -> list:
    """Gli accordi di un testo scritto da brass_part: [(inizio, durata, note, velocity)]."""
    from st_language.midi import resolve_event_notes
    from .bigband import _events
    from .instruments import get_instrument
    brass = get_instrument("Brass_Section")
    return [(float(e.start), float(e.duration), list(resolve_event_notes(e, brass)[0]), int(e.velocity or 90)) for e in _events(text) or [] if e.kind != "rest"]

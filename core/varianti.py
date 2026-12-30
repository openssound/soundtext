"""Il codice di un brano rapido: il seme e cinque numeri, «12345-2-0-3-1-4».

I cinque numeri scelgono una variante di forma, di accompagnamento e basso, di batteria, di strumenti e giri di accordi, di tema. Un
codice di quattro numeri ha il tema di sempre. Zero vuol dire quella che sceglie il seme da solo: un seme senza numeri da' il brano di sempre. Le varianti stanno in core.varianti_dati e si
applicano dopo che il gruppo del genere ha scritto le sue parti:

  - la forma cambia l'ordine delle sezioni, mai quante battute dura il brano;
  - accompagnamento e basso risuonano le stesse note con un'altra figura; le battute dove il gruppo tace, si ferma o chiude restano;
  - la batteria cambia la battuta di base e tiene gli stacchi, i fill e il piatto che il gruppo sta suonando;
  - il tema racconta in un altro modo le figure del genere, lo stesso per tutto il brano (core.temi).
"""

import random
import re
from fractions import Fraction
from typing import List, Optional, Sequence, Tuple

from core.i18n import tr

from .temi import MORE_THEMES, THEMES
from .varianti_dati import BASS, BROKEN, CHORDS, DRUM_BARS, DRUM_PHRASES, DRUMS, FORMS, GROOVES, LED, OWN, RETOUCH, SOUNDS

ASPECTS = ("form", "groove", "drums", "sound", "theme")
_TABLES = (FORMS, GROOVES, DRUMS, SOUNDS)
_CODE = re.compile(r"\s*(\d+)((?:-\d+){0,5})\s*")
NONE = (0, 0, 0, 0, 0)
NO_THEME = ("preludio",)      # una figura e un'armonia, senza un tema: e' gia' la figura a cambiare


def counts(genre: str) -> Tuple[int, ...]:
    """Quante varianti ha il genere, per ognuno dei cinque aspetti (oltre allo zero)."""
    return (*(len(table.get(genre, ())) for table in _TABLES), THEMES + MORE_THEMES.get(genre, 0) if genre not in NO_THEME else 0)


def read_code(text) -> Optional[Tuple[int, Tuple[int, ...]]]:
    """(seme, i cinque numeri) di un codice «12345-2-0-3-1-4» o di un seme da solo; None se non e' un codice."""
    m = _CODE.fullmatch(str(text))
    if not m:
        return None
    numbers = [int(x) for x in m.group(2).split("-")[1:]]
    return int(m.group(1)), tuple((numbers + [0] * 5)[:5])


def write_code(seed: int, variants: Sequence[int]) -> str:
    return f"{seed}" + ("-" + "-".join(map(str, shown(variants))) if any(variants) else "")


def shown(variants: Sequence[int]) -> List[int]:
    """I numeri da scrivere: il quinto solo se c'e', cosi' i codici di quattro restano come sono."""
    return list(variants[:4]) + [n for n in variants[4:] if n]


def choose(genre: str, wanted, seed: int) -> Tuple[int, ...]:
    """I cinque numeri: 'wanted' e' None (tutti zero), "new" (a caso) o fino a cinque valori, dove None sta per «a caso». Un numero che
    il genere non ha vale zero. 'seed' decide quelli a caso, cosi' la stessa richiesta da' lo stesso brano."""
    top = counts(genre)
    if wanted is None or wanted == "":
        return NONE
    values = [None] * 5 if wanted == "new" else (list(wanted) + [0] * 5)[:5]
    out = []
    for name, value, most in zip(ASPECTS, values, top):
        if value is None:
            value = random.Random(f"{seed}/variante/{name}").randint(0, most)
        try:
            value = int(value)
        except (TypeError, ValueError):
            value = 0
        out.append(value if 0 <= value <= most else 0)
    return tuple(out)


# ------------------------------------------------------------ gli strumenti e i giri

def sound(genre: str, number: int) -> dict:
    return SOUNDS[genre][number - 1] if number else {}


def recast(genre: str, number: int, instruments: dict, fixed=()) -> dict:
    """Gli strumenti con quelli della variante: solo le parti che ci sono, non quelle scelte a mano ('fixed'), mai due uguali."""
    out = dict(instruments)
    for part, names in sound(genre, number).get("instruments", {}).items():
        if part not in out or part in fixed:
            continue
        taken = {name for other, name in out.items() if other != part}
        out[part] = next((name for name in names if name not in taken), out[part])
    return out


# ------------------------------------------------------------ la forma

def _roles(sections) -> List[str]:
    return [role for _name, role, _bars in sections]


def _move(items: list, a: int, b: int, to: int) -> list:
    """Il pezzo [a:b] spostato perche' cominci alla posizione 'to' della lista senza di lui."""
    piece, rest = items[a:b], items[:a] + items[b:]
    return rest[:to] + piece + rest[to:]


def _centre(body: list) -> Optional[Tuple[int, int]]:
    """Dove sta il centro del brano: il ponte, l'assolo o tutti e due di fila."""
    at = [i for i, role in enumerate(_roles(body)) if role in ("bridge", "solo")]
    if not at:
        return None
    end = at[0]
    while end < len(body) and _roles(body)[end] in ("bridge", "solo"):
        end += 1
    return at[0], end


def reshape(genre: str, number: int, sections: list) -> list:
    """Le sezioni [(nome, ruolo, battute)] nell'ordine della variante: le stesse, spostate, o con un altro
    ruolo. Dove il brano e' troppo corto per cambiare, com'erano."""
    if not number:
        return sections
    how = FORMS[genre][number - 1]
    first = 1 if sections and sections[0][1] == "intro" else 0
    stop = next((i for i, role in enumerate(_roles(sections)) if role == "end"), len(sections))
    body = list(sections[first:stop])
    roles = _roles(body)
    choruses, verses = [i for i, r in enumerate(roles) if r == "chorus"], [i for i, r in enumerate(roles) if r == "verse"]
    made = body
    if how == "prima_ritornello":                            # si parte dal ritornello
        if verses and choruses and choruses[0] > verses[0] and (len(choruses) >= 2 or stop < len(sections)):
            made = _move(body, choruses[0], choruses[0] + 1, 0)
    elif how == "due_strofe":                                # due strofe prima del primo ritornello
        later = [v for v in verses if choruses and v > choruses[0]]
        if later and len(choruses) >= 2:
            made = _move(body, later[0], later[0] + 1, choruses[0])
    elif how == "centro_presto":                             # l'assolo o il ponte dopo il primo ritornello
        centre = _centre(body)
        if centre is None and len(verses) >= 3:              # senza un centro lo fa la terza strofa
            centre = (verses[2], verses[2] + 1)
        if centre and choruses and centre[0] > choruses[0] + 1:
            made = _move(body, *centre, choruses[0] + 1)
    elif how == "strumentale":                               # l'ultima strofa la suona il solista; se l'assolo c'era gia', li' si canta
        sung = [v for v in verses[1:] if choruses and v < choruses[-1]]
        solos = [i for i, r in enumerate(roles) if r == "solo"]
        turned = {}
        if sung and not solos:
            turned = {sung[-1]: "solo"}
        elif sung:
            turned = {sung[0]: "solo", **{i: "verse" for i in solos if body[i][2] == body[sung[0]][2]}}
        elif "bridge" in roles and not solos:
            turned = {roles.index("bridge"): "solo"}
        names = {"solo": next((n for n, r, _b in body if r == "solo"), tr("Assolo")), "verse": next((n for n, r, _b in body if r == "verse"), "")}
        made = [(names[turned[i]], turned[i], bars) if i in turned else (name, role, bars) for i, (name, role, bars) in enumerate(body)]
    elif how == "prima_drop":                                # la salita e il drop aprono, la strofa arriva dopo
        rise = roles.index("bridge") if "bridge" in roles else -1
        if len(choruses) >= 2 and rise > 0 and verses and verses[0] < rise and rise + 1 in choruses:
            made = _move(body, rise, rise + 2, 0)
    elif how == "drop_doppio":                               # la prima volta il drop suona due volte, l'ultima una
        if len(choruses) >= 3 and choruses[-1] == choruses[-2] + 1:
            if choruses[1] != choruses[0] + 1:
                made = _move(body, choruses[-1], choruses[-1] + 1, choruses[0] + 1)
            else:                                            # se era gia' doppio, il di piu' va in fondo
                made = _move(body, choruses[1], choruses[1] + 1, len(body) - 1)
    elif how in ("assolo_presto", "tema_corto"):             # i giri di quattro frasi (AABA): si sposta un giro intero
        solo = roles.index("solo") if "solo" in roles else -1
        if solo >= 4 and len(body) >= solo + 2:
            if how == "assolo_presto":                       # l'assolo prende le due A del secondo giro, o quelle del primo ritorno
                to = 4 if solo > 4 else 2
                made = _move(body, solo, solo + 2, to)
            else:                                            # del primo giro si sente meta' tema, l'altra meta' torna alla fine
                made = _move(body, 0, 1, solo - 1)
    elif how in ("assolo_dopo", "assolo_ultimo"):            # il blues: due giri cantati prima degli assoli, o un canto in mezzo
        solos = [i for i, r in enumerate(roles) if r == "solo"]
        if len(solos) >= 2:
            turned = solos[0] if how == "assolo_dopo" else solos[len(solos) // 2]
            sung = next(s for s in body if s[1] == "verse")
            made = [(name, sung[1], bars) if i == turned else (name, role, bars) for i, (name, role, bars) in enumerate(body)]
    elif how == "da_capo_corto":                             # il minuetto: la A del ritorno senza ripetizione, la B in piu' al centro
        if len(verses) >= 4 and choruses:
            made = _move(body, verses[-1], verses[-1] + 1, choruses[0])
    elif how == "trio_presto":                               # il Trio dopo la prima A ripetuta
        centre = _centre(body)
        if centre and choruses and centre[0] > choruses[0]:
            made = _move(body, *centre, choruses[0])
    elif how in ("alternata", "ritorno_doppio"):             # A e B una volta per uno, o la A che torna due volte di fila
        a, b = [s for s in body if s[1] == "verse"], [s for s in body if s[1] != "verse"]
        if how == "alternata" and len(a) + len(b) >= 4 and abs(len(a) - len(b)) <= 1:
            lead, reply = (a, b) if len(a) >= len(b) else (b, a)
            if lead is a:
                made = [s for pair in zip(lead, reply) for s in pair] + lead[len(reply):]
        elif how == "ritorno_doppio" and len(a) >= 3 and len(b) >= 2:
            made = [a[0], *b[:2], *a[1:3], *b[2:3]]
            rest = list(body)
            for s in made:
                rest.remove(s)
            made += rest
    return [*sections[:first], *made, *sections[stop:]]


# ------------------------------------------------------------ l'accompagnamento e il basso

def _figure(genre: str, number: int, part: str, role: str):
    """La figura della parte in questa sezione, o None."""
    entry = GROOVES[genre][number - 1].get(part)
    if isinstance(entry, tuple):
        entry = entry[1 if role in ("chorus", "end") else 0]
    return entry


def _plays_through(events, a: float, b: float) -> bool:
    """Se la parte suona in tutte e due le meta' della battuta: non tace e non si ferma sul primo tempo."""
    middle = (a + b) / 2
    halves = [any(t < hi - 1e-6 and t + d > lo + 1e-6 for t, d, _n, _v in events) for lo, hi in ((a, middle), (middle, b))]
    return all(halves)


def _grip(span, heard: Sequence[int], few: int = 3) -> List[int]:
    """Le voci dell'accordo prese fra le note che la parte sta suonando; se ne mancano, le piu' vicine a quelle."""
    from .newwave import _pcs
    pcs = _pcs(span)
    notes = sorted({n for n in heard if n % 12 in pcs})
    centre = sum(notes or heard) / len(notes or heard)
    for pc in pcs[:few]:
        if len({n % 12 for n in notes}) >= min(few, len(set(pcs))):
            break
        if pc not in {n % 12 for n in notes}:
            notes.append(min((n for n in range(int(centre) - 11, int(centre) + 12) if n % 12 == pc), key=lambda n: abs(n - centre)))
    return sorted(notes)


def _block(notes: Sequence[int]) -> List[int]:
    """Un accordo che una mano prende: al massimo quattro note dentro una decima, una per classe se sono troppe."""
    notes = sorted(notes)
    while len(notes) > 4 or notes[-1] - notes[0] > 16 and len(notes) > 2:
        double = next((n for n in notes if sum(m % 12 == n % 12 for m in notes) > 1), None)
        notes.remove(double if double is not None else notes[0] if notes[-1] - notes[0] > 16 else notes[-1])
    return notes


def _spans(chords, a: float, b: float) -> list:
    """Gli accordi fra 'a' e 'b': [(inizio, fine, accordo)]."""
    from .bigband import _chord_at
    cuts = sorted({a, b, *(s.start_beat for s in chords if a + 1e-6 < s.start_beat < b - 1e-6)})
    return [(lo, hi, _chord_at(chords, lo)) for lo, hi in zip(cuts, cuts[1:])]


def _chord_bar(cell, broken: bool, heard, chords, a: float, b: float) -> list:
    base = sum(v for *_x, v in heard) / len(heard)
    out = []
    for lo, hi, span in _spans(chords, a, b):
        near = [n for t, d, notes, _v in heard if t < hi - 1e-6 and t + d > lo + 1e-6 for n in notes] or [n for *_x, notes, _v in heard for n in notes]
        grip = _grip(span, near)
        block, moves = _block(grip), [x for x in cell if lo - 1e-6 <= a + x[0] < hi - 1e-6]
        if moves and a + moves[0][0] > lo + 1e-6 and broken:       # un accordo che arriva in mezzo a una nota: l'arpeggio lo prende subito
            moves = [(lo - a, moves[0][0] - lo + a, 0), *moves]
        for start, long, what in moves:
            t = a + start
            if broken:
                notes, up = [grip[what % len(grip)] + 12 * (what // len(grip))], what == 0
            else:
                notes, up = block, what
            out.append((t, min(long, hi - t), notes, int(round(base + (5 if up else -5)))))
    return out


def _near_tone(pcs, root: int, before: Optional[int], home: bool, low: int, high: int, centre: int) -> int:
    """La nota dell'accordo piu' vicina al basso di prima: la fondamentale nelle cadenze, se no anche la terza o la quinta."""
    weight = {root: 0, **({} if home else {pc: 1.0 if (pc - root) % 12 in (3, 4) else 3.5 for pc in pcs[1:3]})}
    return min((n for n in range(low, high) if n % 12 in weight),
               key=lambda n: (abs(n - (centre if before is None else before)) + weight[n % 12] + 0.4 * abs(n - centre), n))


def _led_bar(cell, heard, chords, a: float, b: float, hand: dict, top: int) -> list:
    """Una battuta della mano che conduce le voci (LED). 'hand' ricorda il basso e la presa di prima; 'top': la nota piu' alta permessa."""
    from .insieme import led_grip
    from .newwave import _pcs
    base, out = sum(v for *_x, v in heard) / len(heard), []
    deep = any(what in ("B", "K") for _s, _d, what in cell)
    for lo, hi, span in _spans(chords, a, b):
        moves = [x for x in cell if lo - 1e-6 <= a + x[0] < hi - 1e-6] or [(lo - a, hi - lo, "B" if deep else "A")]
        if a + moves[0][0] > lo + 1e-6:
            moves = [(lo - a, moves[0][0] - lo + a, "B" if deep else "A"), *moves]
        pcs, before, root = _pcs(span), hand.get("bass"), span.root_pc % 12
        fresh = hand.get("root") != root
        home = before is None or a <= 1e-6 or fresh and (hand.get("root", root) - root) % 12 == 7      # dalla dominante si arriva sulla fondamentale
        if fresh or before is None:
            hand["bass"] = _near_tone(pcs, root, before, home, 36, 56, 45)
        hand["root"] = root
        spare = hand["bass"] % 12 if deep and hand["bass"] % 12 in pcs else (pcs[2:3] or [None])[0]
        voices = [pc for pc in pcs[:4] if pc != spare] if len(pcs) > 3 else None                 # la settima si sente: tace la nota del basso, o la quinta
        hand["grip"] = grip = led_grip(span, hand.get("grip"), min(hand["bass"] + 3 if deep else 50, top - 12), top, voices)
        for k, (start, long, what) in enumerate(moves):
            if deep and k == 0 and lo > a + 1e-6 and what not in ("B", "K"):
                what = "B"                                   # l'accordo che arriva a meta' battuta comincia dal basso
            t, low = a + start, [hand["bass"]]
            notes = low if what == "B" else grip if what == "A" else low + grip if what == "K" else [grip[(what - 1) % len(grip)]]
            out.append((t, min(long, hi - t), sorted(set(notes)), int(round(base + (5 if what in ("B", "K") or k == 0 else -4 if what != "A" else -6)))))
    return out


def _bass_bar(cell, heard, chords, a: float, b: float, low: int, high: int, hand: dict) -> list:
    from .newwave import _pcs
    base, out = max(v for *_x, v in heard), []
    for lo, hi, span in _spans(chords, a, b):
        own = [e for e in heard if e[0] < hi - 1e-6 and e[0] + e[1] > lo + 1e-6] or heard
        pcs, ground = _pcs(span), own[0][2][0]
        still = len({n % 12 for *_x, notes, _v in heard for n in notes}) == 1 and ground % 12 != span.root_pc      # il pedale resta pedale
        centre = sorted(n for e in own for n in e[2])[len(own) // 2]
        root = ground if still else min((n for n in range(low, high + 1) if n % 12 == span.root_pc), key=lambda n: (abs(n - centre), n))
        fifth = next((pc for pc in pcs if (pc - root) % 12 in (6, 7, 8)), root % 12)
        third = next((pc for pc in pcs if (pc - root) % 12 in (3, 4)), root % 12)

        def step(grade) -> int:
            if still or grade == 1:
                return root
            if grade == "vicino":
                ground = span.root_pc % 12
                fresh = hand.get("root", ground) != ground
                home = hand.get("last") is None or a <= 1e-6 or fresh and round(a / (b - a)) % 4 == 3      # la frase si chiude sulla fondamentale
                near = _near_tone(pcs, ground, hand.get("last"), home, low, high + 1, int(centre)) if fresh or hand.get("last") is None else hand["near"]
                hand.update(root=ground, near=near)
                return near
            if grade == "passo":                             # il gradino prima dell'accordo che arriva; se resta quello, la quinta
                goal = next((s for s in chords if s.start_beat >= hi - 1e-6), None)
                here = hand["last"] if "near" in hand else root          # il basso che va vicino parte da dove si trova
                near = min((n for n in range(low, high + 1) if goal and n % 12 == goal.root_pc), key=lambda n: (abs(n - here), n), default=here)
                if near == here:
                    return here if "near" in hand else step(5)
                tones = {pc for s in chords for pc in _pcs(s)}
                way = (near - 1, near - 2) if here < near else (near + 1, near + 2)
                return next((n for n in way if n % 12 in tones and low <= n <= high and n != here), here)
            if grade == 8:
                return root + 12 if root + 12 <= high else root
            pc = fifth if grade == 5 else third
            up = root + (pc - root) % 12
            return up if up <= high and (up - root <= 7 or up - 12 < low) else up - 12 if up - 12 >= low else root
        moves = [x for x in cell if lo - 1e-6 <= a + x[0] < hi - 1e-6]
        if moves and a + moves[0][0] > lo + 1e-6 and lo > a + 1e-6:
            moves = [(lo - a, moves[0][0] - lo + a, 1), *moves]
        elif not moves:
            moves = [(lo - a, hi - lo, 1)] if lo > a + 1e-6 else []
        first = True
        for start, long, grade in moves:
            t = a + start
            note = root if first and lo > a + 1e-6 and grade != "vicino" else step(grade)       # l'accordo nuovo comincia dalla sua fondamentale
            hand["last"] = note
            out.append((t, min(long, hi - t), [note], int(base) - (0 if first else 6)))
            first = False
    return out


def _notes_of(body: str, instrument_name: str) -> Optional[list]:
    """Le note [(inizio, durata, [MIDI], velocity)] che la parte suona, o None se il testo non si legge."""
    from st_language.midi import resolve_event_notes
    from .bigband import _events
    from .instruments import get_instrument
    instrument, out = get_instrument(instrument_name), []
    events = _events(body, instrument.default_octave)
    for e in events or []:
        if e.kind == "rest" or e.duration <= 0 or getattr(e, "grace", None):
            continue
        try:
            notes = sorted(resolve_event_notes(e, instrument)[0])
        except Exception:
            return None
        if notes:
            out.append((float(e.start), float(e.duration), notes, int(e.velocity or 90)))
    return sorted(out, key=lambda e: e[0]) or None


def replay(body: str, part: str, instrument_name: str, figure: str, chords, total: float, bar_beats: float, tail: int = 0) -> str:
    """La parte con le sue note e un'altra figura. 'tail': le battute in fondo che restano come sono (il finale)."""
    from .bigband import _on_grid, _write
    from .instruments import get_instrument
    heard = _notes_of(body, instrument_name)
    if not heard or not chords or not _on_grid([(t, d, 0, 0) for t, d, _n, _v in heard], 0.25):
        return body
    broken, led, hand = part != "bass" and figure in BROKEN, part != "bass" and figure in LED, {}
    cell = BASS[figure] if part == "bass" else LED[figure] if led else BROKEN[figure] if broken else CHORDS[figure]
    instrument, bars, out = get_instrument(instrument_name), int(round(total / bar_beats)), []
    low, high = instrument.range_low, instrument.range_high
    if part == "bass":                                       # la tuba suona il basso vero, sotto l'estensione del catalogo
        low, high = (28, 60) if instrument_name == "Tuba" else (max(low, 28), min(high, 60))
    top = max(62, min(67, max(n for *_x, notes, _v in heard for n in notes)))      # le voci stanno sotto il canto
    attacks = [tuple(round(t - bar * bar_beats, 3) for t, *_x in heard if bar * bar_beats - 1e-6 <= t < (bar + 1) * bar_beats - 1e-6) for bar in range(bars)]
    usual = max(attacks, key=lambda x: attacks.count(x))     # il passo della sezione: se e' un colpo solo per battuta non e' una fermata
    if attacks.count(usual) * 2 <= bars or not usual:
        usual = None
    for bar in range(bars):
        a, b = bar * bar_beats, (bar + 1) * bar_beats
        own = [e for e in heard if e[0] < b - 1e-6 and e[0] + e[1] > a + 1e-6]
        steady = own and (_plays_through(own, a, b) or attacks[bar] == usual)
        if bar >= bars - tail or not steady:
            out += [(max(t, a), min(t + d, b) - max(t, a), n, v) for t, d, n, v in own]       # com'era, tagliata sulla battuta
        elif part == "bass":
            out += _bass_bar(cell, own, chords, a, b, low, high, hand)
        elif led:
            out += _led_bar(cell, own, chords, a, b, hand, top)
        else:
            out += _chord_bar(cell, broken, own, chords, a, b)
    made = [(t, d, [n for n in notes if low <= n <= high] or notes, max(30, min(127, v))) for t, d, notes, v in out if d > 1e-6]
    return _write(made, total, 8 if _on_grid([(t, d, 0, 0) for t, d, _n, _v in made], 0.5) else 16)


def retouch(body: str, instrument_name: str, how: str, chords, total: float, bar_beats: float, tail: int = 0) -> str:
    """Le stesse note mosse in un altro modo: «legate» unisce quelle ripetute, «ribattute» divide le minime, «passaggio» riempie le
    terze con la nota di mezzo in levare. 'tail': le battute in fondo che restano come sono."""
    from .bigband import _on_grid, _write
    from .newwave import _pcs
    heard = _notes_of(body, instrument_name)
    if not heard or not _on_grid([(t, d, 0, 0) for t, d, _n, _v in heard], 0.25):
        return body
    stop, out = total - tail * bar_beats, []
    scale = {pc % 12 for span in chords or [] for pc in _pcs(span)}
    for k, (t, d, notes, loud) in enumerate(heard):
        after = heard[k + 1] if k + 1 < len(heard) else None
        if t + d > stop + 1e-6:
            out.append((t, d, notes, loud))
        elif how == "legate":
            same = out and out[-1][2] == notes and abs(out[-1][0] + out[-1][1] - t) < 1e-6
            if same and int(out[-1][0] // bar_beats) == int(t // bar_beats):
                out[-1] = (out[-1][0], out[-1][1] + d, notes, out[-1][3])
            else:
                out.append((t, d, notes, loud))
        elif how == "ribattute" and d >= 2 - 1e-6 and abs(d - round(d)) < 1e-6:
            out += [(t + i, 1.0, notes, max(30, loud - (0 if i == 0 else 7))) for i in range(int(round(d)))]
        elif how == "passaggio" and after and d >= 1 and abs(after[0] - t - d) < 1e-6 and len(after[2]) == len(notes) \
                and (middle := _between(notes, after[2], scale)):
            out += [(t, d - 0.5, notes, loud), (t + d - 0.5, 0.5, middle, max(30, loud - 6))]
        else:
            out.append((t, d, notes, loud))
    return _write(out, total, 8 if _on_grid([(t, d, 0, 0) for t, d, _n, _v in out], 0.5) else 16)


def _between(now: Sequence[int], then: Sequence[int], scale) -> Optional[List[int]]:
    """Le note di mezzo fra due prese: chi salta di terza passa dal grado in mezzo, chi non si muove resta; None se non si puo'."""
    out, moved = [], False
    for p, q in zip(now, then):
        steps = [n for n in range(min(p, q) + 1, max(p, q)) if n % 12 in scale]
        if abs(p - q) in (3, 4) and len(steps) == 1:
            out.append(steps[0])
            moved = True
        elif abs(p - q) in (0, 12):
            out.append(p)
        else:
            return None
    clear = all((b - a) % 12 not in (1, 2, 11) for i, a in enumerate(out) for b in out[i + 1:])
    return out if moved and clear else None


def groove(c: dict, bodies: dict, active, role: str, bars: int, bar_beats: float, last: bool) -> dict:
    """Le parti di accompagnamento e basso con le figure della variante: {parte: testo}."""
    number, chords = c["variants"][1], bodies.get("_chords") or bodies.get("_harmony")
    if not number or not chords or role == "break":
        return {}
    from .insieme import free_part
    from .riprese import clear_text
    from .ska import steady_bass
    total, made = bars * bar_beats, {}
    for part in ("comp", "comp2", "bass", "melody"):
        figure = _figure(c["genre"], number, part, role)
        if not figure or part not in active or not bodies.get(part) or not free_part(c, part):
            continue
        if figure == OWN:
            continue
        if figure in RETOUCH:
            made[part] = retouch(bodies[part], c["instruments"][part], figure, chords, total, bar_beats, tail=2 if last else 0)
            continue
        if figure not in (BASS if part == "bass" else CHORDS) and figure not in BROKEN and figure not in LED:
            continue                                         # una figura che il genere suona da se' (il preludio)
        text = replay(bodies[part], part, c["instruments"][part], figure, chords, total, bar_beats, tail=2 if last else 0)
        if part == "bass":
            made[part] = steady_bass(text, bodies.get("melody"), chords, total=total, reach=9 if any(g == "vicino" for *_x, g in BASS[figure]) else 5)
        else:
            made[part] = clear_text(text, bodies.get("melody"), c["instruments"][part], total)
    return made


# ------------------------------------------------------------ la batteria

_ROLLS = ("tom1", "tom2", "floor", "timbale_hi", "timbale_low")      # chi suona questi, di solito, fa una rullata
_TIME = ("ride", "hihat", "tambourine", "shaker", "maracas", "cabasa", "hihat_open")
_LOUD = {"kick": 1.0, "snare": 1.0, "*": 0.68, "hihat_open": 0.76, "hihat_pedal": 0.66, "hihat": 0.6, "ride": 0.7, "rimshot": 0.84, "clap": 0.88}


def _names(body: str) -> List[str]:
    return [] if body == "r" else body.strip("[]").split()


def _new_bar(cell, length: int, time: str, loud: int) -> dict:
    """{casella: ([pezzi], velocity)} della battuta di batteria."""
    out = {}
    for name, drawing in cell:
        for slot, mark in enumerate(drawing[:length]):
            if mark == ".":
                continue
            piece = time if name == "*" else name
            force = _LOUD.get(name, 0.8) * (1.0 if mark == "x" else 0.36 if mark == "g" else 0.62 if name in ("snare", "kick") else 0.8)
            names, best = out.get(slot, ([], 0.0))
            if piece not in names:
                out[slot] = (names + [piece], max(best, force))
    return {slot: (names, max(20, min(127, int(round(loud * force))))) for slot, (names, force) in out.items()}


def beat(text: str, bar_name: str, bars: int, bar_beats: float, tail: int = 0) -> str:
    """La batteria con un'altra battuta di base (o un'altra frase, DRUM_PHRASES). Restano i fill, gli stacchi, le
    battute vuote e i piatti d'apertura."""
    from .arrange import _Item, _emit, _parse
    cells = [DRUM_BARS[name] for name in DRUM_PHRASES.get(bar_name, (bar_name,))]      # una battuta, o una frase che gira
    length = max(len(drawing) for _name, drawing in cells[0])
    unit = Fraction(bar_beats).limit_denominator(8) / length
    try:
        grid, own_unit, items = _parse(text)
    except Exception:
        return text
    if (unit / own_unit).denominator != 1 or not items:
        grid = {Fraction(1, 4): "16:", Fraction(1, 3): "8T:"}.get(unit)
        if grid is None or any(((i.start / unit).denominator, (i.end / unit).denominator) != (1, 1) for i in items):
            return text                                      # il disegno e la batteria non stanno sulla stessa griglia
        own_unit = unit
    size, bars_of = Fraction(bar_beats).limit_denominator(8), []
    whole = []
    for i in items:                                          # una pausa di piu' battute si divide
        if i.rest:
            cuts = [i.start, *(k * size for k in range(1, bars) if i.start < k * size < i.end), i.end]
            whole += [_Item(a, b, "r", None) for a, b in zip(cuts, cuts[1:])]
        else:
            whole.append(i)
    items = whole
    if items[-1].end < bars * size or any(i.start < k * size < i.end for i in items for k in range(1, bars)):
        return text
    for k in range(bars):
        bars_of.append([i for i in items if k * size <= i.start < (k + 1) * size])
    marks = [{(i.start - k * size, n) for i in own for n in _names(i.body) if n != "crash"} for k, own in enumerate(bars_of)]
    if not any(marks):
        return text
    near = lambda a, b: len(a & b) / max(1, len(a | b))
    usual = max(marks, key=lambda m: (sum(near(m, other) > 0.6 for other in marks if other), len(m)) if m else (-1, 0))      # la battuta di base
    out = []
    for k, own in enumerate(bars_of):
        a = k * size
        if k >= bars - tail or not marks[k] or near(marks[k], usual) < 0.5 or any(n in _ROLLS and (t, n) not in usual for t, n in marks[k]):
            out += own
            continue
        counted = [n for _t, n in marks[k]]
        time = max(_TIME, key=lambda n: (counted.count(n), -_TIME.index(n))) if any(n in counted for n in _TIME) else "hihat"
        if time == "hihat_open":
            time = "hihat"
        loud = max(i.velocity or 90 for i in own if not i.rest)
        hits = _new_bar(cells[k % len(cells)], length, time, min(loud, 112))
        if any("crash" in _names(i.body) for i in own if i.start == a):
            names, force = hits.get(0, ([], loud))
            hits[0] = (names + ["crash"] if "crash" not in names else names, force)
        slots = sorted(hits)
        if not slots or slots[0] != 0:
            out.append(_Item(a, a + unit * (slots[0] if slots else length), "r", None))
        for slot, after in zip(slots, slots[1:] + [length]):
            names, force = hits[slot]
            start, end = a + slot * unit, a + after * unit
            out.append(_Item(start, start + unit, names[0] if len(names) == 1 else "[" + " ".join(names) + "]", force))
            if end > start + unit:
                out.append(_Item(start + unit, end, "r", None))
    try:
        return _emit(grid, own_unit, out + [i for i in items if i.start >= bars * size])
    except (AssertionError, ValueError):
        return text


def drums(c: dict, text: Optional[str], role: str, bars: int, bar_beats: float, last: bool) -> Optional[str]:
    """La batteria della sezione nella variante scelta (quella di prima se la batteria e' stata scelta a mano)."""
    from .insieme import free_part
    number = c["variants"][2]
    if not number or not text or role == "break" or not free_part(c, "drums") or DRUMS[c["genre"]][number - 1] == OWN:
        return text
    return beat(text, DRUMS[c["genre"]][number - 1], bars, bar_beats, tail=1 if last else 0)

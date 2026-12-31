"""La sinfonica classica dei brani rapidi: il primo movimento di una sinfonia, in piccolo.

I modelli sono le sinfonie, le ouverture e i quartetti di fine Settecento e primo Ottocento, liberi da ogni diritto: se ne prendono
la forma, le frasi di quattro battute, i gesti dell'orchestra e le cadenze; i temi sono scritti qui.

  - la forma sonata: il primo tema, il secondo in un'altra tonalita' (la dominante, o la relativa maggiore se il brano e' in minore),
    lo sviluppo che passa per tonalita' vicine, la ripresa con tutti e due i temi a casa, la coda;
  - il primo tema e' un gesto (l'arpeggio che sale, le note ribattute, la domanda e la risposta), il secondo canta;
  - il piano e il forte si alternano a frasi intere: gli archi da soli, poi tutti, coi corni e i timpani sulla tonica e la dominante;
  - gli archi accompagnano con le note ribattute, l'arpeggio spezzato o le sincopi; i legni riprendono la coda delle frasi;
  - quanto suona ogni famiglia viene dalle partiture di fine Settecento e primo Ottocento (misurate battuta per battuta): nel forte ci sono
    quasi tutti, ma i timpani e gli ottoni solo in una battuta su due o tre; nel piano pochi fiati a turno; il flauto raddoppia il tema
    all'ottava, il secondo tema passa ai legni; alle cadenze ottoni e timpani tacciono e una linea porta alla frase dopo. La pausa di
    tutti c'e' una volta sola, prima dello sviluppo.

I gradi si contano sulla scala (0 = la tonica, 7 = l'ottava); ogni figura dura due battute.
"""

import random
from typing import Dict, Optional

from .insieme import free_part, kindred, led, until_change
from .marcia import within
from .newwave import _at, _pcs
from .orchestrale import _grip, answers
from .reggae import sing
from .rock import _span_at
from .soul import _clear, _seven

CELL = 8.0

# il primo tema: (domanda, risposta, domanda, chiusa)
FIRST = {
    "galante": (
        (((0, 1, 7), (1, .5, 7), (1.5, .5, 7), (2, 1, 9), (3, 1, 7), (4, 1, 4), (5, 1, 4)), ((0, 1, 8), (1, .5, 8), (1.5, .5, 8), (2, 1, 10), (3, 1, 8), (4, 1, 4), (5, 1, 4)),
         ((0, 1, 9), (1, .5, 9), (1.5, .5, 10), (2, 1, 11), (3, 1, 9), (4, 1, 7), (5, .5, 8), (5.5, .5, 7), (6, 1, 5)), ((0, 1, 4), (1, 1, 9), (2, 1, 8), (3, 1, 6), (4, 2, 7))),
        (((0, 2, 4), (2, .5, 7), (2.5, .5, 6), (3, .5, 7), (3.5, .5, 9), (4, 1, 8), (5, 1, 7)), ((0, 2, 6), (2, .5, 8), (2.5, .5, 7), (3, .5, 8), (3.5, .5, 10), (4, 1, 9), (5, 1, 8)),
         ((0, 2, 9), (2, .5, 11), (2.5, .5, 10), (3, .5, 9), (3.5, .5, 8), (4, 1, 7), (5, 1, 5)), ((0, 1, 4), (1, .5, 5), (1.5, .5, 4), (2, 1, 8), (3, 1, 6), (4, 2, 7))),
        (((0, .5, 4), (.5, .5, 5), (1, 1, 4), (2, 1, 7), (3, 1, 9), (4, 2, 8)), ((0, .5, 5), (.5, .5, 6), (1, 1, 5), (2, 1, 8), (3, 1, 10), (4, 2, 9)),
         ((0, .5, 9), (.5, .5, 10), (1, 1, 9), (2, 1, 7), (3, 1, 5), (4, 1, 4), (5, 1, 7)), ((0, 1, 9), (1, 1, 8), (2, 1.5, 8), (3.5, .5, 7), (4, 2, 7))),
    ),
    "festoso": (
        (((0, 1, 0), (1, 1, 2), (2, 1, 4), (3, 1, 7), (4, 1, 9), (5, .5, 9), (5.5, .5, 9), (6, 1, 9)), ((0, 1, 8), (1, 1, 6), (2, 1, 4), (3, 1, 6), (4, 1, 7), (5, .5, 7), (5.5, .5, 7), (6, 1, 7)),
         ((0, 1, 0), (1, 1, 2), (2, 1, 4), (3, 1, 7), (4, 1, 11), (5, .5, 10), (5.5, .5, 9), (6, 1, 8)), ((0, .5, 7), (.5, .5, 9), (1, .5, 8), (1.5, .5, 7), (2, 1, 8), (3, 1, 6), (4, 2, 7))),
        (((0, 1.5, 7), (1.5, .5, 7), (2, 1, 7), (3, 1, 4), (4, 1.5, 9), (5.5, .5, 9), (6, 1, 9)), ((0, 1.5, 8), (1.5, .5, 8), (2, 1, 8), (3, 1, 4), (4, 1.5, 10), (5.5, .5, 9), (6, 1, 8)),
         ((0, 1.5, 9), (1.5, .5, 9), (2, 1, 11), (3, 1, 9), (4, 1, 7), (5, 1, 9), (6, 1, 5)), ((0, 1, 4), (1, 1, 7), (2, 1, 8), (3, 1, 8), (4, 1, 7), (5, .5, 7), (5.5, .5, 7), (6, 1, 7))),
        (((0, .5, 7), (.5, .5, 6), (1, .5, 7), (1.5, .5, 8), (2, 1, 9), (3, 1, 9), (4, .5, 9), (4.5, .5, 8), (5, .5, 9), (5.5, .5, 10), (6, 1, 11)),
         ((0, .5, 10), (.5, .5, 9), (1, .5, 8), (1.5, .5, 7), (2, 1, 6), (3, 1, 6), (4, 1, 7), (5, 1, 4)),
         ((0, .5, 7), (.5, .5, 6), (1, .5, 7), (1.5, .5, 8), (2, 1, 9), (3, 1, 11), (4, .5, 10), (4.5, .5, 9), (5, .5, 8), (5.5, .5, 7), (6, 1, 5)),
         ((0, 1, 4), (1, 1, 9), (2, 1, 8), (3, 1, 6), (4, 2, 7))),
    ),
    "tempesta": (
        (((0, .5, 7), (.5, .5, 7), (1, .5, 7), (1.5, .5, 8), (2, 1.5, 9), (3.5, .5, 8), (4, 1, 7), (5, 1, 4)), ((0, .5, 8), (.5, .5, 8), (1, .5, 8), (1.5, .5, 9), (2, 1.5, 10), (3.5, .5, 9), (4, 1, 8), (5, 1, 6)),
         ((0, .5, 9), (.5, .5, 9), (1, .5, 9), (1.5, .5, 10), (2, 1.5, 11), (3.5, .5, 10), (4, 1, 9), (5, 1, 7)), ((0, 1, 5), (1, 1, 9), (2, 1, 8), (3, 1, 6), (4, 2, 7))),
        (((1, .5, 0), (1.5, .5, 2), (2, .5, 4), (2.5, .5, 7), (3, 1, 9), (4, 1, 8), (5, 1, 7)), ((1, .5, 1), (1.5, .5, 4), (2, .5, 6), (2.5, .5, 8), (3, 1, 10), (4, 1, 9), (5, 1, 8)),
         ((0, 2, 11), (2, 1, 9), (3, 1, 7), (4, 1.5, 9), (5.5, .5, 8), (6, 1, 7)), ((0, .5, 7), (.5, .5, 6), (1, .5, 5), (1.5, .5, 4), (2, 1, 8), (3, 1, 6), (4, 2, 7))),
        (((0, 3, 7), (3, .5, 8), (3.5, .5, 9), (4, 1.5, 7), (5.5, .5, 5), (6, 1, 4)), ((0, 3, 8), (3, .5, 9), (3.5, .5, 10), (4, 1.5, 8), (5.5, .5, 6), (6, 1, 4)),
         ((0, 1.5, 9), (1.5, .5, 9), (2, 1.5, 10), (3.5, .5, 10), (4, 2, 11), (6, 1, 9)), ((0, 1, 7), (1, 1, 5), (2, 1, 4), (3, 1, 6), (4, 2, 7))),
    ),
    "cantabile": (
        (((0, 3, 4), (3, 1, 7), (4, 2, 9), (6, 1, 8), (7, 1, 7)), ((0, 3, 8), (3, 1, 7), (4, 2, 6), (6, 1, 4)), ((0, 3, 9), (3, 1, 10), (4, 1.5, 11), (5.5, .5, 10), (6, 1, 9), (7, 1, 7)),
         ((0, 1.5, 5), (1.5, .5, 7), (2, 1, 8), (3, 1, 6), (4, 3, 7))),
        (((0, 1.5, 2), (1.5, .5, 3), (2, 1, 4), (3, 1, 7), (4, 3, 6)), ((0, 1.5, 4), (1.5, .5, 5), (2, 1, 6), (3, 1, 8), (4, 3, 7)), ((0, 1.5, 9), (1.5, .5, 8), (2, 1, 7), (3, 1, 5), (4, 2, 4), (6, 1, 5), (7, 1, 7)),
         ((0, 1, 8), (1, 1, 7), (2, 1.5, 6), (3.5, .5, 7), (4, 3, 7))),
    ),
}
# il secondo tema: canta, per gradi
SECOND = (
    (((0, 3, 9), (3, .5, 8), (3.5, .5, 7), (4, 2, 8), (6, 1, 5)), ((0, 3, 8), (3, .5, 7), (3.5, .5, 6), (4, 2, 7), (6, 1, 4)), ((0, 2, 9), (2, 1, 11), (3, 1, 10), (4, 2, 9), (6, 1, 8), (7, 1, 7)), ((0, 1, 8), (1, 1, 9), (2, 1.5, 8), (3.5, .5, 6), (4, 3, 7))),
    (((0, 1, 4), (1, 1.5, 7), (2.5, .5, 6), (3, 1, 7), (4, 1, 8), (5, 2, 9)), ((0, 1, 4), (1, 1.5, 8), (2.5, .5, 7), (3, 1, 8), (4, 1, 9), (5, 2, 7)), ((0, 1, 9), (1, 1.5, 11), (2.5, .5, 10), (3, 1, 9), (4, 1, 8), (5, 1, 7), (6, 1, 5)), ((0, 1, 4), (1, 1, 9), (2, 1, 8), (3, 1, 6), (4, 3, 7))),
    (((0, 2, 11), (2, 1, 9), (3, 1, 7), (4, 1.5, 8), (5.5, .5, 9), (6, 1.5, 8)), ((0, 2, 10), (2, 1, 8), (3, 1, 6), (4, 1.5, 7), (5.5, .5, 8), (6, 1.5, 7)), ((0, 2, 9), (2, 1, 7), (3, 1, 5), (4, 1, 4), (5, 1, 7), (6, 1, 9)), ((0, 1.5, 8), (1.5, .5, 9), (2, 1, 8), (3, 1, 6), (4, 3, 7))),
)
# le cadenze della coda: la stessa formula due volte, poi gli accordi
CODAS = (((0, .5, 7), (.5, .5, 9), (1, .5, 8), (1.5, .5, 10), (2, 1, 9), (3, 1, 8), (4, 1, 7), (5, 1, 6), (6, 1, 7)),
         ((0, 1, 11), (1, .5, 10), (1.5, .5, 9), (2, .5, 8), (2.5, .5, 7), (3, 1, 6), (4, 1, 7), (5, 1, 7), (6, 1, 7)),
         ((0, 1, 7), (1, 1, 9), (2, 1, 11), (3, 1, 9), (4, 1, 8), (5, 1, 6), (6, 1, 7)))
KINDS = {**{m: "tempesta" for m in ("tesa", "drammatica", "oscura", "misteriosa", "epica", "avventurosa")}, **{m: "festoso" for m in ("festosa", "energica", "solenne", "allegra")},
         **{m: "cantabile" for m in ("calma", "malinconica", "sognante", "romantica", "nostalgica", "intima", "serena")}}


def kind_of(c: dict) -> str:
    return KINDS.get(c["mood"], "galante")


def layout(target: int, names: dict) -> list:
    """Le sezioni [(nome, ruolo, battute)]: esposizione, sviluppo (il ruolo del ponte), ripresa, coda."""
    a, b, g = (names["first"], "verse", 8), (names["second"], "chorus", 8), (names["growth"], "bridge", 8)
    short = (names["growth"], "bridge", 4)                   # lo sviluppo c'e' anche nei brani corti: e' lui che fa la sinfonia
    body = {24: [a, b], 32: [a, b, short, a], 40: [a, b, short, a, b], 48: [a, b, g, a, b], 56: [a, a, b, g, a, b], 80: [a, a, b, b, g, g, a, b, b],
            112: [a, a, b, b, g, g, g, g, a, a, b, b, b]}
    return [(names["intro"], "intro", 4), *body[min(body, key=lambda n: abs(n - target))], (names["coda"], "end", 4)]


def journey(sections: list, idx: int, minor: bool) -> tuple:
    """La tonalita' della sezione: (semitoni sopra quella del brano, il modo o "" se e' quello del brano)."""
    role = sections[idx][1]
    if role == "chorus":
        exposed = any(r == "verse" for _n, r, _b in sections[idx + 1:])      # nell'esposizione il secondo tema e' altrove, nella ripresa a casa
        return ((3 if minor else 7) if exposed else 0), "major"
    if role == "end":
        return 0, "major"
    if role == "bridge":
        nth = sum(1 for _n, r, _b in sections[:idx] if r == "bridge")
        return ((5, 7, 0, 5) if minor else (9, 2, 4, 9))[nth % 4], "minor"
    return 0, ""


def symphony_notes(harmony_cls, chords, scale_pcs, tonic: int, total: float, bar_beats: float, range_low: int, range_high: int,
                   comfort_high: Optional[int], role: str, seed, lift: int = 0):
    """Le note [(inizio, durata, MIDI, frase-B?)] su 'chords' per 'total' beat, l'armonia usata, gli inizi delle frasi e la
    lunghezza della frase in beat. 'role': il ruolo e la famiglia ("verse/galante"). 'seed': il seme del tema per otto, piu' la ripresa."""
    role, _sep, kind = role.partition("/")
    theme, turn = divmod(int(seed), 8)
    cells = max(1, int(round(total / CELL)))
    first = kindred(random.Random(f"{theme}/sinfonica/{kind}").choice(FIRST[kind or "galante"]), f"{theme}/sinfonica/primo")
    if role == "bridge":                                     # la testa del primo tema passa da un grado all'altro, sempre piu' stretta
        head = tuple(n for n in first[0] if n[0] < 4)
        fit = lambda t0, k: tuple((t0 + s, min(d, 4 - s), g + k) for s, d, g in head)
        plan = [fit(0, (0, 1, 2, 1)[k % 4]) if k % 4 == 0 else (*fit(0, (0, 1, 2, 1)[k % 4]), *fit(4, (0, 0, 1, 0)[k % 4])) for k in range(cells - 1)]
        plan.append(((0, .5, 8), (.5, .5, 7), (1, .5, 8), (1.5, .5, 9), (2, 1, 10), (3, 1, 8), (4, 1, 6), (5, 1, 4)))
    elif role == "end" and cells < 4:
        plan = [random.Random(f"{theme}/sinfonica/coda").choice(CODAS)] * cells
    else:
        tune = kindred(random.Random(f"{theme}/sinfonica/secondo").choice(SECOND), f"{theme}/sinfonica/secondo") if role in ("chorus", "loop", "end") else first
        plan = [tune[3] if k == cells - 1 else tune[k % 4] for k in range(cells)]
    made, harmony, *rest = sing(harmony_cls, chords, _seven(scale_pcs, tonic), tonic, total, range_low, range_high, comfort_high, plan,
                total - 4.0 if role == "end" else total, lift, turn if role == "verse" else 0, role == "end")
    return (led(made, harmony, _seven(scale_pcs, tonic), hold=1.0), harmony, *rest)


# ------------------------------------------------------------ l'orchestra

ENGINES = {"galante": ("ribattute", "spezzato"), "festoso": ("ribattute", "colpi"), "tempesta": ("sincope", "ribattute"), "cantabile": ("spezzato", "tenute")}


def seats(taken) -> Dict[str, str]:
    """I fiati che si aggiungono a quelli gia' scelti {parte: strumento}: l'altro legno, il legno grave, la tromba."""
    out: Dict[str, str] = {}
    for part, names in (("reed", ("Oboe", "Clarinet", "Flute")), ("low_reed", ("Bassoon", "Flute", "Clarinet")), ("trumpet", ("Trumpet",))):
        name = next((n for n in names if n not in taken and n not in out.values()), None)
        if name:
            out[part] = name
    return out


def strings(chords, total: float, scale, engine: str, velocity, low: int = 53) -> list:
    """I secondi violini e le viole. 'velocity': la forza a ogni battito. Nel piano le note ribattute lasciano respirare la battuta."""
    out = []
    for k in range(int(round(2 * total))):
        t = k / 2.0
        grip = _grip(_span_at(chords, t), scale, low)
        v = velocity(t)
        if engine == "ribattute" and v < 84 and k % 8 in (0, 4):
            continue
        if engine == "ribattute":
            out.append((t, 0.5, grip, v - (0 if k % 8 == 0 else 6 if k % 2 == 0 else 10)))
        elif engine == "spezzato":
            out.append((t, 0.5, [grip[(0, 2, 1, 2)[k % 4] % len(grip)]], v - (0 if k % 4 == 0 else 8)))
        elif engine == "sincope" and k % 2 and k % 8 != 7:
            out.append((t, 1.0, grip, v))
        elif engine == "sincope" and k % 8 == 0:
            out.append((t, 0.5, grip, v))
        elif engine == "colpi" and k % 2 == 0 and k % 8:
            out.append((t, 0.5, grip, v - (0 if k % 8 == 4 else 6)))
        elif engine == "tenute" and k % 4 == 0:
            out.append((t, min(2.0, until_change(chords, t, total) - t), grip, v - 4))
    return out


def basses(chords, total: float, engine: str, velocity) -> list:
    """I violoncelli: il passo di quarti nel forte, la nota per mezza battuta nel piano; prima della cadenza salgono per grado."""
    out = []
    for beat in range(int(round(total))):
        span = _span_at(chords, float(beat))
        root = _at(span.root_pc, 36)
        third = _at(span.root_pc + (span.third or 4), 36)
        v = velocity(float(beat))
        if engine in ("ribattute", "colpi", "sincope"):
            low = root if beat % 4 != 2 or v < 84 else third
            if v >= 84 and beat % 8 >= 4 and engine != "colpi":         # nel forte la seconda battuta a crome
                out += [(beat + h, 0.5, [low], v - (0 if beat % 4 == 0 and not h else 8)) for h in (0.0, 0.5)]
            elif v >= 84 or beat % 2 == 0 or beat % 8 == 7:
                out.append((float(beat), 1.0, [low], v - (0 if beat % 4 == 0 else 6)))
        elif beat % 2 == 0:
            out.append((float(beat), 2.0, [root if beat % 4 == 0 or _span_at(chords, beat - 2.0) is not span else third], v))
    return out


def link(chords, start: float, total: float, scale, seed: str) -> list:
    """La linea di crome che dalla cadenza porta alla frase dopo: [(inizio, durata, MIDI)], nel registro dei bassi."""
    steps = [m for m in range(36, 62) if m % 12 in scale]
    span = _span_at(chords, start + 1e-6)
    first = min(range(len(steps)), key=lambda i: (abs(steps[i] - _at(span.root_pc, 41)), i))
    shape = random.Random(f"{seed}/ponte").choice(((0, 1, 2, 3), (0, 2, 1, 3), (4, 3, 2, 1), (0, 1, 2, 4)))
    count = int(round(2 * (total - start)))
    return [(start + k / 2.0, 0.5, steps[min(len(steps) - 1, first + shape[(4 - count + k) % 4])]) for k in range(count)]


def brass_and_drums(chords, bars: int, tonic: int, low: int, forte, velocity: int, figure, rest=()) -> list:
    """I corni, le trombe o i timpani: solo tonica e dominante, solo dove l'orchestra suona forte e l'accordo le contiene.
    'rest': le battute su quattro in cui tacciono."""
    out = []
    for bar in range(bars):
        if bar % 4 in rest:
            continue
        for s, d in figure[bar % len(figure)]:
            t = 4.0 * bar + s
            if not forte(t):
                continue
            pcs = _pcs(_span_at(chords, t))
            pc = next((p for p in (tonic % 12, (tonic + 7) % 12) if p in pcs), None)
            if pc is not None:
                out.append((t, d, [_at(pc, low)], velocity - (0 if s == 0 else 8)))
    return out


def band(c: dict, bodies: Dict[str, str], chords, role: str, scale_pcs, tonic: int, total: float, level: str, turn: int = 0,
         last_chorus: bool = False, fill_last: bool = True, crash: bool = False, ring: bool = False, opened: bool = False) -> Dict[str, str]:
    """Le parti riscritte di una sezione; "" se la parte tace. 'ring': il brano finisce qui, coi tre accordi."""
    from .bigband import _melody_notes, _write
    kind, scale, bars = kind_of(c), _seven(scale_pcs, tonic), int(round(total / 4.0))
    sung = _melody_notes(bodies.get("melody") or "") or []
    slow = kind == "cantabile"
    down = {"light": 6, "normal": 2}.get(level, 0)

    def forte(t: float) -> bool:
        """Dove suonano tutti: la seconda meta' del primo tema, la ripresa, la fine dello sviluppo, la chiusa del secondo tema, la coda."""
        if slow:                                             # il tempo lento e' quasi tutto piano
            return role == "end" or role == "verse" and turn > 0 and t >= total / 2 or role == "bridge" and t >= total / 2
        return role in ("intro", "end") or role == "verse" and (t >= total / 2 or turn > 0) \
            or role == "bridge" and t >= total / 2 or role in ("chorus", "loop") and t >= total * 3 / 4

    def force(t: float) -> int:
        if role == "bridge":                                 # il crescendo
            return int(76 + 22 * t / total) - down
        return (92 if forte(t) else 76) - down - (6 if slow else 0)
    stop, out = total - 4.0 if ring else total, {}
    ends = max((t + d for t, d, _p, _v in sung), default=total - 2.0)
    rests = not ring and ends <= total - 1.0 + 1e-6                     # il tema finisce prima della sezione: la cadenza
    pause = rests and bool(c.get("_before_growth"))                      # la pausa di tutti: una volta sola, prima dello sviluppo
    hush = max(ends, total - 2.0) if pause or rests and role in ("intro", "verse", "bridge") else total
    lead_in = [] if pause or hush >= total - 1e-6 else link(chords, hush, total, scale, f"{c['seeds']['comp']}/{role}/{turn}/{total}")
    hits = ((0.0, 1.0, 100), (1.0, 1.0, 96), (2.0, 2.0, 102)) if not slow else ((0.0, 4.0, 84),)

    def line(part: str, events: list, final) -> str:
        still = pause or part in ("horn", "trumpet", "pad")              # gli archi e i legni tengono la cadenza, piano
        events = [(t, min(d, hush - t), n, v) if still or t < hush - 1e-6 else (t, d, n, min(v, 72 - down)) for t, d, n, v in events
                  if not still or t < hush - 1e-6]
        if part == voice_in and lead_in:
            events = [(t, min(d, hush - t), n, v) for t, d, n, v in events if t < hush - 1e-6] + [(t, d, [p + shift_in], 80 - down) for t, d, p in lead_in]
        if ring:
            events = [(t, min(d, stop - t), n, v) for t, d, n, v in events if t < stop - 1e-6] + [(stop + s, d, final(_span_at(chords, stop)), v - down) for s, d, v in hits]
        events = within(events, c["instruments"][part], sung)
        return _write(events, total, 8) if events else ""

    # la linea che porta avanti la fanno a turno i legni e i bassi
    wood = next((p for p in ("comp2", "low_reed") if c["instruments"].get(p) in ("Flute", "Oboe", "Clarinet") and free_part(c, p)), None)
    voice_in = wood if wood and (turn + (role == "bridge")) % 2 == 0 else "bass"
    shift_in = 0 if voice_in == "bass" else 12 if c["instruments"][voice_in] == "Clarinet" else 24
    pick = random.Random(f"{c['seeds']['comp']}/sinfonica").randrange(2)
    pair = ENGINES[kind]
    engine = pair[pick] if role != "chorus" else "spezzato" if not slow else "tenute" if pair[pick] == "spezzato" else "spezzato"
    if role == "intro":                                      # gli accordi che aprono, poi il motore da solo
        blows = [(4.0 * b + s, d) for b in range(0, bars, 2) for s, d in ((0.0, 1.0), (1.5, 0.5), (2.0, 1.0))]
        rest = [e for e in strings(chords, total, scale, engine, force) if e[0] % 8 >= 4]
        comp = [(t, d, _grip(_span_at(chords, t), scale, 55), 96 - down - (20 if slow else 0)) for t, d in blows] + rest
        bass = [(t, d, [_at(_span_at(chords, t).root_pc, 36)], 96 - down - (20 if slow else 0)) for t, d in blows] + [e for e in basses(chords, total, engine, force) if e[0] % 8 >= 4]
    else:
        comp, bass = strings(chords, total, scale, engine, force), basses(chords, total, engine, force)
    if free_part(c, "comp"):
        out["comp"] = line("comp", _clear(sorted(comp, key=lambda e: e[0]), sung), lambda span: _grip(span, scale, 55))
    if free_part(c, "bass"):
        out["bass"] = line("bass", sorted(bass, key=lambda e: e[0]), lambda span: [_at(span.root_pc, 36)])
    lead, theme = c["instruments"].get("melody"), sung
    if role in ("chorus", "loop") and c["instruments"].get("reed") and lead not in ("Flute", "Oboe", "Clarinet") and sung:
        first = [n for n in sung if n[0] < total / 2 - 1e-6]                  # il secondo tema: la prima frase ai legni, la seconda ai violini
        own = [n for n in sung if n[0] >= total / 2 - 1e-6]
        if first and own and all(abs(2 * t - round(2 * t)) < 1e-6 and abs(2 * d - round(2 * d)) < 1e-6 for t, d, _p, _v in sung):
            out["melody"], theme = _write([(t, d, [p], v) for t, d, p, v in own], total, 8), first
            out["reed"] = _write(within([(t, d, [p], v) for t, d, p, v in first], c["instruments"]["reed"], ()), total, 8)

    def chords_held(low: int, voices: slice, where, velocity: int) -> list:
        """Le note tenute di due strumenti uguali, dove 'where' lo dice, fino al cambio d'accordo."""
        events, t = [], 0.0
        while t < total - 1e-6:
            end = min(until_change(chords, t, total), (t // 4 + 1) * 4)
            if where(t):
                events.append((t, end - t, _grip(_span_at(chords, t), scale, low)[voices], velocity + (6 if forte(t) else 0)))
            t = end
        return events

    def struck(events: list) -> list:
        """Nell'introduzione i fiati battono gli accordi con gli archi."""
        if role != "intro":
            return events
        return [(4.0 * b + s, d, _grip(_span_at(chords, 4.0 * b), scale, 64)[:2], 78 - down) for b in range(0, bars, 2) for s, d in ((0.0, 1.0), (1.5, 0.5), (2.0, 1.0))]
    # se il legno scelto e' il fagotto, fa lui il grave e il flauto aggiunto il primo legno
    top, deep = ("low_reed", "comp2") if c["instruments"].get("comp2") == "Bassoon" else ("comp2", "low_reed")
    if free_part(c, top):                                    # il primo legno: raddoppia il tema nel forte, nel piano risponde alla voce
        name = c["instruments"][top]
        double = [(t, d, [p + (12 if name == "Flute" and p + 12 <= 91 else 0)], 74 - down) for t, d, p, _v in sung if forte(t) and t % 16 < 8 or role == "end"] \
            if name in ("Flute", "Oboe") else []
        busy = {int(t // 4) for t, *_rest in double}
        held = struck(chords_held(64, slice(None), lambda t: forte(t) and int(t // 4) not in busy, 68 - down))
        talk = [e for e in answers(chords, sung, total, scale, 64, 86, 78 - down) if not forte(e[0])] if role in ("verse", "chorus", "bridge") else []
        events = sorted(double + held + talk, key=lambda e: e[0])
        out[top] = line(top, _clear(events, sung), lambda span: _grip(span, scale, 64)) if events or ring else ""
    if "reed" in c["instruments"] and "reed" not in out:     # l'altro legno: tiene l'armonia, nel piano solo in fondo alle frasi
        events = struck(chords_held(67, slice(0, 2), lambda t: forte(t) or t % 16 >= 8, 54 - down))
        out["reed"] = line("reed", _clear(events, sung), lambda span: _grip(span, scale, 67)[:2])
    if free_part(c, deep):                                   # i fagotti: nel forte coi bassi, nel piano due note tenute a turno coi legni
        low = [(t, d, [n[0] + 12], v - 16) for t, d, n, v in bass if forte(t)]
        soft = [] if role == "intro" else chords_held(48, slice(0, 2), lambda t: not forte(t) and (t % 16 < 8 if role != "chorus" else True), 58 - down)
        out[deep] = line(deep, _clear(sorted(low + soft, key=lambda e: e[0]), theme), lambda span: _grip(span, scale, 48)[:2])
    if free_part(c, "horn"):                                 # i corni: nel piano una nota tenuta in fondo alla frase
        long = (((0.0, 2.0), (2.0, 2.0)), ((0.0, 4.0),)) if slow else (((0.0, 1.0), (1.0, 0.5), (1.5, 0.5), (2.0, 2.0)), ((0.0, 4.0),))
        events = brass_and_drums(chords, bars, tonic, 55, forte, 84 - down, long, () if role in ("intro", "end") else (2,))
        if role != "intro":
            events += brass_and_drums(chords, bars, tonic, 55, lambda t: not forte(t), 66 - down, (((0.0, 4.0),),), (0, 1, 2) if not slow else (0, 1))
        events = sorted(events, key=lambda e: e[0])
        out["horn"] = line("horn", _clear(events, sung), lambda span: [_at(span.root_pc, 53), _at(span.root_pc, 53) + (span.third or 4)]) if events or ring else ""
    beats = (((0.0, 1.0),), ()) if slow else (((0.0, 1.0), (2.0, 0.5), (2.5, 0.5), (3.0, 1.0)), ((0.0, 1.0),))
    closes = lambda t: forte(t) and role != "chorus" or role == "chorus" and not slow and t >= total - 8.0
    if "trumpet" in c["instruments"]:                        # le trombe: coi timpani, la tonica e la dominante
        events = brass_and_drums(chords, bars, tonic, 67, closes, 78 - down, beats, () if role in ("intro", "end") else (1,))
        out["trumpet"] = line("trumpet", _clear(events, sung), lambda span: [_at(span.root_pc, 67)]) if events or ring else ""
    if free_part(c, "pad") and c["instruments"]["pad"] == "Timpani":
        events = brass_and_drums(chords, bars, tonic, 41, closes, 86 - down, beats, () if role in ("intro", "end") else (1, 2))
        out["pad"] = line("pad", events, lambda span: [_at(span.root_pc, 41)]) if events or ring else ""
    return out

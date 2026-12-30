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

import re
import random
from fractions import Fraction
from typing import List, Optional, Sequence, Tuple

from .melody_generate import _chord_pcs
from .rhythm_generate import _note_token

LEAD_LOW, LEAD_HIGH = 70, 81        # la prima tromba: dal la#4 al la5
SHOUT_HIGH = 84                     # nello shout fino al do6

# le risposte degli ottoni: (inizio, durata, accento) dall'inizio del buco del riff, in beat. Ogni brano ne usa due, alternate
# (la domanda e la risposta fra sezione e ottoni: prima era una sola figura, sempre uguale)
_ANSWERS = (
    ((0.5, 0.5, False), (1.0, 1.0, True)),                       # ba-DAH
    ((0.0, 0.5, False), (0.5, 0.5, False), (1.5, 1.0, True)),    # da-da ... DAH
    ((0.5, 0.5, True), (1.5, 0.5, True)),                        # due colpi staccati in levare
    ((0.0, 0.5, False), (0.5, 1.5, True)),                       # doo-WAH: la nota lunga che si apre
    ((0.0, 0.5, False), (0.5, 0.5, False), (1.0, 0.5, False), (1.5, 1.0, True)),   # ba-doo-ba-DAH
    ((0.5, 0.5, True), (1.0, 0.5, False), (1.5, 1.5, True)),     # il colpo, la nota di passaggio e quella tenuta
)
# le risposte corte, per i buchi di due tempi (fra un riff e l'altro): da-DAH e il colpo anticipato
_SHORT_ANSWERS = (((0.0, 0.5, False), (0.5, 1.0, True)), ((0.5, 1.0, True),))
_HIT = ((0.0, 0.5, True),)                                       # nel buco di un beat e mezzo: un colpo solo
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


def _events(body: str, octave: int = 4):
    """Gli eventi del testo di una parte. 'octave': quella di partenza dello strumento, dove una sigla senza ottava («Am») suona."""
    from core.notation import parse_track_text
    try:
        return parse_track_text(body, {}, default_octave=octave)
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
    """Il testo [N:] di accordi/note [(inizio, durata, note, velocity)] sulla griglia 'grid' (8 = ottavi); le pause fra uno e l'altro.
    Un quinto elemento e' l'abbellimento della nota ("$trem", "$arp")."""
    unit = 4.0 / grid
    tokens, cursor = [f"{grid}:"], 0.0
    for start, dur, notes, vel, *marks in sorted(events, key=lambda e: e[0]):
        if start < cursor - 1e-6:
            continue
        slots_gap = int(round((start - cursor) / unit))
        if slots_gap > 0:
            tokens.append(f"{slots_gap if slots_gap > 1 else ''}r")
        n = max(1, int(round(dur / unit)))
        names = [_note_token(p % 12, p // 12 - 1) for p in sorted(set(notes))]
        body = names[0] if len(names) == 1 else "[" + " ".join(names) + "]"
        tokens.append(f"{max(1, min(127, vel))}@ {n if n > 1 else ''}{body}{''.join(marks)}")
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
        # niente voce a un semitono dal tema o dalla sua ottava sotto (il baritono la raddoppia): seconda o nona minore
        voices = [v for v in voices if (pitch - v) not in (1, 11, 13)] or voices[:1]
        if voices:
            out.append((start, dur, voices, int(vel * 0.82)))
    return _write(out, total, grid) if out else None


def baritone(melody_body: str, total: float, low: int = 49, high: int = 69, chords=None) -> Optional[str]:
    """Il sax baritono della sezione: la prima voce (il tema) un'ottava sotto, due se serve, fra 'low' e 'high' (la sezione a
    cinque delle big band: il baritono raddoppia il contralto e da' il fondo alle voci strette). Con 'chords', sulle note fuori
    dall'accordo (i passaggi cromatici) scende alla nota dell'accordo piu' vicina sotto: nel grave stonerebbero con la ritmica.
    None se la melodia non si legge."""
    notes = _melody_notes(melody_body)
    if not notes:
        return None
    grid = 8 if _on_grid(notes, 0.5) else 16 if _on_grid(notes, 0.25) else None
    if grid is None:
        return None
    out = []
    for start, dur, pitch, vel in notes:
        bari = pitch - 12
        while bari > high and bari - 12 >= low:
            bari -= 12
        if chords:
            pcs = _four_pcs(_chord_at(chords, start))
            below = [m for m in range(bari, bari - 6, -1) if m % 12 in pcs and m >= low and (pitch - m) % 12 not in (1, 11)]
            if bari % 12 not in pcs and below:
                bari = below[0]
        if bari >= low:
            out.append((start, dur, [bari], int(vel * 0.8)))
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
    ("chorus", "verse"), il ponte ("bridge": le stesse risposte, piu' piano, al posto del tappeto) e l'ultima A ("end", lo
    shout); None negli altri ruoli (resta il tappeto dei background)."""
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
    elif role in ("chorus", "verse", "bridge", "solo"):
        notes = _melody_notes(melody_body or "")
        if role == "solo":                                   # dietro l'assolo: i riff di sottofondo, una battuta si' e una no
            notes = [(k * 2 * bar_beats, bar_beats, 0, 0) for k in range(int(total // (2 * bar_beats)))]
        if not notes:
            return None
        # due risposte per brano, alternate (lo stesso seme per tutte le sezioni: e' un arrangiamento); nel ponte piu' piano
        pair = rng.sample(range(len(_ANSWERS)), 2)
        soft = {"bridge": 14, "solo": 24}.get(role, 0)
        prev = None
        for k, (a, b) in enumerate(_gaps(notes, total, bar_beats)):
            # mezzo beat di respiro prima che il riff riparta: la figura della coppia se ci sta intera, se no la piu' lunga che ci sta
            # (nei buchi corti le due risposte corte si alternano anche loro)
            room = b - 0.5 - a
            fits = [f for f in (_ANSWERS[pair[k % 2]], _SHORT_ANSWERS[k % 2], _SHORT_ANSWERS[(k + 1) % 2], _HIT)
                    if f[-1][0] + f[-1][1] <= room + 1e-6]
            figure = fits[0] if fits else ()
            placed = [(a + start, dur, accent) for start, dur, accent in figure]
            target = None
            for t, dur, accent in placed:
                span = _chord_at(chords, t)
                if target is None or accent:
                    target = _lead(span, prev)
                if accent:
                    prev = top = target
                else:                                            # le note prima dell'accento salgono verso di lui
                    below = [m for m in range(target - 7, target) if m % 12 in _four_pcs(span) and m >= LEAD_LOW - 3]
                    top = below[-1] if below else target
                events.append((t, dur, [top] + block_below(top, span), (112 if accent else 96) - soft))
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
    # gli attacchi che la batteria sottolinea (con la cassa): le note lunghe e quelle che aprono una frase, non ogni croma
    # dello shout (la cassa su ogni nota appesantiva lo swing)
    hits, end = [], None
    for start, dur, _n, _v in sorted(events, key=lambda e: e[0]):
        if end is None or dur >= 1.0 - 1e-6 or start - end >= 0.5 - 1e-6:
            hits.append(start)
        end = start + dur
    return _write(events, total, 8), hits


def freddie_green(chords, total: float, bar_beats: float, low: int = 50, high: int = 62) -> Optional[str]:
    """La chitarra ritmica delle big band (Freddie Green, con Count Basie): quattro quarti per battuta, due note sole, la terza e
    la settima dell'accordo (la sesta sul maggiore senza settima) fra 'low' e 'high', ognuna vicina alla precedente; il due e il
    quattro un po' piu' forti. Lascia il registro dei sassofoni e le note di colore ai fiati: le triadi con none e seste della
    chitarra a quarti urtavano con la sezione. None senza accordi."""
    if not chords:
        return None
    out, prev, beat = [], None, 0.0
    while beat < total - 1e-6:
        span = _chord_at(chords, beat)
        third = (span.root_pc + (span.third or 4)) % 12
        top = (span.root_pc + (span.seventh if span.seventh is not None else (9 if (span.third or 4) == 4 else 10))) % 12
        best = None
        for a in range(low, high + 1):
            if a % 12 not in (third, top):
                continue
            other = top if a % 12 == third else third
            b = next((m for m in range(a + 1, a + 12) if m % 12 == other), None)
            if b is None or b > high + 2:
                continue
            cost = abs(a - prev[0]) + abs(b - prev[1]) if prev else abs(a - (low + high) // 2)
            if best is None or cost < best[0]:
                best = (cost, [a, b])
        if best:
            prev = best[1]
            accent = int(round((beat % bar_beats))) % 2 == 1
            out.append((beat, 0.5, prev, 74 if accent else 66))
        beat += 1.0
    return _write(out, total, 8) if out else None


_UNITS = {"2:": 2.0, "4:": 1.0, "8:": 0.5, "16:": 0.25, "32:": 0.125, "4T:": 2 / 3.0, "8T:": 1 / 3.0, "16T:": 1 / 6.0}
_TOKEN = re.compile(r"\d*\[[^\]]*\](?:\$\w+)*~?|\S+")
_VEL = re.compile(r"\d+@$")
_REST = re.compile(r"\d*r~?$")
_PLINKS = {"major": (-5, -3, 0), "minor": (-5, -2, 0)}      # sol la do (in minore sol sib do): le tre note acute del pianoforte


def _slots(token: str) -> int:
    m = re.match(r"\d+", token)
    return int(m.group(0)) if m else 1


def basie_ending(text: str, total: float, bar_beats: float, tonic: int = 0, mode: str = "major", plinks: bool = False) -> str:
    """L'ultima battuta alla Count Basie: la band tace per tre tempi (con 'plinks' il pianoforte ci mette le sue tre note acute,
    plink plink plink) e tutti insieme chiudono sul quarto con il colpo finale (lo stesso accordo o la stessa nota che la parte
    suonava sul primo tempo dell'ultima battuta). Il testo com'era se non si legge o se nessuna nota attacca sul barline."""
    tokens = _TOKEN.findall(text)
    if not tokens or tokens[0] not in _UNITS or bar_beats < 3:
        return text
    unit, at = _UNITS[tokens[0]], total - bar_beats
    kept, t, final = [tokens[0]], 0.0, None
    for tok in tokens[1:]:
        if tok == "|":
            continue
        if _VEL.match(tok):
            if t < at - 1e-6:
                kept.append(tok)
            continue
        if t < at - 1e-6:
            if t + _slots(tok) * unit > at + 1e-6:
                return text                                  # una nota che scavalca l'ultima battuta: com'era
            kept.append(tok)
        elif final is None and not _REST.match(tok):
            if abs(t - at) > 1e-6:
                return text
            final = re.sub(r"^\d+", "", tok).rstrip("~")
        t += _slots(tok) * unit
    if final is None or abs(t - total) > 1e-6:
        return text
    for i in range(len(kept) - 1, 0, -1):                 # la legatura verso l'ultima battuta si scioglie
        if not _VEL.match(kept[i]):
            kept[i] = kept[i].rstrip("~")
            break
    n = lambda beats: max(1, int(round(beats / unit)))
    fmt = lambda count, tok: tok if count == 1 else f"{count}{tok}"
    names = ("c", "c#", "d", "d#", "e", "f", "f#", "g", "g#", "a", "a#", "b")
    if plinks:
        root = (84 if tonic <= 5 else 72) + tonic
        for step in _PLINKS.get(mode, _PLINKS["major"]):
            p = root + step
            short = n(0.5)
            kept += ["72@", fmt(short, f"{names[p % 12]}*{p // 12 - 1}")] + ([fmt(n(1.0) - short, "r")] if n(1.0) > short else [])
    else:
        kept.append(fmt(n(3.0), "r"))
    kept += ["112@", fmt(n(bar_beats - 3.0), final)]
    return " ".join(kept)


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
                items[i] = _Item(item.start, item.end, "[" + inner + " kick]", item.velocity)   # il piatto resta al suo volume
            break
    try:
        return _emit(grid, unit, items)
    except Exception:
        return drums

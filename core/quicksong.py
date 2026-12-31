"""
SoundText Mobile, fase 3: «Un brano in 60 secondi», la versione estesa.

Genere, atmosfera e durata (e, volendo, tonalita', tempo, metrica, forma, organico, melodia, finale, modulazione e
le scelte di ogni parte) diventano un brano completo con i generatori che il motore ha gia': giro armonico,
accompagnamento, basso, batteria, melodia. Ogni genere e' una riga di GENRES; ogni atmosfera una di MOODS. Il brano
si scrive in box, uno per sezione e per traccia, come nella vista Struttura.

Ogni parte (giro armonico, batteria, basso, accompagnamento...) ha il suo seme: «Un'altra» per una parte cambia solo
quello, e una parte con il lucchetto tiene il suo. Le scelte si salvano nel brano (un commento «// quick: {...}») e
con le stesse scelte e gli stessi semi esce lo stesso brano.
"""

import logging
import json
import random
import re
from typing import Dict, List, Optional, Tuple

from core import varianti
from core.humanize_text import humanize_drums, humanize_part
from core.i18n import tr

log = logging.getLogger(__name__)

from .quicksong_data import (  # noqa: F401  (i dati stanno in quicksong_data.py; qui con gli stessi nomi di sempre)
    _OWN_PROGS, _OWN_SHORT, _OTHER_MODE, GENRES, MOODS, DURATIONS, FORMS, ENSEMBLES, MELODIES, ENERGY_CURVES, ENDINGS, PARTS, _MELODY_STYLE, MOODS_DATA, _MOOD_COLOR,
    _TONE, _NO_TONE_GENRES, _ADD_PART_GENRES, _MOOD_DRUM_GENRES, _ENSEMBLE_PARTS, GENRES_DATA, _SOLO_GENRES, _GENRE_MAIN_MELODY,
    _GENRE_CHORD_COLOR, _OWN_CHORD_GENRES, _SLAP_BASS_STYLES, _LOW_COMP_STYLES, _GENRE_HORN_OCTAVE, _STEADY_BASS_GENRES, _STEADY_COMP_GENRES, _ACOUSTIC_BASSES,
    _ALWAYS_NORMAL, _PART_ALWAYS_NORMAL, _SECTION_LIFT, _GENRE_PART_VELOCITY, _GENRE_INSTRUMENT_VELOCITY, _GENRE_MELODY_OCTAVE, _BASS_ON_KICK,
    _REGISTER_STAND_IN, _GENRE_COMP_OCTAVE, _NEW_MOODS, _GENRE_CHARACTER, _GENRE_SCALE, _GENRE_FIGURE, TRITONE_GENRES,
    _GENRE_SYNCOPATION, _GENRE_APPOGGIATURA, BENDABLE, _GENRE_INSTRUMENTS, _HORN_STYLE, _GENRE_HARM, _MAJOR_GENRES, _HARM_FOR,
    _VILLAGE_LEADS, _VILLAGE_SOFT, _VILLAGE_ROOM, _VILLAGE_WINDS, _VILLAGE_REPLIES, _MOOD_PROGS, _PROG_POOLS, _PROG_POOL_OF, _FUSION_PROGS, _GUITAR_PROGS, _BALKAN_PROGS, _REGGAE_PROGS, _HIPHOP_PROGS, _CONCERT_PROGS, _CLUB_PROGS, _VILLAGE_PROGS, _ROOM_PROGS, _METAL_PROGS, _BASS_ALTS, _DRUM_ALTS, _SWAP_COMP, _INSTRUMENT_ALTS_GENRE, _INSTRUMENT_ALTS, _COMP_ALTS,
    _BUSY_DRUM_GENRES, _MELODY_ALTS, _GENRE_SWING, _SWING_PARTS, _GENRE_FX, _GENRE_KIT, _PLAIN_CHORD, _ROOT_PC, _ENTER,
    _ENTER_FADE, _FADE_PARTS, _HORN_ANSWER_GENRES, _GENRE_ENTER, _GROOVE_INTRO, _GENRE_BREAK, _BREAK_PARTS, _GENRE_ENDING,
    _FINAL_CHORD, _FINAL_HITS, _LAST_CHORD, _FINAL_INTERVAL, _NOTE_IN_CHORD, _FINAL_SYMBOL, _CHORD_TOKEN, _GENRE_SECOND_VOICE,
    _VERSE_MELODY_STYLE, _GENRE_VERSE_MELODY, _DANCE_VERSE_GENRES, _BLUES_HEAD_ROLES, _GENRE_INTRO_INTENSITY, _COMFORT_HIGH, _NO_COMFORT_HIGH,
    _OCTAVE_LIFT_HIGH, _SCREAM, _NAMES_SHARP, _NAMES_FLAT, _KEYS, _KEY_WEIGHTS, _KEY_FAMILY, _GENRE_FLAVORS, _CHART_GENRES,
    _LEVELS, _ORGAN_VELOCITY, _INSTRUMENT_VELOCITY, _PART_VELOCITY, _PART_INSTRUMENT_VELOCITY, _CLASSICAL, _GENRE_CHORD_STYLE,
    _KEY_NAMES, _SYMBOL_NOTE, _FILL_SECONDS, _CHART_MELODY_ROLE, _CHART_SECTION,
    _STANDARD_MELODY_ROLE, _LYRIC_MOODS, _STANDARD_BRIDGES, _ROCKNROLL_MELODY_ROLE, _SOLO_CHORUS_GENRES,
)



def energy_levels(curve: str, count: int) -> List[str]:
    """Il livello ("light", "normal", "full") di ognuna delle 'count' sezioni mobili lungo una curva dell'energia: sale, picco
    (sale fino a due terzi e poi cala) o cala. Lista vuota se la curva non esiste."""
    if curve not in ENERGY_CURVES:
        return []
    out = []
    for pos in range(count):
        e = pos / (count - 1) if count > 1 else 1.0
        height = {"sale": e, "cala": 1.0 - e, "picco": 1.0 - abs(e - 0.7) / 0.7}[curve]
        out.append("light" if height < 0.34 else "normal" if height < 0.67 else "full")
    return out






def _style_kicks(style: str, bars: int, bar_beats: float) -> List[float]:
    """I colpi di cassa del disegno principale di uno stile di batteria, battuta per battuta (in beat dall'inizio)."""
    from .rhythm_generate import DRUM_STYLES
    main = (DRUM_STYLES.get(style) or {}).get("main") or []
    if not main:
        return []
    step = bar_beats / len(main)
    return [round(b * bar_beats + i * step, 6) for b in range(bars) for i, hits in enumerate(main)
            if hits and any(name == "kick" for name, _v in hits)]


def _fold_into_range(text: str, instrument_name: str) -> str:
    """Le note fuori dall'estensione dello strumento rimesse dentro di un'ottava (o piu') alla volta."""
    from .instruments import get_instrument
    from .rhythm_generate import pitch_to_midi
    if instrument_name == "Tuba":
        return text                        # la tuba suona il basso sotto la sua estensione di catalogo, dove sta una tuba vera
    instrument = get_instrument(instrument_name)
    low, high = instrument.range_low, instrument.range_high

    def fold(m):
        octave = int(m.group(3))
        midi = pitch_to_midi(m.group(2), octave)
        while midi > high and midi - 12 >= low:
            midi, octave = midi - 12, octave - 1
        while midi < low and midi + 12 <= high:
            midi, octave = midi + 12, octave + 1
        return f"{m.group(1)}{m.group(2)}*{octave}"
    return re.sub(r"(?<![\w*])(\d*)([a-g][#b]?)\*(\d)", fold, text)


def _melody_octave(genre: str, key: str) -> Optional[int]:
    """L'ottava di partenza della melodia del genere (_GENRE_MELODY_OCTAVE): con la tonica da fa in su un'ottava sotto, perche'
    la melodia si centra sulla tonica e da fa5 arriverebbe al re6."""
    octave = _GENRE_MELODY_OCTAVE.get(genre)
    if octave is None:
        return None
    from .rhythm_generate import parse_key
    return octave if parse_key(key)[0] < 5 else octave - 1

for _mood, _genres in _NEW_MOODS.items():
    for _g in _genres:
        if _mood not in GENRES_DATA[_g]["moods"]:
            GENRES_DATA[_g]["moods"] = tuple(GENRES_DATA[_g]["moods"]) + (_mood,)




def _figures_for(genre: str, instrument: str) -> str:
    """Le figure della melodia del genere che lo strumento sa suonare (niente bend sul pianoforte)."""
    return ",".join(f for f in _GENRE_FIGURE.get(genre, "").split(",") if f and (f not in ("blue_bend", "blue_slide") or instrument in BENDABLE))







def swing_word(genre: str, bpm: int, override=None) -> str:
    """La parola di swing (swing=64...) da mettere in testa a un box di melodia, accompagnamento o basso; "" se il genere non la chiede.
    override: un numero da 50 (dritto) a 80, o None per il valore del genere."""
    if override not in (None, ""):
        try:
            v = max(50, min(80, int(float(override))))
        except (TypeError, ValueError):
            return ""
        word = _GENRE_SWING.get(genre, ("swing",))[0]
        return f"{word}={v}" if v != 50 else ""
    if genre not in _GENRE_SWING:
        return ""
    word, value, ref = _GENRE_SWING[genre]
    if ref:
        value = max(56, min(66, int(round(value + (ref - bpm) * 0.1))))
    return f"{word}={value}"





def _kit_name(kit: str) -> str:
    return {"brush": tr("BatteriaSpazzole"), "jazz": tr("BatteriaJazz"), "room": tr("BatteriaSala"),
            "electronic": tr("BatteriaElettronica"), "power": tr("BatteriaPotente"), "orchestra": tr("BatteriaOrchestra")}[kit]




def _melody_scale(genre: str, tonic: int, mode: str) -> set:
    """Le note (classi di altezza) della scala che la melodia del genere usa, come in generate_phrase_melody."""
    from .melody_generate import MAJOR_SCALE, MINOR_SCALE, SCALE_KINDS
    kind = SCALE_KINDS.get(_GENRE_SCALE.get(genre, ""))
    index = 0 if mode == "major" else 1
    steps = kind[index] if kind and kind[index] else (MAJOR_SCALE if mode == "major" else MINOR_SCALE)
    return {(tonic + s) % 12 for s in steps}


def _color_chords(progression: str, tonic: int, how: str, scale=None) -> str:
    """L'armonia dell'atmosfera: le triadi semplici del giro prendono la settima ("seventh": maj7, m7 e la dominante) o la tensione
    ("tension": la tonica minore con la settima maggiore, la dominante); gli accordi che hanno gia' un colore (di settima, di nona,
    sospesi) restano come sono. Il colore lo suonano gli accompagnamenti, i tappeti, i fiati e la melodia, che lo riceve
    nei suoi accordi (ne evita le note vicine): per questo, se si passa la scala della melodia, la settima si aggiunge solo
    dove sta nella scala; altrimenti l'accordo resta una triade e melodia e accompagnamento non si contraddicono."""
    out = []
    for tok in progression.split():
        m = _PLAIN_CHORD.match(tok)
        if not m:
            out.append(tok)
            continue
        count, root, minor = m.groups()
        pc = (_ROOT_PC[root[0]] + root.count("#") - root[1:].count("b")) % 12
        degree = (pc - tonic) % 12
        if how == "extended":                                       # la fusion: le none (add9, m9, 9), se stanno nella scala
            # sugli accordi maggiori la nona senza la settima maggiore: la melodia si posa spesso sulla fondamentale, che
            # contro la settima maggiore dell'accompagnamento fa una seconda minore
            quality = ("m9" if minor else "9" if degree == 7 else "add9")
            if quality == "add9":
                out.append(f"{count}{root}{quality if scale is None or (pc + 2) % 12 in scale else ''}")
                continue
            if scale is not None:
                seventh = (pc + (10 if quality in ("m9", "9") else 11)) % 12
                if seventh not in scale:
                    quality = minor
                elif (pc + 2) % 12 not in scale:
                    quality = {"m9": "m7", "9": "7"}[quality]
            out.append(f"{count}{root}{quality}")
            continue
        if how == "seventh":
            quality = ("m7" if minor else "7" if degree == 7 else "maj7")
        else:                                                       # tension
            quality = "mMaj7" if (minor and degree == 0) else ("7" if (not minor and degree == 7) else minor)
        if scale is not None and quality != minor:
            seventh = (pc + (11 if quality in ("maj7", "mMaj7") else 10)) % 12
            if seventh not in scale:
                quality = minor                      # la settima non e' nella scala della melodia: resta la triade
        out.append(f"{count}{root}{quality}")
    return " ".join(out)


def _mood_fx(genre: str, mood: str) -> Tuple[str, ...]:
    """Gli effetti di partenza: quelli del genere, con quelli dell'atmosfera al posto di quelli dello stesso tipo (un riverbero
    sostituisce l'altro) e in piu' per gli altri."""
    rows = {r.split(":")[0]: r for r in _GENRE_FX.get(genre, ())}
    rows.update({r.split(":")[0]: r for r in _MOOD_COLOR.get(mood, {}).get("fx", ())})
    return tuple(rows.values())


_FADE_FROM, _FADE_TO = 0.85, 0.25          # il volume all'inizio e alla fine dello sfumato
for _genre in _GROOVE_INTRO:
    for _part in ("bass", "drums"):
        _GENRE_ENTER.setdefault(_genre, {}).setdefault(_part, ("intro", "verse", "chorus", "bridge", "solo", "end", "loop"))
_GENRE_ENTER.setdefault("valzer", {}).setdefault("bass", ("intro", "verse", "chorus", "bridge", "solo", "end", "loop"))



def _color_last_chord(progression: str, quality: str) -> str:
    """L'ultimo accordo del giro con il colore del genere (C -> C6, C7, Cmaj9), se e' un accordo maggiore o di settima."""
    m = _LAST_CHORD.search(progression.rstrip())
    if not m or m.group(3) not in ("", "7", "maj7", "6", "9", "maj9"):
        return progression
    return progression.rstrip()[:m.start()] + m.group(1) + m.group(2) + quality + m.group(4)






def _color_last_voicing(body: str, key: str, quality: str) -> str:
    """L'ultimo accordo dell'accompagnamento con il colore del genere (la sesta, la settima o la nona della tonica): il giro finisce
    su C6, C7 o Cmaj9 e l'accompagnamento lo fa sentire. L'ultimo accordo e' un simbolo («C», «Cmaj7»: il colore prende il posto della
    qualita') o un blocco di note (la nota di colore va sotto la piu' alta). Solo in maggiore: sulla tonica minore la sesta maggiore
    stride. Un ultimo accordo che non e' quello della tonica resta com'e'."""
    from .rhythm_generate import _note_token, parse_key
    if quality not in _FINAL_INTERVAL:
        return body
    tonic, mode, _flats = parse_key(key)
    if mode != "major":
        return body
    chords = list(_CHORD_TOKEN.finditer(body))
    if not chords:
        return body
    last = chords[-1]
    token = last.group(1)
    names = {"c": 0, "d": 2, "e": 4, "f": 5, "g": 7, "a": 9, "b": 11}
    m = _FINAL_SYMBOL.match(token)
    if m:
        root = (_ROOT_PC[m.group(2)[0]] + m.group(2).count("#") - m.group(2)[1:].count("b")) % 12
        if root != tonic % 12:
            return body
        return body[:last.start(1)] + m.group(1) + m.group(2) + quality + (m.group(4) or "") + body[last.end(1):]
    inner = re.match(r"\d*\[([^\]]+)\]$", token)
    if not inner:
        return body
    notes = [12 * (int(o) + 1) + names[n[0]] + n.count("#") - n[1:].count("b") for n, o in _NOTE_IN_CHORD.findall(inner.group(1))]
    if not notes or notes[0] % 12 != tonic % 12 and tonic % 12 not in {n % 12 for n in notes}:
        return body                                       # l'ultimo accordo non e' quello della tonica
    color = (tonic + _FINAL_INTERVAL[quality]) % 12
    if color in {n % 12 for n in notes}:
        return body
    top = max(notes)
    pitch = top - ((top - color) % 12 or 12)
    if pitch < min(notes):
        return body
    tokens = inner.group(1).split() + [_note_token(pitch % 12, pitch // 12 - 1)]
    tokens.sort(key=lambda t: 12 * (int(t.split("*")[1]) + 1) + names[t[0]] + t.split("*")[0].count("#") - t.split("*")[0][1:].count("b"))
    mult = re.match(r"\d*", token).group(0)
    return body[:last.start(1)] + mult + "[" + " ".join(tokens) + "]" + body[last.end(1):]


def _final_hits(drums: str) -> str:
    """I tre colpi finali della marcia (ta-ta-ta'): al posto del colpo solo dell'ultima battuta, tre colpi a crome."""
    tail = re.search(r"(\d+@ )?\[crash kick\] 15r\s*$", drums)
    if not drums.lstrip().startswith("16:") or not tail:
        return drums
    return drums[:tail.start()] + "100@ [snare kick] r 105@ [snare kick] r 120@ [crash kick] 11r"





def _enters(genre: str, part: str, verse_melody: bool = False) -> Tuple[str, ...]:
    """I ruoli delle sezioni in cui suona una parte: quelli del genere o quelli di sempre (con la strofa per la melodia)."""
    roles = _GENRE_ENTER.get(genre, {}).get(part, _ENTER[part])
    if part == "melody" and verse_melody and "verse" not in roles and genre != "hiphop":      # nell'hip hop la strofa e' di chi rappa
        roles = roles + ("verse",)
    return roles


# ------------------------------------------------------------ etichette

def _track_label(key: str) -> str:
    """Il nome (tradotto, un identificatore) di una traccia che il genere chiama per ruolo e non per strumento."""
    return {"right": tr("ManoDestra"), "left": tr("ManoSinistra"), "melody": tr("Melodia"), "accomp": tr("Accompagnamento"),
            "soprano": tr("Soprano"), "inner": tr("VociInterne"), "pedal": tr("Pedale"),
            "guitar2": tr("SecondaChitarra"), "violin1": tr("PrimoViolino"), "violin2": tr("SecondoViolino"), "mandolin": tr("Mandolino")}.get(key, key)


def _genre_labels() -> Dict[str, str]:
    return {"pop": tr("Pop"), "rock": tr("Rock"), "ballata": tr("Ballata"), "bossa": tr("Bossa nova"), "jazz": tr("Jazz"),
            "swing": tr("Swing"), "funk": tr("Funk"), "soul": tr("Soul"), "disco": tr("Disco"), "lofi": tr("Lo-fi"),
            "elettronica": tr("Elettronica"), "orchestrale": tr("Orchestrale"), "blues": tr("Blues"), "reggae": tr("Reggae"),
            "country": tr("Country"), "punk": tr("Punk"), "metal": tr("Metal"), "rocknroll": tr("Rock'n'roll"),
            "samba": tr("Samba"), "chacha": tr("Cha-cha-cha"), "valzer": tr("Valzer"), "marcia": tr("Marcia"),
            "ballata68": tr("Ballata 6/8"), "afro68": tr("Etnico 6/8"), "balcanico78": tr("Balcanico 7/8"),
            "ska": tr("Ska"), "grunge": tr("Grunge"), "hiphop": tr("Hip hop"), "polka": tr("Polka (liscio)"),
            "mazurka": tr("Mazurka (liscio)"), "tarantella": tr("Tarantella"), "pianosolo": tr("Pianoforte solo"),
            "chitarrasola": tr("Chitarra sola"), "minuetto": tr("Minuetto"), "preludio": tr("Preludio"), "corale": tr("Corale"),
            "bigband": tr("Big band"), "fusion": tr("Fusion"), "newwave": tr("New wave"), "psichedelico": tr("Rock psichedelico"),
            "modale": tr("Jazz modale"), "bluesacustico": tr("Blues acustico"), "rurale": tr("Folk rurale"), "folk": tr("Folk d'autore"), "sinfonica": tr("Sinfonica classica"),
            "quartetto": tr("Quartetto d'archi"), "concerto": tr("Concerto barocco"), "notturno": tr("Notturno"),
            "reel": tr("Reel irlandese"), "tango": tr("Tango"), "napoletana": tr("Canzone napoletana"),
            "ragtime": tr("Ragtime"), "klezmer": tr("Klezmer"), "gospel": tr("Gospel"), "flamenco": tr("Flamenco"), "rumba": tr("Rumba gitana"), "salsa": tr("Salsa")}


def _mood_labels() -> Dict[str, str]:
    return {"allegra": tr("allegra"), "malinconica": tr("malinconica"), "tesa": tr("tesa"), "epica": tr("epica"),
            "calma": tr("calma"), "sognante": tr("sognante"), "misteriosa": tr("misteriosa"), "romantica": tr("romantica"),
            "nostalgica": tr("nostalgica"), "festosa": tr("festosa"), "oscura": tr("oscura"), "giocosa": tr("giocosa"),
            "solenne": tr("solenne"), "drammatica": tr("drammatica"), "serena": tr("serena"), "energica": tr("energica"),
            "sensuale": tr("sensuale"), "avventurosa": tr("avventurosa"), "ipnotica": tr("ipnotica"),
            "intima": tr("intima"), "grintosa": tr("grintosa"), "elegante": tr("elegante")}


def _form_labels() -> Dict[str, str]:
    return {"loop": tr("loop di 8 battute"), "canzone": tr("strofa e ritornello"), "aaba": tr("AABA"),
            "blues": tr("blues di 12 battute"), "ponte": tr("canzone con ponte"), "binaria": tr("binaria (A A B B)")}


def _ensemble_labels() -> Dict[str, str]:
    return {"piano": tr("solo piano"), "acustica": tr("band acustica"), "elettrica": tr("band elettrica"),
            "elettronica": tr("elettronico"), "orchestra": tr("orchestra")}


def _melody_labels() -> Dict[str, str]:
    return {"nessuna": tr("nessuna"), "cantabile": tr("cantabile"), "vivace": tr("vivace"), "ballata": tr("ballata"),
            "aaba": tr("AABA")}


def _energy_labels() -> Dict[str, str]:
    return {"sale": tr("sale"), "picco": tr("sale e poi cala"), "cala": tr("cala")}


def _ending_labels() -> Dict[str, str]:
    return {"cadenza": tr("cadenza"), "rallentando": tr("rallentando"), "sfumato": tr("sfumato")}


def _part_labels() -> Dict[str, str]:
    return {"progression": tr("Giro armonico"), "comp": tr("Accompagnamento"), "comp2": tr("Secondo accompagnamento"),
            "horn": tr("Ottoni"), "pad": tr("Archi (strato)"), "harm": tr("Seconda voce"), "bass": tr("Basso"), "drums": tr("Batteria"), "melody": tr("Melodia")}


def _duration_label(seconds: int) -> str:
    if seconds < 60:
        return tr("{n} secondi", n=seconds)
    minutes, rest = divmod(seconds, 60)
    if rest == 0:
        return tr("1 minuto") if minutes == 1 else tr("{n} minuti", n=minutes)
    return tr("{m} min {s} s", m=minutes, s=rest)


def quick_choices() -> dict:
    """Le scelte di «Un brano in 60 secondi» con le etichette nella lingua dell'interfaccia, e per ogni genere
    quello che la sua ricetta prevede: metrica, tempo, atmosfere ammesse, forma, organico e gli stili delle parti."""
    from core import rhythm_generate as rg
    from core.generate_labels import generator_labels
    labels = generator_labels()
    genre_labels, mood_labels = _genre_labels(), _mood_labels()
    styles = {"drums": [{"value": v, "label": l} for v, l in labels["drums"]],
              "bass": [{"value": v, "label": l} for v, l in labels["bass"]],
              "comp": [{"value": v, "label": l} for v, l in labels["comping"]],
              "progression": [{"value": v, "label": l, "mode": rg.PROGRESSION_STYLES[v]["mode"]} for v, l in labels["progression"]]}
    # gli stili personali importati dal computer (engine.install_user_styles) si aggiungono alle liste
    try:
        from core import user_styles as us
        for target, kind in (("drums", "drums"), ("bass", "bass"), ("comp", "comping")):
            for name in us.user_style_names(kind):
                styles[target].append({"value": us.style_key(name), "label": tr("{name} (personale)", name=name)})
    except Exception:
        log.debug("quick_choices: errore ignorato", exc_info=True)
    genres = []
    for g in GENRES:
        d = GENRES_DATA[g]
        genres.append({"value": g, "label": genre_labels[g], "meter": d["meter"], "bpm": d["bpm"], "moods": list(d["moods"]),
                       "form": d["form"], "ensemble": d["ens"], "melody": d["melody"], "drums": d["drums"] or "", "bass": d["bass"],
                       "comp": d["comp"]})
    keys = ("C", "C#", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B", "Cm", "C#m", "Dm", "Ebm", "Em", "Fm", "F#m", "Gm", "G#m", "Am", "Bbm", "Bm")
    return {"genres": genres, "moods": [{"value": m, "label": mood_labels[m]} for m in MOODS],
            "durations": [{"value": d, "label": _duration_label(d)} for d in DURATIONS],
            "forms": [{"value": f, "label": l} for f, l in _form_labels().items()],
            "ensembles": [{"value": e, "label": l} for e, l in _ensemble_labels().items()],
            "melodies": [{"value": m, "label": l} for m, l in _melody_labels().items()],
            "endings": [{"value": e, "label": l} for e, l in _ending_labels().items()],
            "energies": [{"value": e, "label": l} for e, l in _energy_labels().items()],
            "parts": [{"value": p, "label": l} for p, l in _part_labels().items()],
            "meters": ["4/4", "3/4", "6/8", "7/8"], "keys": list(keys), "styles": styles,
            "drum_styles_by_meter": {m: rg.drum_styles_for_meter(m) for m in ("4/4", "3/4", "6/8", "7/8")}}



# il folk rurale e' nato come blues acustico: coi suoi semi un codice di allora rida' lo stesso brano
_SEED_NAME = {"rurale": "bluesacustico"}


def _pick_key(seed: int, genre: str, mode: str) -> str:
    """La tonalita' di un brano senza tonalita' scelta: a caso fra quelle comode del genere, con il seme e il genere."""
    import random
    table = _KEY_WEIGHTS[_KEY_FAMILY.get(genre, "any")][mode]
    return random.Random(f"{seed}/{_SEED_NAME.get(genre, genre)}/key").choices(list(table), weights=list(table.values()))[0]


def _shift_key(key: str, semitones: int) -> str:
    """La tonalita' un tot di semitoni sopra, con lo stesso modo."""
    from core.rhythm_generate import parse_key
    tonic, mode, flats = parse_key(key)
    target = (tonic + semitones) % 12
    # come si scrive di solito: Fa, Sib, Mib, Lab, Reb maggiori e Rem, Solm, Dom, Fam, Sibm, Mibm minori con i bemolli
    flat = target in ((5, 10, 3, 8, 1) if mode == "major" else (2, 7, 0, 5, 10, 3))
    return (_NAMES_FLAT if flat else _NAMES_SHARP)[target] + ("m" if mode == "minor" else "")


def _mood_choice(rng, pool, mood: str) -> str:
    """Un giro fra quelli del genere: quelli dell'atmosfera (_MOOD_PROGS) escono sei volte piu' spesso degli altri."""
    pool = list(pool)
    return rng.choices(pool, weights=[6 if p in _MOOD_PROGS[mood] else 1 for p in pool])[0]


def _nearest_mood(mood: str, allowed) -> str:
    """L'atmosfera ammessa piu' vicina: stesso modo, energia simile."""
    mode, _tempo, _int, _prog, energy = MOODS_DATA[mood]
    return min(allowed, key=lambda m: ((MOODS_DATA[m][0] != mode) * 10 + abs(MOODS_DATA[m][4] - energy), MOODS.index(m)))


# ------------------------------------------------------------ la forma

def _blocks(*items):
    return tuple(items)                                 # i nomi sono gia' tradotti: tr() qui sotto, cosi' l'estrattore li trova


def _phrases(bars: float, minimum: int = 4) -> int:
    """Battute a frasi intere (multipli di 4)."""
    return max(minimum, int(round(bars / 4.0)) * 4)




_GENRE_FLAVORS["psichedelico"] = (
    # l'organo che ripete il suo arpeggio, il basso che gira sul riff, i giri modali (dorico,
    # frigio, andaluso, la chitarra pulita arpeggiata, il charleston fisso
    {"moods": ("sognante", "misteriosa", "ipnotica", "oscura", "tesa"),
     "recipe": {"bpm": 112, "drums": "rock", "bass": "riff8", "comp": "organ_ostinato", "comp2": "broken_chord", "melody": "cantabile",
                "prog": {"major": ("mixolydian", "psych_climb", "borrowed_flat6"), "minor": ("dorian_vamp", "psych_dorian", "phrygian", "andalusian")},
                "keep_hat": True},
     "instruments": {"comp": "Rock_Organ", "comp2": "Clean_Guitar", "bass": "Bass", "melody": "Overdriven_Guitar"},
     "alts": {"melody": ("Overdriven_Guitar", "Rock_Organ", "Sitar"), "comp": ("Rock_Organ",), "comp2": ("Clean_Guitar", "Sitar"),
              "bass": ("Bass",)},
     "bass_alts": ("riff8",)},
    # il trio, la chitarra distorta che accompagna e quella che canta con le note blue, il basso sul riff
    {"moods": ("epica", "allegra", "avventurosa"),
     "recipe": {"bpm": 108, "drums": "rock", "bass": "riff8", "comp": "block_chords", "comp2": "sustained", "melody": "vivace",
                "prog": {"major": ("mixolydian", "psych_flat3", "psych_climb", "borrowed_flat6"), "minor": ("psych_dorian", "minor_rock", "andalusian")},
                "scale": "blues"},
     "instruments": {"comp": "Overdriven_Guitar", "comp2": "Rock_Organ", "bass": "Bass", "melody": "Distortion_Guitar"},
     "alts": {"melody": ("Distortion_Guitar",), "comp": ("Overdriven_Guitar",), "comp2": ("Rock_Organ",), "bass": ("Bass",)},
     "bass_alts": ("riff8", "octaves")},
)


_GENRE_FLAVORS["hiphop"] = (
    # il beat dritto della drum machine: il campione di pianoforte scuro, gli archi, il basso sintetico profondo e un gancio
    # di sintetizzatore (le atmosfere morbide restano al boom bap jazzato, col pianoforte elettrico)
    {"moods": ("tesa", "oscura", "energica", "allegra", "misteriosa", "grintosa"),
     "recipe": {"bpm": 94, "drums": "hiphop", "bass": "root", "comp": "broken_chord", "comp2": "sustained", "melody": "vivace",
                "keep_hat": True, "straight": True},
     "instruments": {"comp": "Piano", "comp2": "Strings", "bass": "Synth_Bass_2", "melody": "Lead_1_square"},
     "alts": {"melody": ("Lead_1_square", "Flute", "Vibraphone"), "comp": ("Piano", "Electric_Piano_1"),
              "comp2": ("Strings",), "bass": ("Synth_Bass_2", "Synth_Bass_1")},
     "bass_alts": ("root",)},
)
_GENRE_FLAVORS["rock"] = (
    # il riff in minore col basso che lo raddoppia, la chitarra che canta con le note blue
    {"moods": ("tesa", "epica", "oscura", "drammatica"),
     "recipe": {"bpm": 112, "bass": "riff8", "comp": "power_chords", "comp2": "block_chords", "melody": "vivace",
                "prog": {"major": ("mixolydian", "rock", "borrowed_flat6"), "minor": ("rock_stay", "minor_rock", "rock_climb")},
                "scale": "blues"},
     "bass_alts": ("riff8",)},
    # gli accordi pieni con la quarta sospesa, l'organo che arpeggia, il basso a ottave
    {"moods": ("allegra", "energica", "festosa", "avventurosa"),
     "recipe": {"bpm": 130, "bass": "octaves", "comp": "block_chords", "comp2": "arpeggio_up", "melody": "vivace", "dist": False,
                "prog": {"major": ("sus_rock", "rock", "mixolydian"), "minor": ("minor_rock", "minor_pop", "minor_epic")}},
     "instruments": {"comp": "Overdriven_Guitar", "comp2": "Rock_Organ", "melody": "Distortion_Guitar"},
     "alts": {"melody": ("Distortion_Guitar",), "comp": ("Overdriven_Guitar",), "comp2": ("Rock_Organ",)},
     "bass_alts": ("octaves", "eighths")},
    # la ballata: l'arpeggio pulito, l'organo, la chitarra distorta dal ritornello (core.rock)
    {"moods": ("malinconica",),
     "recipe": {"bpm": 100, "bass": "eighths", "comp": "arpeggio_up", "comp2": "power_chords", "melody": "cantabile", "dist": False,
                "steady_parts": ("bass", "comp"),
                "prog": {"major": ("three_chord", "mixolydian", "rock"), "minor": ("minor_rock", "minor_epic", "rock_descent")},
                "keep_hat": True},
     "instruments": {"comp": "Clean_Guitar", "comp2": "Distortion_Guitar", "pad": "Rock_Organ", "melody": "Overdriven_Guitar"},
     "alts": {"melody": ("Overdriven_Guitar",), "comp": ("Clean_Guitar",), "comp2": ("Distortion_Guitar",)},
     "bass_alts": ("eighths",)},
)


def _genre_flavor(genre: str, mood: str) -> Optional[dict]:
    """Il sapore del genere per l'atmosfera (_GENRE_FLAVORS), o None."""
    return next((f for f in _GENRE_FLAVORS.get(genre, ()) if mood in f["moods"]), None)




def _chart_sections(target: int) -> List[Tuple[str, str, int]]:
    """Le sezioni di un arrangiamento da big band per circa 'target' battute: intro, tema, (assolo), tema finale."""
    head = [(tr("A"), "chorus", 8), (tr("A"), "chorus", 8), (tr("B"), "bridge", 8), (tr("A"), "chorus", 8)]
    out = [(tr("Intro"), "intro", 4)]
    if target < 28:                                      # un brano breve: A e B del tema
        return out + [(tr("A"), "chorus", 8), (tr("A"), "end", 8)][: 1 if target < 14 else 2]
    cycles = max(1, int(round((target - 4) / 32.0)))
    out += head
    for _ in range(cycles - 2):                          # i giri in mezzo: l'assolo sugli stessi accordi
        out += [(tr("Assolo A"), "solo", 8), (tr("Assolo A"), "solo", 8), (tr("Assolo B"), "solo", 8), (tr("Assolo A"), "solo", 8)]
    if cycles == 2:                                      # due giri: nel secondo le prime due A sono l'assolo, il tema rientra dal ponte
        out += [(tr("Assolo A"), "solo", 8), (tr("Assolo A"), "solo", 8), head[2], (tr("A"), "end", 8)]
    elif cycles > 2:
        out += head[:3] + [(tr("A"), "end", 8)]
    else:
        out[-1] = (tr("A"), "end", 8)
    return out


def _form_sections(form: str, target: int, loops: Optional[int] = None, short: bool = False) -> List[Tuple[str, str, int]]:
    """Le sezioni (nome, ruolo, battute) di una forma per un brano di circa 'target' battute. Con 'short' (fino a 20 secondi)
    la forma a strofa e ritornello e' una frase sola, senza intro."""
    if form == "loop":
        if not loops and target <= 6:                       # un brano brevissimo: mezzo loop
            return [(tr("Loop {n}", n=1), "loop", 4)]
        n = loops or max(1, int(round(target / 8.0)))
        return [(tr("Loop {n}", n=i + 1), "loop", 8) for i in range(n)]
    if form == "blues":
        if target < 10:                                     # meno di un giro: le prime battute del giro di blues
            return [(tr("Giro {n}", n=1), "chorus", _phrases(target, 4))]
        n = max(1, int(round(target / 12.0)))
        out = []
        for i in range(n):
            role = "chorus" if n == 1 else "end" if i == n - 1 else "solo" if 0 < i < n - 1 else "verse"
            out.append((tr("Giro {n}", n=i + 1), role, 12))              # un giro solo: suona anche la melodia
        return out
    if form == "aaba":
        reps = max(1, int(round(target / 32.0)))
        if target < 20:
            return [(tr("A"), "verse", 8), (tr("B"), "bridge", 8)][: 1 if target < 12 else 2]
        out = []
        for i in range(reps):
            last = i == reps - 1
            out += [(tr("A"), "verse", 8), (tr("A"), "verse", 8), (tr("B"), "bridge", 8), (tr("A"), "end" if last else "chorus", 8)]
        return out
    if form == "binaria":
        # la forma binaria della danza classica (il minuetto): A ripetuta, poi B ripetuta; l'ultima B chiude il brano
        reps = max(1, int(round(target / 32.0)))
        if target <= 6:                                     # un brano brevissimo (un corale lento): una frase sola
            return [(tr("A"), "chorus", 4)]
        if target < 20:
            return [(tr("A"), "verse", 8), (tr("B"), "chorus", 8)][: 1 if target < 12 else 2]
        out = []
        for i in range(reps):
            last = i == reps - 1
            out += [(tr("A"), "verse", 8), (tr("A"), "verse", 8), (tr("B"), "chorus", 8), (tr("B"), "end" if last else "chorus", 8)]
        return out
    # strofa e ritornello (e con il ponte): una scala di forme di durata crescente
    bridge = form == "ponte"
    ladder = [
        (6, _blocks((tr("Frase"), "chorus", 4))),                      # 15 s: una sola frase, con tutte le parti, senza intro
        (8, _blocks((tr("Strofa"), "verse", 4), (tr("Ritornello"), "chorus", 4))),
        (12, _blocks((tr("Intro"), "intro", 2), (tr("Strofa"), "verse", 4), (tr("Ritornello"), "chorus", 4), (tr("Finale"), "end", 2))),
        (24, _blocks((tr("Intro"), "intro", 4), (tr("Strofa"), "verse", 8), (tr("Ritornello"), "chorus", 8), (tr("Finale"), "end", 4))),
        (40, _blocks((tr("Intro"), "intro", 4), (tr("Strofa"), "verse", 8), (tr("Ritornello"), "chorus", 8), (tr("Strofa"), "verse", 8),
                     (tr("Ritornello"), "chorus", 8), (tr("Finale"), "end", 4))),
        (56, _blocks((tr("Intro"), "intro", 4), (tr("Strofa"), "verse", 8), (tr("Ritornello"), "chorus", 8), (tr("Strofa"), "verse", 8),
                     (tr("Ritornello"), "chorus", 8), (tr("Ponte"), "bridge", 8), (tr("Ritornello"), "chorus", 8), (tr("Finale"), "end", 4))),
        (80, _blocks((tr("Intro"), "intro", 4), (tr("Strofa"), "verse", 8), (tr("Ritornello"), "chorus", 8), (tr("Strofa"), "verse", 8),
                     (tr("Ritornello"), "chorus", 8), (tr("Ponte"), "bridge", 8), (tr("Assolo"), "solo", 16), (tr("Ritornello"), "chorus", 8),
                     (tr("Ritornello"), "chorus", 8), (tr("Finale"), "end", 4))),
        (112, _blocks((tr("Intro"), "intro", 8), (tr("Strofa"), "verse", 8), (tr("Ritornello"), "chorus", 8), (tr("Strofa"), "verse", 8),
                      (tr("Ritornello"), "chorus", 8), (tr("Ponte"), "bridge", 8), (tr("Assolo"), "solo", 16), (tr("Strofa"), "verse", 8),
                      (tr("Ritornello"), "chorus", 8), (tr("Ritornello"), "chorus", 8), (tr("Ritornello"), "chorus", 8), (tr("Finale"), "end", 8))),
    ]
    best = min(ladder[:2] if short else ladder, key=lambda item: abs(item[0] - target))
    sections = list(best[1])
    if not bridge:                                     # senza ponte: il ponte e' una strofa in piu'
        sections = [(tr("Strofa"), "verse", b) if n == tr("Ponte") else (n, r, b) for n, r, b in sections]
    return sections


# ------------------------------------------------------------ opzioni

def _int(value, default):
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def resolve(options: Optional[dict] = None) -> dict:
    """Le scelte di un brano, tutte decise: quelle date, e per le altre i valori della ricetta del genere."""
    import random as _random
    from core import rhythm_generate as rg
    options = dict(options or {})
    genre = options.get("genre", "pop")
    if genre not in GENRES_DATA:
        raise ValueError(f"genere sconosciuto: {genre}")
    recipe = GENRES_DATA[genre]
    mood = options.get("mood", "allegra")
    if mood not in MOODS_DATA:
        raise ValueError(f"atmosfera sconosciuta: {mood}")
    fallback = ""
    if mood not in recipe["moods"]:
        near = _nearest_mood(mood, recipe["moods"])
        labels, moods = _genre_labels(), _mood_labels()
        fallback = tr("«{genre} {mood}» non c'è: ho scelto «{genre} {other}».", genre=labels[genre], mood=moods[mood], other=moods[near])
        mood = near
    flavor = _genre_flavor(genre, mood)
    if flavor:
        recipe = {**recipe, **flavor.get("recipe", {})}
    seed, wanted = options.get("seed"), options.get("variants")
    if isinstance(seed, str) and "-" in seed.strip("- "):       # un codice intero, «12345-2-0-3-1» (core.varianti)
        code = varianti.read_code(seed)
        if code is None:
            raise ValueError(tr("codice del brano non valido: {code}", code=seed))
        seed, wanted = code[0], code[1] if wanted is None else wanted
    if seed is None or seed == "":
        seed = _random.randrange(2 ** 31)
    seed = _int(seed, 0)
    variants = varianti.choose(genre, wanted, seed)

    parts_in = dict(options.get("parts") or {})
    seeds = {}
    for part in PARTS:
        given = (parts_in.get(part) or {}).get("seed")
        seeds[part] = _int(given, 0) if given not in (None, "") else _random.Random(f"{seed}/{part}").randrange(2 ** 31)
    if genre == "newwave" and recipe.get("comp") == "scratch" and _random.Random(f"{seeds['drums']}/nervosa").random() < 0.67:
        flavor = _GENRE_FLAVORS["newwave"][2]                # la new wave accesa: quasi sempre dritta, qualche volta nervosa
        recipe = {**recipe, **flavor["recipe"]}
    mode, tempo_factor, intensities, _prog, _energy = MOODS_DATA[mood]
    key = options.get("key") or ""
    if options.get("chords"):
        _written_symbols(str(options["chords"]))            # un giro illeggibile si ferma qui, prima di scegliere tonalita' e modo
    if not key and options.get("chords"):
        key = _key_of_chords(str(options["chords"]))         # il giro scritto a mano decide la tonalita' (altrimenti e' a caso)
    minor_mood_in_major = not key and mode == "minor" and genre in _MAJOR_GENRES
    if minor_mood_in_major:
        mode = "major"                                       # il country e' in maggiore: la grinta la danno il tempo, la batteria e il bVII
    if genre == "metal" and not key and not options.get("chords"):
        mode = "minor"                                       # anche il metal acceso e' in minore
    if genre == "newwave" and not key and mode == "major" and _random.Random(f"{seeds['progression']}/notte").random() < 0.67:
        mode = "minor"                                       # la new wave accesa balla in minore due volte su tre
    if genre == "blues" and not key and mode == "minor" and not options.get("chords") and mood not in ("oscura", "tesa") \
            and _random.Random(f"{seeds['progression']}/giorno").random() < 0.75:
        mode = "major"                                       # anche il blues triste e' quasi sempre in maggiore, con la terza minore nella voce
    if genre == "hiphop" and not key and mode == "major" and _random.Random(f"{seeds['progression']}/notte").random() < 0.67:
        mode = "minor"                                       # il campione e' quasi sempre scuro, anche nei brani accesi
    if genre == "elettronica" and not key and mode == "major" and _random.Random(f"{seeds['progression']}/notte").random() < 0.6:
        mode = "minor"                                       # anche la pista accesa e' spesso in minore
    if genre in _OTHER_MODE and not key and mode == _OTHER_MODE[genre][0] and not options.get("chords") \
            and _random.Random(f"{seeds['progression']}/modo").random() < _OTHER_MODE[genre][1]:
        mode = "minor" if mode == "major" else "major"       # il jazz modale e' piu' spesso dorico, il blues piu' spesso in maggiore
    if genre == "tarantella" and not key and mode == "major" and _random.Random(f"{seeds['progression']}/notte").random() < 0.67:
        mode = "minor"                                       # la tarantella accesa e' quasi sempre in minore, col Trio in maggiore
    if key:
        mode = rg.parse_key(key)[1]
        prog_mood = mood if MOODS_DATA[mood][0] == mode else ("malinconica" if mode == "minor" else "allegra")
    else:
        key = _pick_key(seed, genre, mode)
        prog_mood = mood
    prog_triple = (recipe.get("prog") or {}).get(mode) or MOODS_DATA[prog_mood][3]
    if minor_mood_in_major:
        prog_triple = _MAJOR_GENRES[genre]
    variety = _float(options.get("variety"), 1.0)            # 0 = la ricetta pura, 1 = tutta la variabilita'
    # ogni scelta fra alternative dipende dal seme della sua parte: un lucchetto (stesso seme) tiene la sua parte uguale
    vrng = _random.Random(f"{seeds['progression']}/variety")                    # giri armonici, tempo e forma
    part_rng = {part: _random.Random(f"{seeds[part]}/variety") for part in PARTS}
    if variety > 0 and not options.get("chords") and _PROG_POOL_OF.get(genre, "default") is not None:
        pool = _PROG_POOLS[_PROG_POOL_OF.get(genre, "default")][mode]
        if flavor and flavor["recipe"].get("prog"):
            pool = list(flavor["recipe"]["prog"][mode])         # i giri del sapore, non quelli del rock
        pick = lambda rng, some: _mood_choice(rng, some, mood)
        pair = lambda rng, some: (first := pick(rng, some), pick(rng, [p for p in some if p != first]))
        if _PROG_POOL_OF.get(genre, "default") == "default" and genre not in ("orchestrale", "elettronica", "afro68"):
            pool = [*pool, *(p for p in dict.fromkeys(MOODS_DATA[prog_mood][3]) if p not in pool)]      # i generi liberi: anche i giri dell'atmosfera
        prog_triple = tuple(pick(vrng, pool) if vrng.random() < 0.75 * variety else base for base in prog_triple)
        if prog_triple[0] == prog_triple[1] and any(p != prog_triple[0] for p in pool):       # strofa e ritornello: due giri diversi
            crng = _random.Random(f"{seeds['progression']}/ritornello")
            prog_triple = (prog_triple[0], pick(crng, [p for p in pool if p != prog_triple[0]]), *prog_triple[2:])
        if genre in ("chacha", "psichedelico", "newwave") and prog_triple[0] == prog_triple[1]:       # il coro ha un giro suo
            prog_triple = (prog_triple[0], pick(vrng, [p for p in pool if p != prog_triple[0]]), *prog_triple[2:])
        if genre == "metal" and mode == "minor":             # la strofa sul riff, il ritornello su un giro diverso
            mrng = _random.Random(f"{seeds['progression']}/metal")
            dark, wide = _METAL_PROGS["eroico" if mood in ("epica", "energica", "avventurosa") else "cupo"]
            low = pick(mrng, dark)
            prog_triple = (low, pick(mrng, [p for p in wide if p != low]), pick(mrng, [p for p in dark if p != low]))
        if genre == "fusion":                                # la strofa sul vamp, il ritornello su un giro che si muove
            prng = _random.Random(f"{seeds['progression']}/fusion")
            vamps, moving = _FUSION_PROGS[mode]
            rise = pick(prng, moving)
            prog_triple = (pick(prng, vamps), rise, next(p for p in moving if p != rise))
        if genre in ("reggae", "hiphop"):                    # la strofa sul giro fermo; il ritornello si muove (nell'hip hop, a volte)
            rrng = _random.Random(f"{seeds['progression']}/{genre}")
            still, moving = (_REGGAE_PROGS if genre == "reggae" else _HIPHOP_PROGS)[mode]
            low = pick(rrng, still)
            high = low if genre == "hiphop" and rrng.random() < 0.4 else pick(rrng, [p for p in moving if p != low])
            prog_triple = (low, high, pick(rrng, [p for p in moving if p != high]))
        if genre == "balcanico78":                           # la strofa e il ritornello su due giri diversi della stessa scala
            brng = _random.Random(f"{seeds['progression']}/balcanico")
            low, high = pair(brng, _BALKAN_PROGS[mode])
            prog_triple = (low, high, high)
        if genre == "chitarrasola":                          # strofa e ritornello su due giri diversi; il ponte cambia luce
            grng = _random.Random(f"{seeds['progression']}/chitarra")
            walking, singing, away = _GUITAR_PROGS[mode]
            prog_triple = (pick(grng, walking), pick(grng, singing), pick(grng, away))
        if genre == "marcia":                                # le due parti su tonica e dominante, il Trio sempre in maggiore
            krng = _random.Random(f"{seeds['progression']}/marcia")
            prog_triple = (*pair(krng, _PROG_POOLS["liscio"][mode]), pick(krng, _PROG_POOLS["liscio"]["major"]))
        if genre in _DANCE_GENRES:                           # le due parti su tonica e dominante, il Trio sempre in maggiore
            krng = _random.Random(f"{seeds['progression']}/{genre}")
            home = _PROG_POOLS["liscio"][mode] if genre == "mazurka" or mode == "major" else ("minor_cadence", "andalusian", "liscio_minor", "liscio_minor_fourth")
            prog_triple = (*pair(krng, home), pick(krng, _PROG_POOLS["liscio"]["major"]))
        if genre in ("afro68", "lofi"):
            krng = _random.Random(f"{seeds['progression']}/{genre}")
            first, second = pair(krng, (_VILLAGE_PROGS if genre == "afro68" else _ROOM_PROGS)[mode])
            prog_triple = (first, second, first)
        if genre in ("orchestrale", "elettronica"):          # il primo e il secondo tema (la strofa e il drop) su due giri
            orng = _random.Random(f"{seeds['progression']}/{genre}")
            low, high = (_CONCERT_PROGS if genre == "orchestrale" else _CLUB_PROGS)[mode]
            first = pick(orng, low)
            second = first if genre == "elettronica" and orng.random() < 0.5 else pick(orng, [p for p in high if p != first])
            prog_triple = (first, second, second)
        if genre == "polka":                                 # il trio e' sempre in maggiore
            prog_triple = (*prog_triple[:2], pick(_random.Random(f"{seeds['progression']}/trio"), _PROG_POOLS["liscio"]["major"]))
        if genre in _SOLO_CHORUS_GENRES and (options.get("form") or recipe["form"]) == "aaba":
            prog_triple = (prog_triple[0], prog_triple[1], pick(vrng, _STANDARD_BRIDGES[mode]))
    if genre in _OWN_PROGS and variety > 0 and not options.get("chords"):
        nrng = _random.Random(f"{seeds['progression']}/{_SEED_NAME.get(genre, genre)}")
        chosen = tuple(_mood_choice(nrng, pool, mood) for pool in _OWN_PROGS[genre][mode])
        prog_triple = chosen if len(chosen) == 3 else chosen * 3
    meter = options.get("meter") or recipe["meter"]
    bpm = _int(options.get("bpm"), 0) or int(round(recipe["bpm"] * tempo_factor * (1 + variety * vrng.uniform(-0.08, 0.08))))
    if genre == "hiphop" and not options.get("bpm"):         # il passo del genere: anche il brano acceso resta sotto i 104
        bpm = max(78, min(104, int(round(92 + (bpm - recipe["bpm"]) * 0.45))))
    bpm = max(40, min(240, bpm))

    drum_styles = rg.drum_styles_for_meter(meter)
    drums = options.get("drums") or recipe["drums"]
    if not options.get("drums") and variety > 0 and genre in _DRUM_ALTS and not (flavor and "drums" in flavor["recipe"]) \
            and part_rng["drums"].random() < 0.6 * variety:
        drums = part_rng["drums"].choice(_DRUM_ALTS[genre])
    if drums is not None and drums not in drum_styles:
        drums = drum_styles[0] if drum_styles else None      # lo stile non esiste per questa metrica
    # ogni quante battute un fill (di solito 4: ogni tanto ogni 8, per un groove piu' disteso, o ogni 2 nei generi nervosi)
    drum_fill = 4
    if variety > 0 and part_rng["drums"].random() < 0.5 * variety:
        drum_fill = part_rng["drums"].choice((8, 8, 2) if genre in _BUSY_DRUM_GENRES else (8, 8))
    if not options.get("drums") and _MOOD_COLOR.get(mood, {}).get("drums") in drum_styles and genre in _MOOD_DRUM_GENRES:
        drums = _MOOD_COLOR[mood]["drums"]                   # le atmosfere quiete suonano a meta' tempo
    if _MOOD_COLOR.get(mood, {}).get("fill"):
        drum_fill = _MOOD_COLOR[mood]["fill"]                # meno fill nelle atmosfere raccolte, di piu' in quelle agitate
    ensemble = options.get("ensemble") or recipe["ens"]
    if ensemble not in _ENSEMBLE_PARTS:
        raise ValueError(f"organico sconosciuto: {ensemble}")
    melody = options.get("melody", recipe["melody"])
    if melody is True:
        melody = recipe["melody"]
    if melody is False or melody in ("", None):
        melody = "nessuna"
    if "melody" not in options and variety > 0 and melody in _MELODY_ALTS and part_rng["melody"].random() < 0.5 * variety:
        melody = part_rng["melody"].choice(_MELODY_ALTS[melody])
    if melody not in _MELODY_STYLE and melody != "nessuna":
        raise ValueError(f"stile di melodia sconosciuto: {melody}")
    color = _MOOD_COLOR.get(mood, {})
    if "melody" not in options and color.get("melody_style") and melody not in ("nessuna", "aaba"):
        melody = color["melody_style"]                       # la calma canta piano, l'energia a ottavi: lo stile della melodia segue l'atmosfera
    form = options.get("form") or recipe["form"]
    if not options.get("form") and variety > 0 and recipe["form"] in ("canzone", "ponte") \
            and vrng.random() < 0.4 * variety and genre not in ("polka", "chacha"):
        form = "ponte" if recipe["form"] == "canzone" else "canzone"
    if form not in FORMS:
        raise ValueError(f"forma sconosciuta: {form}")
    ending = options.get("ending") or ("cadenza" if options.get("loop") else _GENRE_ENDING.get(genre, "cadenza"))   # un loop si ripete: niente sfumato
    mood_ending = _MOOD_COLOR.get(mood, {}).get("ending")
    if genre in ("chacha", "grunge"):
        mood_ending = None                                  # si balla: anche il romantico chiude a tempo; il grunge lascia suonare l'accordo
    if genre in _KEYED_GENRES and mood_ending == "sfumato":
        mood_ending = None                                  # questi brani hanno una chiusa: non si dissolvono da soli
    if mood_ending and not options.get("ending") and not options.get("loop"):
        ending = mood_ending                                # l'atmosfera, piu' specifica, vince sul finale di partenza del genere
    if ending == "sfumato" and not options.get("ending") and (options.get("duration") or 60) < 45:
        ending = "cadenza"                                  # lo sfumato aggiunge 4 battute: non nei brani corti
    if not options.get("ending") and variety > 0 and genre not in _GENRE_ENDING and not mood_ending:
        roll = vrng.random()
        if roll < 0.15 * variety:
            ending = "rallentando"
        elif roll < 0.25 * variety and (options.get("duration") or 60) >= 45:       # lo sfumato aggiunge 4 battute: non nei brani corti
            ending = "sfumato"
    if ending not in ENDINGS:
        raise ValueError(f"finale sconosciuto: {ending}")

    density = options.get("density")
    if density is None and variety > 0:
        density = 0.5 + random.Random(f"{seeds['progression']}/density").uniform(-0.25, 0.25) * variety    # piu' o meno pieno
    density = 0.5 if density is None else max(0.0, min(1.0, float(density)))
    bass_style, comp_style, comp2_style = recipe["bass"], recipe["comp"], recipe["comp2"]
    if variety > 0 and meter == "4/4":
        bass_alts = (flavor or {}).get("bass_alts") or _BASS_ALTS.get(genre)
        if bass_alts and part_rng["bass"].random() < 0.5 * variety:
            bass_style = part_rng["bass"].choice(bass_alts)
        if genre in _SWAP_COMP and not flavor and part_rng["comp"].random() < 0.35 * variety:
            comp_style, comp2_style = comp2_style, comp_style           # i due accompagnamenti si scambiano
        elif genre in _COMP_ALTS and not flavor:                   # il sapore del genere ha i suoi accompagnamenti
            crng = random.Random(f"{seeds['comp']}/stile")
            if crng.random() < 0.5 * variety:
                comp_style = crng.choice([x for x in _COMP_ALTS[genre] if x != comp2_style] or _COMP_ALTS[genre])
    styles = {"drums": drums, "bass": bass_style, "comp": comp_style, "comp2": comp2_style, "horn": _HORN_STYLE.get(genre, "sustained"), "pad": "sustained",
              "progression": None}
    for part, spec in parts_in.items():
        if part in styles and spec.get("style"):
            styles[part] = spec["style"]
    instruments = dict(_ENSEMBLE_PARTS[ensemble])
    if recipe.get("dist") and ensemble == "elettrica":
        instruments["comp"] = "Distortion_Guitar"
    if ensemble == recipe["ens"]:                            # gli strumenti del genere (8.8.1)
        for part, name in _GENRE_INSTRUMENTS.get(genre, {}).items():
            if name is None:
                instruments.pop(part, None)
            elif not (part == "comp" and name == "Overdriven_Guitar" and instruments.get("comp") == "Distortion_Guitar"):
                instruments[part] = name
    if flavor and ensemble == recipe["ens"]:
        instruments.update(flavor.get("instruments", {}))   # gli strumenti del sapore del genere 
    if styles["comp"] == "boogie_piano" and instruments.get("comp") not in (None, "Piano"):
        instruments["comp"] = "Piano"                        # il boogie-woogie si suona al pianoforte
    if variety > 0:                                          # strumenti alternativi (sceglie il seme di ogni parte)
        genre_alts = ((flavor or {}).get("alts") or _INSTRUMENT_ALTS_GENRE.get(genre, {})) if ensemble == recipe["ens"] else {}
        for part in ("comp", "comp2", "melody", "bass"):
            pool = genre_alts.get(part) or _INSTRUMENT_ALTS.get(ensemble, {}).get(part)
            if part == "melody" and recipe.get("dist") and ensemble == "elettrica" and not genre_alts.get("melody"):
                pool = ("Overdriven_Guitar",)                # niente tastiere nei generi distorti
            current = instruments.get(part)
            if not pool or current not in pool:
                continue                                     # lo strumento del genere (clavinet, chitarra distorta...) non si tocca
            irng = random.Random(f"{seeds[part]}/strumento")
            if irng.random() < 0.6 * variety:
                taken = {name for other, name in instruments.items() if other != part}      # anche fiati, tappeto e basso: due parti, due strumenti
                choices = [x for x in pool if x != current and x not in taken]
                if choices:
                    instruments[part] = irng.choice(choices)
    color = _MOOD_COLOR.get(mood, {})
    if color.get("tone") and genre not in _NO_TONE_GENRES and ensemble == recipe["ens"] and "melody" in instruments \
            and not (parts_in.get("melody") or {}).get("instrument"):
        wanted = _TONE[color["tone"]]
        pool = (_INSTRUMENT_ALTS_GENRE.get(genre, {}).get("melody") or _INSTRUMENT_ALTS.get(ensemble, {}).get("melody") or ())
        if instruments["melody"] not in wanted:
            taken = {instruments.get(o) for o in ("comp", "comp2", "bass", "horn", "pad")}
            pick = next((x for x in pool if x in wanted and x not in taken), None)
            if pick:
                instruments["melody"] = pick
    for extra, part in (("add_pad", "pad"), ("add_horn", "horn")):       # l'atmosfera porta una parte in piu': un tappeto, i fiati
        name = color.get(extra)
        if name and genre in _ADD_PART_GENRES and part not in instruments and name not in instruments.values():
            instruments[part] = name
    if drums is not None and "drums" not in instruments and (options.get("drums") or recipe.get("drums_in_orchestra")):
        instruments["drums"] = "Drums"                       # l'orchestra non ha la batteria, salvo una marcia o se la si sceglie
    if meter == "4/4" and ensemble == recipe["ens"] and not options.get("loop"):
        if genre == "marcia" and instruments.get("comp2") == "Accordion":
            instruments["comp2"] = "Piccolo"                 # l'ottavino che ricama sopra il Trio (core.marcia)
        if genre == "sinfonica":
            instruments["pad"] = "Timpani"
        if genre == "orchestrale":                           # i timpani e i piatti (core.orchestrale)
            instruments["pad"] = "Timpani"
            if drums is None and not options.get("drums"):
                drums = styles["drums"] = "march"
                instruments["drums"] = "Drums"
    if genre == "afro68" and meter == "6/8" and ensemble == recipe["ens"]:
        busy = {instruments.get(part) for part in ("comp", "comp2")} | {(parts_in.get(part) or {}).get("instrument") for part in ("comp", "comp2")}
        if variety > 0 and not (parts_in.get("melody") or {}).get("instrument"):
            leads = [x for x in _VILLAGE_LEADS[MOODS_DATA[mood][4] >= 3] if x not in busy]
            instruments["melody"] = random.Random(f"{seeds['melody']}/villaggio/{mood}").choice(leads)
        lead = (parts_in.get("melody") or {}).get("instrument") or instruments.get("melody")
        replies = [x for x in _VILLAGE_REPLIES["winds" if lead in _VILLAGE_WINDS else "strings"] if x not in busy | {lead}]
        instruments["pad"] = random.Random(f"{seeds['pad']}/villaggio/{mood}").choice(replies)       # chi risponde al solista (core.afro)
    if drums is None:
        instruments.pop("drums", None)
    if variants[3]:                                          # gli strumenti e i giri della variante
        if ensemble == recipe["ens"]:
            instruments = varianti.recast(genre, variants[3], instruments)
        prog_triple = varianti.sound(genre, variants[3]).get("prog", {}).get(mode) or prog_triple
    for part, spec in parts_in.items():
        if spec.get("instrument") and part in instruments:
            instruments[part] = spec["instrument"]
    formation = [str(name) for name in (options.get("formation") or [])]
    left_out: List[str] = []
    if formation:                                            # gli strumenti scelti uno per uno al posto dell'organico
        from .quick_formation import assign
        instruments, left_out = assign(formation)
        if "drums" in instruments:
            if drums is None:
                drums = drum_styles[0] if drum_styles else None      # un genere senza batteria (l'orchestrale): uno stile per la metrica
            if drums is None:
                instruments.pop("drums")
        else:
            drums = None
        styles["drums"] = drums
        if "melody" not in instruments and "comp2" in instruments and "comp" in instruments and "pad" not in instruments:
            # due strumenti di accordi e nessun solista: il secondo suona il tema (la chitarra jazz sopra il piano elettrico),
            # se no il brano e' un giro di accompagnamento ripetuto dall'inizio alla fine
            instruments["melody"] = instruments.pop("comp2")
        if "melody" not in instruments:
            melody = "nessuna"
        elif melody == "nessuna":
            melody = recipe["melody"] if recipe["melody"] in _MELODY_STYLE else "cantabile"
    for part in ("comp", "comp2"):
        # la chitarra pulita del disco: lo scratch a sedicesimi stoppati (il «chicken scratch»), non gli accordi a quarti
        if genre == "disco" and "Guitar" in str(instruments.get(part, "")) and styles.get(part) == "quarter_chords" \
                and not (parts_in.get(part) or {}).get("style"):
            styles[part] = "scratch"
    for part in ("comp", "comp2"):
        # l'organo dello ska: il «bubble» (i due sedicesimi in levare), non lo stesso skank della chitarra raddoppiato
        if genre == "ska" and "Organ" in str(instruments.get(part, "")) and styles.get(part) == "skank_chords" \
                and not (parts_in.get(part) or {}).get("style"):
            styles[part] = "organ_bubble"
    if styles.get("bass") in _SLAP_BASS_STYLES and instruments.get("bass") in _ACOUSTIC_BASSES \
            and not (parts_in.get("bass") or {}).get("style"):
        styles["bass"] = "motown"                             # il contrabbasso non fa lo slap: la linea sincopata suonata con le dita
    for part in ("comp", "comp2"):
        # una chitarra non tiene un accordo per tutta la battuta (la nota si spegne): lo arpeggia
        if styles.get(part) == "sustained" and "Guitar" in str(instruments.get(part, "")) \
                and not (parts_in.get(part) or {}).get("style"):
            styles[part] = "broken_chord"
    for part in ("comp", "comp2"):
        # la figura di chitarra alla Chuck Berry (quinta e sesta alternate) e' della chitarra: sull'organo (lo strumento
        # alternativo del rock'n'roll) diventa un tappeto di accordi tenuti
        if styles.get(part) == "chuck_guitar" and "Guitar" not in str(instruments.get(part, "")) \
                and not (parts_in.get(part) or {}).get("style"):
            styles[part] = "sustained"
    for part in ("comp", "comp2"):
        # la chitarra distorta del blues suona lo shuffle a due note (quinta e sesta): gli accordi di settima pieni, distorti, impastano
        if genre == "blues" and instruments.get(part) in ("Overdriven_Guitar", "Distortion_Guitar") \
                and styles.get(part) in ("quarter_chords", "block_chords") and not (parts_in.get(part) or {}).get("style"):
            styles[part] = "chuck_guitar"
    return {"genre": genre, "mood": mood, "requested_mood": options.get("mood", "allegra"), "fallback": fallback, "seed": seed, "key": key,
            "mode": mode, "bpm": bpm, "meter": meter, "form": form, "ensemble": ensemble, "melody": melody, "ending": ending,
            "modulation": bool(options["modulation"]) if "modulation" in options else
                          genre != "metal" and bool(_MOOD_COLOR.get(mood, {}).get("modulation")) and (options.get("duration") or 60) >= 60 and not options.get("loop"),
            "density": density, "loop": bool(options.get("loop")),
            "duration": options.get("duration"), "bars": _int(options.get("bars"), 0), "variability": options.get("variability"),
            "prog": list(prog_triple), "intensities": list(intensities), "styles": styles, "instruments": instruments, "seeds": seeds,
            "chords": str(options.get("chords") or "").strip(), "parts": parts_in, "drum_fill": drum_fill,
            "keep_hat": bool(recipe.get("keep_hat")), "scale": recipe.get("scale", ""), "straight": bool(recipe.get("straight")),
            "steady_parts": tuple(recipe.get("steady_parts", ())),
            "formation": formation, "left_out": left_out, "variants": variants,
            "track_names": {p: _track_label(n) for p, n in (recipe.get("tracks") or {}).items() if p in instruments
                            and (genre != "quartetto" or instruments.get("comp") == instruments.get("melody"))
                            and (genre != "napoletana" or instruments[p] == "Mandolin")}}






def _instrument_velocity(name) -> float:
    name = str(name)
    if "Organ" in name:                                    # l'organo tiene le note lunghe e a pari velocity copre tutto
        return _ORGAN_VELOCITY
    return _INSTRUMENT_VELOCITY.get(name, 1.0)




def _part_velocity(part: str, name) -> float:
    """Il fattore della velocity di una parte suonata da uno strumento (vedi _PART_VELOCITY): quello misurato per la coppia,
    altrimenti quello del ruolo; negli accordi l'organo e gli strumenti caldi (_instrument_velocity) restano sotto."""
    name = str(name)
    if (part, name) in _PART_INSTRUMENT_VELOCITY:
        return _PART_INSTRUMENT_VELOCITY[(part, name)]
    factor = _PART_VELOCITY.get(part, 1.0)
    if part in ("comp", "comp2", "horn", "pad"):
        factor = min(factor, _instrument_velocity(name))
    return factor




def _genre_chords(progression: str, genre: str) -> str:
    """Il giro con i colori del genere (_GENRE_CHORD_STYLE): «Bbmaj7» diventa «Bb» in una marcia, «Bb6» nel rock'n'roll."""
    table = _GENRE_CHORD_STYLE[genre]
    qualities = "|".join(sorted(table, key=len, reverse=True))
    pattern = re.compile(r"(?<![A-Za-z#*])([A-G][#b]?)(" + qualities + r")(?=$|[\s|/])")
    return pattern.sub(lambda m: m.group(1) + table[m.group(2)], progression)


def _fade_velocity(text: str, total_beats: float) -> str:
    """Lo sfumato: la velocity scende da _FADE_FROM a _FADE_TO lungo la sezione ('total_beats'). La posizione di ogni attacco
    si conta dalle durate (griglia «N:», moltiplicatori, accordi fra parentesi quadre); davanti a ogni attacco si scrive la
    velocity che vale in quel punto, cosi' la discesa non dipende da dove il testo la scriveva."""
    out, at, unit, raw, written, depth = [], 0.0, 1.0, None, None, 0
    tied = False                                        # la nota prima e' legata a questa: niente velocity in mezzo
    for token in text.split():
        grid = re.fullmatch(r"(\d+)(T?):", token)
        if grid:
            unit = 4.0 / int(grid.group(1)) * (2.0 / 3.0 if grid.group(2) else 1.0)
            out.append(token)
            continue
        velocity = re.fullmatch(r"(\d+)@", token)
        if velocity:
            raw = int(velocity.group(1))
            continue
        if depth > 0:                                   # dentro un accordo [..]: la durata e' quella del primo
            out.append(token)
            depth += token.count("[") - token.count("]")
            continue
        if "=" in token or token == "|" or token.startswith("%") or token.startswith('"'):
            out.append(token)
            continue
        m = re.match(r"(\d*)(.*)", token)
        mult = int(m.group(1)) if m.group(1) else 1
        body = m.group(2)
        if not body.startswith("r") and raw is not None and not tied:
            factor = _FADE_FROM + (_FADE_TO - _FADE_FROM) * min(1.0, at / max(total_beats, 1e-6))
            v = max(1, min(127, int(raw * factor)))
            if v != written:
                out.append(f"{v}@")
                written = v
        out.append(token)
        depth += body.count("[") - body.count("]")
        tied = body.endswith("~")
        at += mult * unit
    return " ".join(out)


def _horns_in_gaps(body: str, melody: str, answer: bool = True) -> str:
    """I colpi dei fiati e la melodia. Con 'answer' (la strofa) i fiati rispondono: suonano solo dove la melodia tace, e i colpi
    che cadono per almeno un quarto della loro durata sopra una sua nota diventano pause. Senza (il ritornello, dove la melodia
    suona quasi sempre) si tolgono solo i colpi che attaccano insieme a una sua nota: sotto le note lunghe i fiati restano."""
    from core.melody_generate import rest_where
    from core.notation import parse_track_text
    try:
        notes = [(float(e.start), float(e.start + e.duration)) for e in parse_track_text(melody, {})
                 if e.kind in ("note", "block", "slide")]
    except Exception:
        return body
    if not notes:
        return body
    if answer:
        return _merge_rests(rest_where(body, notes))
    # solo gli attacchi in comune; se cosi' sparisce piu' di meta' dei colpi (una melodia a ottavi attacca quasi sempre), i
    # fiati suonano come scritti: nel ritornello la sezione spinge insieme alla melodia
    kept = _merge_rests(rest_where(body, [(start - 0.125, start + 0.25) for start, _end in notes]))
    return kept if _hits(kept) >= 0.5 * _hits(body) else body


def _hits(body: str) -> int:
    """Quanti colpi (note, accordi) ha il testo di una parte."""
    after = body.split(":", 1)[1] if ":" in body else body
    return len(re.findall(r"(?:^|\s)\d*(?:\[|[a-g][#b]?\*|[A-G])", after))


def _plays(body: str) -> bool:
    """Il testo di una parte suona almeno una nota (non e' fatto solo di pause)."""
    return _hits(body) > 0


def _merge_rests(text: str) -> str:
    """Le pause di fila diventano una («r 2r r» -> «4r»)."""
    out = []
    for token in text.split():
        m = re.fullmatch(r"(\d*)r", token)
        if m and out:
            prev = re.fullmatch(r"(\d*)r", out[-1])
            if prev:
                out[-1] = f"{int(prev.group(1) or 1) + int(m.group(1) or 1)}r"
                continue
        out.append(token)
    return " ".join(out)


def _scale_velocity(text: str, factor: float) -> str:
    return re.sub(r"(\d+)@", lambda m: f"{max(1, min(127, int(int(m.group(1)) * factor)))}@", text)




def _written_symbols(written: str) -> List[str]:
    """I simboli del giro scritto a mano («Am F C G», anche con virgole o stanghette); ValueError se uno non e' un accordo."""
    from core.chords import parse_chord_symbol
    symbols = [s for s in re.split(r"[\s,|]+", written) if s]
    for symbol in symbols:
        parse_chord_symbol(symbol)
    return symbols


def _key_of_chords(written: str) -> str:
    """La tonalita' che meglio spiega un giro scritto a mano («Am F C G» -> «Am» o «C»), come la stima della melodia;
    '' se il giro non si legge (l'errore lo dara' _chord_loop)."""
    from core.chords import parse_chord_symbol
    from .melody_generate import estimate_key
    from .rhythm_generate import ChordSpan
    spans = []
    try:
        for i, symbol in enumerate(s for s in re.split(r"[\s,|]+", written) if s):
            chord = parse_chord_symbol(symbol)
            third = 3 if 3 in chord.intervals else 4 if 4 in chord.intervals else None
            seventh = 11 if 11 in chord.intervals else 10 if 10 in chord.intervals else None
            spans.append(ChordSpan(float(i), 1.0, chord.root_pc, 7 in chord.intervals, third, seventh))
    except ValueError:
        return ""
    if not spans:
        return ""
    tonic, mode = estimate_key(spans)
    return _KEY_NAMES[tonic] + ("m" if mode == "minor" else "")


def _tonic_progression(progression: str, key: str) -> str:
    """Il giro con ogni accordo sostituito dall'accordo della tonica («Am F C G» in La minore -> «Am Am Am Am»): il basso del pedale
    tiene la tonica sotto gli accordi che cambiano, con la fondamentale (e la quinta) della tonica."""
    from .rhythm_generate import parse_key
    tonic, mode, _flats = parse_key(key)
    symbol = _KEY_NAMES[tonic] + ("m" if mode == "minor" else "")
    return " ".join(re.sub(r"^(\d*)[A-G][#b]?\S*$", lambda m: m.group(1) + symbol, tok) if not tok.endswith((":", "@")) else tok
                    for tok in progression.split())




def _transpose_symbol(symbol: str, semitones: int) -> str:
    """Un simbolo d'accordo («Am7», «C/E») trasposto di 'semitones': la fondamentale e l'eventuale basso dopo la barra."""
    if not semitones % 12:
        return symbol

    def move(m):
        pc = (_ROOT_PC[m.group(1)[0]] + m.group(1).count("#") - m.group(1)[1:].count("b") + semitones) % 12
        return _KEY_NAMES[pc]
    head, slash, bass = symbol.partition("/")
    head = _SYMBOL_NOTE.sub(move, head, count=1)
    return head + slash + (_SYMBOL_NOTE.sub(move, bass, count=1) if bass else "")


def _chord_loop(written: str, bars: int, bar_beats: float = 4.0, transpose: int = 0) -> Optional[str]:
    """Il giro scritto a mano («Am F C G») ripetuto per 'bars' battute, come testo di accordi: un accordo per battuta intera,
    qualunque sia la metrica (la griglia e' l'ottavo, e ogni accordo dura quanti ottavi ha la battuta), trasposto di
    'transpose' semitoni quando il brano modula."""
    symbols = _written_symbols(written)                     # ValueError se non e' un accordo
    if not symbols:
        return None
    eighths = max(1, int(round(bar_beats * 2)))
    return "8: " + " ".join(f"{eighths}{_transpose_symbol(symbols[i % len(symbols)], transpose)}" for i in range(bars))


def _song_result(c, options, key, bpm, meter, header, active, patterns, boxes, out_sections, total_bars, target, form, beats_per_bar):
    """Il risultato di quick_song: il testo del brano (intestazione, strumenti, effetti, pattern, box) e le scelte fatte."""
    from . import song_generate as E
    from core.i18n import tr as _tr
    seconds = int(round(total_bars * beats_per_bar * 60.0 / bpm))
    label = _genre_labels()[c["genre"]]
    mood_label = _mood_labels()[c["mood"]]
    saved = {k: c[k] for k in ("genre", "mood", "seed", "key", "bpm", "meter", "form", "ensemble", "melody", "ending", "modulation",
                              "density", "chords")}
    saved["bars"] = target                                  # le battute chieste: rigenerando si ottiene la stessa forma
    saved["loop"] = c["loop"]
    saved["seeds"] = c["seeds"]
    saved["styles"] = {p: s for p, s in c["styles"].items() if s}
    saved["instruments"] = c["instruments"]
    if any(c["variants"]):
        saved["variants"] = varianti.shown(c["variants"])
    picked = {part: {k: v for k, v in spec.items() if k in ("style", "instrument") and v} for part, spec in c["parts"].items()}
    if any(picked.values()):                                 # quello che e' stato scelto a mano, parte per parte
        saved["picked"] = {part: spec for part, spec in picked.items() if spec}
    if c.get("track_names"):
        saved["tracks"] = c["track_names"]
    if c["formation"]:
        saved["formation"] = c["formation"]
    lines = [_tr("// Un brano in 60 secondi: genere {genre}, atmosfera {mood}, seme {seed}.", genre=c["genre"], mood=c["mood"],
                 seed=varianti.write_code(c["seed"], c["variants"])),
             "// quick: " + json.dumps(saved, ensure_ascii=False, sort_keys=True, separators=(",", ":")),
             "", header(key).rstrip("\n"), ""]
    kit = _GENRE_KIT.get(c["genre"]) if "drums" in active and options.get("kit", True) not in (False, 0, "0", "no") else None
    if kit:
        kit_name = _kit_name(kit[0])
        lines += [_tr("// Il kit di batteria del genere: si cambia il programma (vedi Gestione strumenti) o si toglie il blocco."), "",
                  f"Strumento {kit_name}:\n  program={kit[1]} percussione=si", ""]
    for part in active:
        if kit and part == "drums":
            lines += [f"Traccia {part_track(c, part)} [{kit_name}]:", ""]
            continue
        lines += [E.add_track("", c["instruments"][part], "", name=part_track(c, part))["text"].rstrip("\n").split("\n")[0].rstrip(), ""]
    fx_rows = _mood_fx(c["genre"], c["mood"]) if options.get("effects", True) not in (False, 0, "0", "no") else ()
    if fx_rows:
        lines += [_tr("// Gli effetti di partenza del genere e dell'atmosfera (catena master): si cambiano o si tolgono come gli altri."), "",
                  "Catena master:\n" + "\n".join("  " + r for r in fx_rows), ""]
    if patterns:
        lines.append(_tr("// I pattern: le battute che si ripetono, scritte una volta sola."))
        lines.append("")
        lines += ["\n\n".join(f"Pattern %{n}:\n  " + b.replace("\n", "\n  ") for n, b in patterns.items()), ""]
    lines.append(_tr("// Le sezioni, ognuna in un box (vista Struttura): si spostano e si copiano."))
    lines.append("")
    lines += ["\n\n".join(boxes)]
    text = "\n".join(lines).rstrip("\n") + "\n"
    return {"text": text, "name": f"{label} {mood_label}", "seed": c["seed"], "variants": list(c["variants"]),
            "code": varianti.write_code(c["seed"], c["variants"]), "key": key, "bpm": bpm, "meter": meter,
            "bars": total_bars, "seconds": seconds, "genre": c["genre"], "mood": c["mood"], "form": form, "ensemble": c["ensemble"],
            "fallback": c["fallback"], "sections": out_sections, "loop": c["loop"], "seeds": c["seeds"],
            "parts": active, "choices": saved, "formation": c["formation"], "left_out": c["left_out"]}


def _section_drums(c, active, bars, beats_per_bar, role, form, idx, last, sections, section_filled, drum_texts, cache, base, closing, lvl, variability, bodies):
    """La batteria di una sezione (un break, un fill, la batteria del genere): si scrive in bodies['drums']."""
    from . import song_generate as E
    brk_kind = _GENRE_BREAK[c["genre"]][1] if role == "break" else None
    if "drums" in active and brk_kind == "hit":
        from .arrange import _break_drums
        bodies["drums"] = _break_drums(bars * beats_per_bar)
    elif "drums" in active and (role in _enters(c["genre"], "drums") or brk_kind == "fill" or role == "fade"):
        variant = idx if form == "loop" else 0
        # i fill legati alla forma: il fill sull'ultima battuta quando cambia sezione (non prima di un break, che e' gia' un fill, ne' in
        # un loop) e il crash sul primo tempo della sezione che arriva dopo un fill, e sempre su quello del ritornello
        fill_last = (form != "loop" and idx < last and role not in ("break", "fade") and brk_kind is None
                     and sections[idx + 1][1] not in ("break", "fade"))
        crash_first = idx > 0 and form != "loop" and role not in ("break", "fade") and (
            role == "chorus" or section_filled.get(idx - 1, False))
        section_filled[idx] = fill_last
        dkey = cache + (variant, fill_last, crash_first)
        if dkey not in drum_texts:
            drum_texts[dkey] = E.generate(base, "drums", {
                "seed": (c["seeds"]["drums"] * 1000 + idx * 17 + 5 + variant) % (2 ** 31), "bars": bars, "intensity": lvl, "variability": variability,
                "style": c["styles"]["drums"], "ending": closing and c["ending"] != "sfumato",
                "fill_every": 1 if brk_kind == "fill" else _fill_every(max(4, c.get("drum_fill", 4)) if c["genre"] == "blues" and c.get("drum_fill", 4) > 0 else c.get("drum_fill", 4), beats_per_bar, c["bpm"]),
                "fill_last": fill_last, "crash_first": crash_first, "keep_hat": c.get("keep_hat", False)})["text"]
        bodies["drums"] = drum_texts[dkey]
        if closing and c["ending"] != "sfumato" and c["genre"] in _FINAL_HITS:
            bodies["drums"] = _final_hits(bodies["drums"])


_FAST_JAZZ = 140              # bpm: da qui il tema del jazz e' bebop come gli assoli; nelle atmosfere distese piu' in la'


def _standard_role(c, role: str) -> str:
    """Il ruolo per core.melody_jazz: la sezione, il giro dell'assolo e se il tema e' disteso (dall'atmosfera)."""
    name = _STANDARD_MELODY_ROLE.get(role, "theme")
    if name == "solo" and c.get("_turn", 0) % 2:
        name = "solo2"
    lyric = c["mood"] in _LYRIC_MOODS
    if c["genre"] != "jazz" or c["meter"] != "4/4":                          # lo swing resta la musica da ballo
        return name + ("/lyric" if lyric else "")
    fast = c["bpm"] >= (_FAST_JAZZ + 30 if lyric else _FAST_JAZZ)
    return name + "/bop" + ("/fast" if fast else "/lyric" if lyric else "")


def _polka_role(c, role: str) -> str:
    """Il ruolo per core.melody_polka: la ripresa fiorita ha un 2 in coda, il ponte e' il trio."""
    if role == "bridge":
        return "trio"
    return ("verse" if role == "verse" else "chorus") + ("2" if c.get("_turn") else "")


def _other_light(key: str) -> str:
    """La tonalita' maggiore sulla stessa tonica di una minore (Am -> A); una maggiore resta com'e'."""
    from .rhythm_generate import parse_key
    tonic, mode = parse_key(key)[:2]
    return _pick_name(tonic) if mode == "minor" else key


def _pick_name(tonic: int) -> str:
    return ("C", "Db", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B")[tonic % 12]


def _in_mode(key: str, semitones: int, mode: str) -> str:
    """La tonalita' 'semitones' sopra 'key', nel modo dato ("" = il suo)."""
    from .rhythm_generate import parse_key
    moved = _shift_key(key, semitones)
    if not mode or parse_key(key)[1] == mode:
        return moved
    return _shift_key("C" if mode == "major" else "Cm", parse_key(moved)[0])


def _trio_key(key: str) -> str:
    """Il trio della polka: una quarta sopra; in minore alla relativa maggiore."""
    return _shift_key(key[:-1], 3) if key.endswith("m") else _shift_key(key, 5)


def _blues_role(c, role: str) -> str:
    """Il ruolo per core.blues: l'ultimo giro (con lo stop), i giri alti, gli assoli (dal secondo, "solo2") o la strofa."""
    if role == "solo":
        return "solo2" if c.get("_turn") else "solo"
    return ("end" if c.get("_stop") else "chorus") if role in ("chorus", "end", "loop") else "verse"


# la seconda strofa riprende il tema della prima, variato (senza, il seme della sezione ne pescava un altro)
_SAME_THEME_GENRES = ("chacha", "psichedelico", "rock", "soul", "fusion", "grunge", "ska", "newwave", "reggae", "hiphop", "chitarrasola", "balcanico78",
                      "marcia", "orchestrale", "elettronica", "mazurka", "tarantella", "afro68", "lofi", "disco", "funk", "ballata68", "samba", "country", "pop", "ballata",
                      "modale", "bluesacustico", "rurale", "folk", "sinfonica", "quartetto", "concerto", "notturno", "reel", "tango", "napoletana",
                      "ragtime", "klezmer", "gospel", "flamenco", "rumba", "salsa")
# i generi con il loro giro scritto: niente rivolti ne' accordi cambiati a caso
_PLAIN_CHORD_GENRES = ("polka", "metal", "punk", *(g for g in _SAME_THEME_GENRES if g != "ska"))
# i generi con la forma e le parti scritte dal loro modulo (core.marcia, core.orchestrale, core.elettronica, core.danze, core.afro,
# core.lofi): solo nel loro metro
_STAGED_GENRES = {"marcia": "4/4", "orchestrale": "4/4", "elettronica": "4/4", "lofi": "4/4", "mazurka": "3/4", "tarantella": "6/8", "afro68": "6/8",
                  "modale": "4/4", "bluesacustico": "4/4", "rurale": "4/4", "folk": "4/4", "sinfonica": "4/4",
                  "quartetto": "4/4", "concerto": "4/4", "notturno": "4/4", "reel": "4/4", "tango": "4/4", "napoletana": "4/4", "ragtime": "4/4", "klezmer": "4/4", "gospel": "4/4", "flamenco": "3/4", "rumba": "4/4", "salsa": "4/4"}
_KEYED_GENRES = ("sinfonica", "quartetto", "concerto", "notturno", "reel", "tango", "napoletana", "ragtime", "gospel")      # il viaggio fra le tonalita' (e i modi) lo decide il loro modulo
_DANCE_GENRES = ("mazurka", "tarantella")
_THREE_BEAT_GENRES = (*_DANCE_GENRES, "flamenco", "afro68", "ballata68", "minuetto", "valzer")
# le melodie con le terzine (core.terzine) e quante ne vuole il genere: lo swing e i suoi parenti, i lenti, il liscio e la marcia. Non i
# generi gia' ternari, quelli a ottavi dritti (rock, punk, disco...) e quelli latini, che hanno la loro clave
_TRIPLET_GENRES = {"reel": 1.2, "tango": 0.6, "napoletana": 1.0, "modale": 0.7, "bluesacustico": 1.0, "rurale": 1.0, "blues": 1.0, "jazz": 1.0, "swing": 1.2, "bigband": 1.2, "rocknroll": 1.0, "ballata": 2.2, "soul": 1.4, "lofi": 1.2,
                   "mazurka": 1.2, "valzer": 1.8, "polka": 0.8, "marcia": 0.8}
_LAP_GENRES = ("swing", "bigband", "bossa", "minuetto", "jazz", "valzer", "pianosolo", "preludio", "corale")   # il gruppo cambia qualcosa a ogni ritorno della sezione
_GROWING_GENRES = ("rock", "balcanico78", "psichedelico", "rocknroll", "metal", "ska", "punk", "disco", "funk", "ballata68", "samba", "country", "pop", "ballata", "soul", "newwave", "afro68", "chacha", "grunge", "reggae", "fusion", "hiphop")
_DODGING_BASS_GENRES = ("rock", "polka", "tarantella")     # il passo del basso scansa il tritono col tema (nel metal e nella fusion e' voluto)
_VARIED_GENRES = ("swing", "bigband", "bossa", "funk", "mazurka", "soul", "newwave", "afro68",
                  "ballata", "ballata68", "chacha", "marcia", "orchestrale", "jazz")                      # il tema che torna e' variato da core.riprese
_VARIED_CHORUS_GENRES = ("folk", "grunge", "disco", "samba", "pop", "valzer", "country", "reggae", "fusion", "hiphop", "lofi", "elettronica", "pianosolo")   # come sopra nei ritornelli; la seconda strofa la varia gia' il loro modulo
_NEW_CHORUS_GENRES = ("folk", "rocknroll", "metal", "ska", "punk", "rock", "balcanico78", "psichedelico", "tarantella", "bossa", "funk", "mazurka", "bigband", "swing", "soul", "newwave", "afro68",
                      "ballata", "ballata68", "chacha", "marcia", "orchestrale",
                      "jazz", "grunge", "disco", "samba", "pop", "country", "valzer", "reggae", "fusion",
                      "hiphop", "lofi", "elettronica", "pianosolo")
_LATE_BREAK_GENRES = ("marcia", "elettronica", "lofi", *_THREE_BEAT_GENRES)   # lo stacco e' gia' nella forma


def _ska_seed(c) -> int:
    return (c["seeds"]["melody"] % 2 ** 27) * 8 + c.get("_turn", 0) % 8


def _fusion_kind(c) -> str:
    from .fusion import kind_of
    return kind_of(c)


def _staged_kind(c) -> str:
    from . import elettronica, orchestrale, sinfonica
    return {"elettronica": elettronica, "sinfonica": sinfonica}.get(c["genre"], orchestrale).kind_of(c)


def _staged_sections(c, target: int, breaks: bool) -> list:
    """Le sezioni della marcia (col Trio), dell'orchestrale (con lo sviluppo) e dell'elettronica (con la salita e il drop)."""
    from . import afro, danze, elettronica, lofi, marcia, orchestrale
    names = {"drum": tr("Percussioni") if c["genre"] == "afro68" else tr("Tamburello"), "pause": tr("Pausa"), "intro": tr("Intro"), "verse": tr("Strofa"), "chorus": tr("Ritornello"), "trio": tr("Trio"), "break": tr("Break"),
             "growth": tr("Sviluppo"), "rise": tr("Salita"), "drop": tr("Drop"), "end": tr("Finale")}
    if c["genre"] == "marcia":
        return marcia.layout(target, names, breaks)
    if c["genre"] in _DANCE_GENRES:
        return danze.layout(c["genre"], target, names)
    if c["genre"] == "modale":
        from .modale import layout
        return layout(target, {**names, "theme": tr("Tema"), "bridge": tr("Ponte"), "solo": tr("Assolo"), "back": tr("Ritorno del tema"), "end": tr("Coda")})
    if c["genre"] in ("bluesacustico", "rurale"):
        from .blues_acustico import SHORT_FORMS, layout
        return layout(target, {**names, "round": lambda n: tr("Giro {n}", n=n)}, 8 if c["prog"][0] in SHORT_FORMS and not c["chords"] else 12)
    if c["genre"] == "folk":
        from .folk import layout
        return layout(target, {**names, "between": tr("Intermezzo")})
    if c["genre"] == "sinfonica":
        from .sinfonica import layout
        return layout(target, {**names, "first": tr("Primo tema"), "second": tr("Secondo tema"), "coda": tr("Coda")})
    if c["genre"] == "quartetto":
        from .quartetto import layout
        return layout(target, {"first": tr("Primo tema"), "second": tr("Secondo tema"), "talk": tr("Conversazione"), "coda": tr("Coda")})
    if c["genre"] == "concerto":
        from .concerto import layout
        return layout(target, {"tutti": tr("Ritornello"), "solo": tr("Episodio"), "other": tr("Episodio di mezzo"), "cadence": tr("Cadenza finale")})
    if c["genre"] == "notturno":
        from .notturno import layout
        return layout(target, {"song": tr("Canto"), "center": tr("Centro"), "coda": tr("Coda")})
    if c["genre"] == "reel":
        from .reel import layout
        return layout(target, {"first": tr("Prima parte"), "second": tr("Seconda parte"), "other": tr("Secondo reel, prima parte"),
                               "other_second": tr("Secondo reel, seconda parte"), "end": tr("Finale")})
    if c["genre"] == "tango":
        from .tango import layout
        return layout(target, {"first": tr("Prima parte"), "second": tr("Seconda parte"), "trio": tr("Trio"), "end": tr("Finale")})
    if c["genre"] == "napoletana":
        from .napoletana import layout
        return layout(target, {**names, "mandolin": tr("Mandolino solo")})
    if c["genre"] == "ragtime":
        from .ragtime import layout
        return layout(target, {**names, "first": tr("Prima parte"), "second": tr("Seconda parte"), "last": tr("Ultima parte")})
    if c["genre"] == "klezmer":
        from .klezmer import layout
        return layout(target, {**names, "first": tr("Prima parte"), "second": tr("Seconda parte"), "third": tr("Terza parte")})
    if c["genre"] == "gospel":
        from .gospel import layout
        return layout(target, {**names, "hands": tr("Mani")})
    if c["genre"] == "flamenco":
        from .flamenco import layout
        return layout(target, {**names, "falseta": tr("Falseta")})
    if c["genre"] == "rumba":
        from .flamenco import rumba_layout
        return rumba_layout(target, {**names, "guitar": tr("Chitarra sola")})
    if c["genre"] == "salsa":
        from .salsa import layout
        return layout(target, {**names, "coro": tr("Coro")})
    if c["genre"] in ("afro68", "lofi"):
        return (afro if c["genre"] == "afro68" else lofi).layout(target, names)
    return (elettronica if c["genre"] == "elettronica" else orchestrale).layout(target, names)


def _song_sections(c, form: str, target: int, loops: Optional[int], short: bool, meter: str, options: dict) -> Tuple[list, bool]:
    """Le sezioni [(nome, ruolo, battute)] del brano, con la forma del suo genere, e se e' una forma di _STAGED_GENRES."""
    sections = _form_sections(form, target, loops, short)
    staged = False                                          # la forma del genere, con il Trio, lo sviluppo o il drop
    if c["genre"] in _CHART_GENRES and form == "aaba" and not short:
        sections = _chart_sections(target)
    elif c["genre"] in _SOLO_CHORUS_GENRES and form == "aaba" and len(sections) >= 8:
        sections[-4:-2] = [(tr("Assolo A"), "solo", b) for _n, _r, b in sections[-4:-2]]
        if c["duration"] and float(c["duration"]) > _LONG_SECONDS:      # i giri in mezzo sono assoli; lo swing, che si balla, li alterna al tema
            for at in range(4, len(sections) - 4, 4 if c["genre"] == "jazz" else 8):
                sections[at:at + 4] = [(tr("Assolo B") if role == "bridge" else tr("Assolo A"), "solo", b) for _n, role, b in sections[at:at + 4]]
    elif c["genre"] == "rocknroll" and form in ("canzone", "ponte") and not short and target >= 14:
        from .rocknroll import sections as twelve_bars       # i giri del blues: dodici battute per sezione
        sections = twelve_bars(target, (tr("Intro"), tr("Strofa"), tr("Ritornello"), tr("Assolo"), tr("Finale")))
    elif c["genre"] == "ballata" and form in ("canzone", "ponte") and not short and target >= 18 and meter == "4/4":
        from .ballata import layout as slow_form             # a tempo lento la forma comune lascia una strofa e un ritornello soli
        sections = slow_form(target, {"intro": tr("Intro"), "verse": tr("Strofa"), "chorus": tr("Ritornello"), "bridge": tr("Ponte"), "end": tr("Finale")})
    elif c["genre"] in ("pianosolo", "ballata68") and form in ("canzone", "ponte") and not short and target >= 18 and not c["loop"]:
        from .pianosolo import layout as recital_form        # lente anche loro: senza il ponte restavano una strofa e un ritornello
        sections = recital_form(target, {"intro": tr("Intro"), "verse": tr("Strofa"), "chorus": tr("Ritornello"), "bridge": tr("Ponte"), "end": tr("Finale")})
    elif c["genre"] == "punk" and form in ("canzone", "ponte"):
        # l'assolo del punk dura otto battute: le altre otto sono una strofa
        sections = [s for name, role, b in sections
                    for s in ([(tr("Strofa"), "verse", 8), (name, role, 8)] if role == "solo" and b == 16 else [(name, role, b)])]
    elif c["genre"] == "chacha" and form in ("canzone", "ponte"):
        # l'assolo e' il montuno; nei brani da 56 battute prende il posto della terza strofa
        extra = len(sections) == 8 and form == "canzone"
        sections = [("Montuno", "solo", b) if role == "solo" or extra and i == 5 else (name, role, b)
                    for i, (name, role, b) in enumerate(sections)]
    elif c["genre"] == "psichedelico" and form in ("canzone", "ponte"):
        # l'assolo e' il viaggio, sedici battute: nei brani da 56 prende il posto di un ritornello e della terza strofa (o del ponte)
        if len(sections) == 8:
            sections = [*sections[:4], (tr("Viaggio"), "solo", 16), *sections[6:]]
        sections = [(tr("Viaggio"), role, b) if role == "solo" else (name, role, b) for name, role, b in sections]
    elif c["genre"] == "newwave" and form in ("canzone", "ponte"):
        # l'assolo e' la parte strumentale; nei brani da 56 battute prende il posto della terza strofa (o del ponte)
        sections = [(tr("Strumentale"), "solo", b) if role == "solo" or len(sections) == 8 and i == 5 else (name, role, b)
                    for i, (name, role, b) in enumerate(sections)]
    elif c["genre"] == "fusion" and form in ("canzone", "ponte") and not short:
        # l'assolo ha due giri da otto battute, il secondo in un'altra tonalita': nei brani da 56 prende il posto di un ritornello e
        # della terza strofa (o del ponte), in quelli piu' corti ha un giro solo, se c'e' posto
        if len(sections) == 8:
            sections = [*sections[:4], (tr("Assolo"), "solo", 16), *sections[6:]]
        elif not any(role == "solo" for _n, role, _b in sections) and len(sections) >= 6:
            sections[3] = (tr("Assolo"), "solo", 8)
        sections = [s for name, role, b in sections for s in ([(name, role, 8)] * 2 if role == "solo" and b == 16 else [(name, role, b)])]
    elif c["genre"] in ("grunge", "rock", "soul", "metal", "balcanico78") and form in ("canzone", "ponte") and not short:
        # l'assolo e' corto, otto battute: nei brani da 56 prende il posto della terza strofa (o del ponte), in quelli piu' corti
        # sta prima dell'ultimo ritornello, se c'e' posto
        if len(sections) == 8:
            sections[5] = (tr("Assolo"), "solo", 8)
        elif not any(role == "solo" for _n, role, _b in sections) and sum(b for _n, _r, b in sections) + 8 <= target and len(sections) >= 5:
            sections.insert(-2, (tr("Assolo"), "solo", 8))
        if c["genre"] == "grunge":
            sections = [s for name, role, b in sections
                        for s in ([(tr("Strofa"), "verse", 8), (name, role, 8)] if role == "solo" and b == 16 else [(name, role, b)])]
    elif c["genre"] == "reggae" and form in ("canzone", "ponte") and not short:
        # il passaggio dub, prima dell'ultimo ritornello (o del finale): nei brani da 56 battute al posto della terza strofa
        sections = [("Dub", "solo", min(b, 8)) if role == "solo" or len(sections) == 8 and i == 5 else (name, role, b)
                    for i, (name, role, b) in enumerate(sections)]
        if not any(role == "solo" for _n, role, _b in sections) and len(sections) >= 4 and target >= 20:
            sections.insert(-1 if len(sections) == 4 else -2, ("Dub", "solo", 8 if sum(b for _n, _r, b in sections) + 8 <= target else 4))
    elif c["genre"] in _STAGED_GENRES and form in ("canzone", "ponte") and not short and target >= 18 and meter == _STAGED_GENRES[c["genre"]]:
        sections = _staged_sections(c, target, options.get("breaks", True) not in (False, 0, "0", "no"))
        staged = True
    elif c["genre"] == "preludio" and form in ("canzone", "ponte") and not short and target >= 10 and meter == "4/4":
        from .preludio import layout as journey
        sections = journey(target, {"a": tr("A"), "growth": tr("Sviluppo"), "end": tr("Finale")})
    elif c["genre"] == "corale" and form == "binaria" and not short and target >= 12 and meter == "4/4":
        from .corale import layout as hymn_form
        sections = hymn_form(target, {"a": tr("A"), "b": tr("B")})
    elif c["genre"] == "minuetto" and form == "binaria" and not short and target >= 12 and meter == "3/4":
        from .minuetto import layout as minuet_form
        sections = minuet_form(target, {"a": tr("A"), "b": tr("B"), "trio": tr("Trio")})
    elif c["genre"] == "polka" and not c["chords"]:
        sections = [(tr("Trio"), role, b) if role == "bridge" else (name, role, b) for name, role, b in sections]
    if form == GENRES_DATA[c["genre"]]["form"] or {form, GENRES_DATA[c["genre"]]["form"]} == {"canzone", "ponte"}:
        sections = varianti.reshape(c["genre"], c["variants"][0], sections)
    return sections, staged


_LONG_SECONDS = 240           # oltre i 4 minuti le forme dei generi si allungano (fin li' un brano resta quello di sempre)


def _long_sections(c, form: str, target: int, meter: str, options: dict) -> Tuple[list, bool]:
    """Le sezioni di un brano lungo (_LONG_SECONDS): la forma del genere, ripetuta fin dove serve, senza superare 'target' battute."""
    limit = target - (2 if c["genre"] in _GENRE_BREAK else 0) - (4 if c["ending"] == "sfumato" else 0)     # il posto per lo stacco e per la frase che sfuma
    for size in range(limit, 31, -4):
        sections, staged = _song_sections(c, form, size, None, False, meter, options)
        sections = _lengthen(sections, size)
        if sum(b for _n, _r, b in sections) <= limit:
            break
    return sections, staged


def _lengthen(sections: list, target: int) -> list:
    """Le sezioni ripetute fino a circa 'target' battute: fra l'introduzione e il finale il giro torna intero e, dove avanza posto,
    lo precede una sua parte, da una strofa a un ritornello (o a una strofa, se il ritornello non c'e')."""
    first = 1 if sections[0][1] == "intro" else 0
    stop = next((i for i, (_n, role, _b) in enumerate(sections) if role == "end"), len(sections))
    bars_of = lambda some: sum(b for _n, _r, b in some)
    body, room = sections[first:stop], target - bars_of(sections)
    if not body or room <= 0:
        return sections
    goal = "chorus" if any(role == "chorus" for _n, role, _b in body) else "verse"
    turns, room = divmod(room, bars_of(body))
    parts = [body[a:b] for a in range(len(body)) if body[a][1] == "verse" for b in range(a + 1, len(body) + 1) if body[b - 1][1] == goal]
    part = max((p for p in parts if bars_of(p) <= room), key=bars_of, default=[])
    return [*sections[:first], *part, *body * (turns + 1), *sections[stop:]]


def _guitar_kind(c) -> str:
    from .chitarra import kind_of
    return kind_of(c)


def _melody_part(c, options, form, role, bars, lvl, skey, project_color, chords_track, seed_of, bodies, beats_per_bar, verse_mean):
    """La melodia di una sezione; se il ritornello esce piu' basso della strofa si riscrive spostato in su. Restituisce (testo, altezza media della strofa)."""
    from . import song_generate as E
    mstyle = _MELODY_STYLE[c["melody"]]
    a_section = (form == "aaba" and role in ("verse", "chorus", "end")) or form == "binaria"   # il tema, ogni volta uguale
    if c["genre"] == "blues" and bars % 12 == 0 and role in _BLUES_HEAD_ROLES:
        mstyle = "melody_blues"
    elif c["genre"] in _GENRE_MAIN_MELODY:
        mstyle = _GENRE_MAIN_MELODY[c["genre"]]
    elif role == "verse" and "verse" not in _ENTER["melody"] and not a_section:   # la strofa: piu' rada del ritornello
        mstyle = _GENRE_VERSE_MELODY.get(c["genre"]) or _VERSE_MELODY_STYLE.get(mstyle, mstyle)
    riff = mstyle in ("melody_riff", "melody_blues") or a_section
    comfort = _COMFORT_HIGH.get(c["instruments"]["melody"])
    if comfort and lvl == "full" and role != "verse" and not a_section:
        comfort += _SCREAM                                     # il ritornello piu' intenso: il grido del sax
        if c["genre"] == "fusion" and c["instruments"]["melody"] == "Vibraphone":
            comfort = _COMFORT_HIGH["Vibraphone"]              # il vibrafono non grida: sopra il fa non ha lamelle
    melody_call = lambda lift, degrees=0: E._quick_melody(project_color, chords_track, c["instruments"]["melody"], mstyle, skey, bars,
                           # lo ska: il seme del tema e la volta della strofa (vedi core.ska), uguali in tutto il brano
                           _ska_seed(c) if c["genre"] in _SAME_THEME_GENRES
                           # l'AABA del jazz: un seme solo, cosi' l'assolo riparte dalla testa del tema
                           else c["seeds"]["melody"] % 2 ** 31 if _GENRE_CHARACTER.get(c["genre"]) == "standard" and form == "aaba"
                           else c["seeds"]["melody"] % 2 ** 31 if c["genre"] in ("polka", "punk")     # le riprese tornano sullo stesso tema
                           else seed_of("melody", 98 if role == "verse" or a_section else 99),
                           # il riff della strofa resta a ottavi: la strofa e' gia' piu' rada per le battute di risposta
                           # nei balli (polka, tarantella) la strofa resta ballabile: le note lunghe del livello leggero la fermano
                           "normal" if a_section else ("normal" if riff or c["genre"] in _DANCE_VERSE_GENRES else "light")
                           if role == "verse" else lvl,
                           {**E._variation({"seed": seed_of("melody", 99)}),
                            # la ripresa della strofa canta lo stesso tema, variato: il seme del tema, non quello della sezione
                            **({"seed": _ska_seed(c)} if c["genre"] in _SAME_THEME_GENRES else {"seed": _ska_seed(c)} if c["genre"] in ("minuetto", "valzer", "pianosolo", "corale", "rocknroll", "metal", "punk") else {}),
                            "scale_kind": c.get("scale") or _GENRE_SCALE.get(c["genre"], ""),
                            "character": _GENRE_CHARACTER.get(c["genre"], ""),
                            # il quinto numero del codice: un altro tema, lo stesso in tutte le sezioni (core.temi)
                            **({"theme": f"{c['seeds']['melody']}/{c['variants'][4]}"} if c["variants"][4] else {}),
                            **({"reprise": c["_turn"]} if (c["genre"] in _VARIED_GENRES or c["genre"] in _VARIED_CHORUS_GENRES and (role == "chorus" and c["genre"] != "country" or c.get("_turn", 0) > 1)) and c.get("_turn")
                               and not (c["genre"] == "marcia" and role == "bridge" or c["genre"] == "jazz" and (c.get("_again") or role in ("end", "solo"))) else {}),      # il Trio torna grandioso, ma e' lo stesso canto
                            # la big band: le sezioni del tema (il riff, il ponte, l'ultima A) le scrive core.melody_bigband
                            "role": _CHART_MELODY_ROLE.get(role, "") if c["genre"] in _CHART_GENRES
                            else f"{role}/{_fusion_kind(c)}" if c["genre"] == "fusion"
                            else f"{role}/{_guitar_kind(c)}" if c["genre"] == "chitarrasola"
                            else f"{role}/{_staged_kind(c)}" if c["genre"] in ("orchestrale", "elettronica", "sinfonica")
                            else f"{role}/{c['genre']}" if c["genre"] in _DANCE_GENRES
                            else role if c["genre"] in ("reel", "tango", "napoletana", "ragtime", "klezmer", "gospel", "flamenco", "rumba", "salsa", "quartetto", "concerto", "notturno", "modale", "bluesacustico", "rurale", "folk", "marcia", "afro68", "lofi", "disco", "funk", "ballata68", "samba", "country", "pop", "ballata", "chacha", "psichedelico", "newwave", "grunge", "rock", "soul", "reggae", "hiphop", "minuetto", "valzer", "pianosolo", "corale")
                            or c["genre"] == "balcanico78" and c["meter"] == "7/8"
                            else _blues_role(c, role) if c["genre"] == "blues"
                            else _polka_role(c, role) if c["genre"] == "polka"
                            else _standard_role(c, role) if _GENRE_CHARACTER.get(c["genre"]) == "standard"
                            else _ROCKNROLL_MELODY_ROLE.get(role, "verse") if c["genre"] in ("rocknroll", "punk", "metal", "ska")
                            else "chorus" if role in ("chorus", "end") and not a_section
                            else "verse" if role == "verse" and not a_section else "",
                            # nei generi del blues il tritono col basso e' il loro suono (la settima sulla terza
                            # del basso, la terza minore sulla sesta del boogie): li' la melodia non lo evita
                            "bass_notes": (_bass_notes(bodies.get("bass"))
                                           if c["genre"] not in TRITONE_GENRES else []),
                            **{k: table[c["genre"]] for k, table in (("syncopation", _GENRE_SYNCOPATION),
                                                                       ("appoggiatura", _GENRE_APPOGGIATURA))
                               if c["genre"] in table},
                            "figure": _figures_for(c["genre"], c["instruments"]["melody"])
                            if options.get("figures", True) not in (False, 0, "0", "no") else ""},
                           comfort_high=comfort, octave_min=_melody_octave(c["genre"], skey),
                           lift=lift, lift_degrees=degrees)
    base_lift = 0 if a_section else _SECTION_LIFT.get(c["genre"], {}).get(role, 0)
    body = melody_call(base_lift)
    if role == "verse" and not a_section:
        verse_mean = _mean_pitch(body, c["instruments"]["melody"], c["meter"])
    elif role == "chorus" and not a_section and verse_mean is not None:
        # il ritornello sta sopra la strofa: se e' venuto piu' basso (le frasi del ritornello hanno un altro
        # profilo e un altro ritmo) si riscrive con il centro spostato in su, fino a una quinta
        mean = _mean_pitch(body, c["instruments"]["melody"], c["meter"])
        if mean is not None and mean < verse_mean:
            # prima le frasi riscritte con il centro piu' in alto (tre tentativi intorno a quello che serve), poi la stessa
            # melodia trasposta di due, tre o quattro gradi della scala (il motivo resta quello). Si tiene il primo tentativo che
            # sale davvero, arriva all'altezza della strofa, sui tempi forti resta sulle note dell'accordo quanto la prima
            # versione e non salta molto piu' di lei; se nessuno ci riesce, quello che si avvicina di piu' (al piu' una nota
            # dell'accordo in meno: con le note anticipate il primo tempo cambia di piu' da un'altezza all'altra). Spostate
            # in semitoni le frasi si deformavano: il ritornello della ballata (seme 2) saliva con quattro salti su undici
            # intervalli, quello del country (seme 2) con il 23 % di salti contro il 6 %.
            spans = E._chords_of(project_color, chords_track, None)[0]
            inst_m = c["instruments"]["melody"]
            fit = _downbeat_fit(body, inst_m, c["meter"], spans, beats_per_bar)
            leaps = _leap_share(body, inst_m, c["meter"])
            peaks = _peak_count(body, inst_m, c["meter"])
            need = min(7, int(round(verse_mean + 3 - mean)))
            tries = [(base_lift + extra, 0) for extra in dict.fromkeys(max(2, min(7, need + d)) for d in (0, 1, -1, 2))]
            tries += [(base_lift, degrees) for degrees in (2, 3, 4)]
            found = []                                       # (arriva alla strofa, tiene le note dell'accordo, altezza, testo)
            for lift_now, degrees in tries:
                higher = melody_call(lift_now, degrees)
                higher_mean = _mean_pitch(higher, inst_m, c["meter"]) or mean
                if higher_mean <= mean + 1 or _leap_share(higher, inst_m, c["meter"]) > max(0.2, leaps + 0.1):
                    continue
                higher_fit = _downbeat_fit(higher, inst_m, c["meter"], spans, beats_per_bar)
                if higher_fit < fit - 1:
                    continue
                single_peak = _peak_count(higher, inst_m, c["meter"]) <= max(1, peaks)
                found.append((higher_mean >= verse_mean, higher_fit >= fit, single_peak, degrees == 0, higher_mean, higher))
                if all(found[-1][:3]):
                    break                                    # arriva alla strofa, tiene le note e il culmine: basta cosi'
            if found:
                # prima quelli che arrivano all'altezza della strofa, poi quelli che tengono le note dell'accordo, poi quelli che
                # non toccano il culmine piu' volte della prima versione, poi le frasi riscritte (scelte dal punteggio: la
                # trasposizione per gradi riporta le note forti sull'accordo e allarga qualche intervallo), poi i piu' alti
                body = max(found, key=lambda f: f[:5])[5]
    return body, verse_mean


def _section_bodies(c, options, form, key, bars, role, beats_per_bar, bar_beats, active, styles, variability, verse_melody, auto_voice, chords_track, parse_key_now, base, skey, closing, lvl, bass_style, tonic_bass, h_role, h_sidx, seed_of, solo_turn, verse_mean):
    """Le parti di una sezione (accordi, accompagnamenti, basso, melodia, seconda voce): {parte: testo}. Restituisce (parti, altezza media della strofa)."""
    from . import song_generate as E
    from .rhythm_generate import parse_key as rg_parse_key
    from core.project_io import parse_project_text
    written = _chord_loop(c["chords"], bars, bar_beats, (rg_parse_key(skey)[0] - rg_parse_key(key)[0]) % 12) if c["chords"] else None
    progression = written or E.generate(base, "progression", {
        "key": skey, "style": styles[h_role], "bars": bars, "chord_bars": 1.0,
        "seed": (c["seeds"]["progression"] * 1000 + h_sidx * 17) % (2 ** 31),
        "ending": closing and c["ending"] != "sfumato" and c["genre"] not in ("balcanico78", "modale"), "variability": 0 if c["genre"] in _PLAIN_CHORD_GENRES else variability,
        "inversions": _float(options.get("inversions"), 0.0 if c["genre"] in _PLAIN_CHORD_GENRES else 0.35)})["text"]
    colored = progression
    how = _MOOD_COLOR.get(c["mood"], {}).get("chords") or _GENRE_CHORD_COLOR.get(c["genre"])
    if how and not written and c["genre"] not in _OWN_CHORD_GENRES:
        from .rhythm_generate import parse_key
        tonic_pc, mode_now = parse_key(skey)[:2]
        colored = _color_chords(progression, tonic_pc, how, _melody_scale(c["genre"], tonic_pc, mode_now))   # solo settime della scala
    if c["genre"] in _CHART_GENRES and not written:
        # la big band: sugli accordi maggiori la sesta, non la settima maggiore (come la suonano la sezione e gli ottoni, e come
        # negli arrangiamenti dello swing); la chitarra e il pianoforte con il maj7 urtavano con la fondamentale dei fiati
        colored = re.sub(r"(?<=[A-G])([#b]?)maj7\b", r"\g<1>6", colored)
    if not written and c["genre"] in _GENRE_CHORD_STYLE:                  # i colori che il genere non usa (maj7 in una marcia)
        progression = _genre_chords(progression, c["genre"])
        colored = _genre_chords(colored, c["genre"])
    if closing and not written and c["ending"] != "sfumato" and c["genre"] in _FINAL_CHORD:
        progression = _color_last_chord(progression, _FINAL_CHORD[c["genre"]])
        colored = _color_last_chord(colored, _FINAL_CHORD[c["genre"]])
    temp = E.add_track(base, chords_track, progression)["text"]                # il basso: le triadi
    temp_color = E.add_track(base, chords_track, colored)["text"] if colored != progression else temp
    temp_bass = E.add_track(base, chords_track, _tonic_progression(progression, skey))["text"] if tonic_bass else temp
    project = parse_project_text(temp, "Brano")
    project_color = parse_project_text(temp_color, "Brano") if colored != progression else project       # la melodia: gli accordi suonati
    bodies = {"_harmony": E._chords_of(project_color, chords_track, None)[0]} if c["genre"] in _DODGING_BASS_GENRES else {}
    if c["genre"] == "metal" and abs(bar_beats - 4.0) < 1e-6 and beats_per_bar == 4:
        bodies["_chords"] = E._chords_of(project, chords_track, None)[0]
        bodies["_scale"] = _melody_scale(c["genre"], *parse_key_now(skey))
    if (c["genre"] in ("blues", "punk", "swing", "bigband", "bossa", "jazz", "pianosolo", "preludio", "corale", "rocknroll") or c["genre"] in _SAME_THEME_GENRES and c["genre"] not in ("balcanico78", *_THREE_BEAT_GENRES)) and abs(bar_beats - 4.0) < 1e-6 \
            or c["genre"] in _THREE_BEAT_GENRES and abs(bar_beats - 3.0) < 1e-6 \
            or c["genre"] == "balcanico78" and abs(bar_beats - 3.5) < 1e-6:
        bodies["_chords"] = E._chords_of(project_color, chords_track, None)[0]
        bodies["_scale"] = _melody_scale(c["genre"], *parse_key_now(skey))
    reg_text = temp_color                              # gli accompagnamenti vedono dove suonano il basso e la melodia (registri)
    for p, part in sorted(enumerate(active), key=lambda ip: ip[1] not in ("bass", "melody")):
        if role == "break":
            if part == "drums" or part not in _BREAK_PARTS[_GENRE_BREAK[c["genre"]][1]]:
                continue
        elif part == "drums" or (role == "fade" and part not in _FADE_PARTS) or (
                role != "fade" and role not in _enters(c["genre"], part, verse_melody)
                and not (part == "melody" and form == "aaba" and role == "bridge")      # l'AABA: il ponte e' meta' del tema
                and not (part == "melody" and form == "binaria")):                    # la binaria: la melodia sempre
            continue
        if (part == "comp2" and c["genre"] != "newwave" and role != "fade" and "pad" in active and c["styles"].get("comp2") == "sustained"
                and c["styles"].get("pad") == "sustained" and role in _enters(c["genre"], "pad")):
            continue            # due tappeti di accordi tenuti: nelle sezioni del tappeto resta lui (gli archi), l'organo tace
        part_lvl = "normal" if lvl == "light" and ((c["genre"], part) in _PART_ALWAYS_NORMAL
                                                   or part in c.get("steady_parts", ())
                                                   or (part == "bass" and c["genre"] in _STEADY_BASS_GENRES)) else lvl
        common = {"seed": seed_of(part, p + 1), "bars": bars, "intensity": part_lvl,
                  "variability": 0 if part == "comp" and c["genre"] in _STEADY_COMP_GENRES else variability}
        if part in ("comp", "comp2", "horn", "pad"):
            octave_opt = ({"octave": _GENRE_COMP_OCTAVE[c["genre"]]} if part == "comp" and c["genre"] in _GENRE_COMP_OCTAVE else {})
            if part == "horn" and c["genre"] in _GENRE_HORN_OCTAVE:
                # i background della big band sotto il tema: all'ottava 4, con l'ottava piena, arrivavano al la5
                octave_opt = {"octave": _GENRE_HORN_OCTAVE[c["genre"]]}
            if c["styles"][part] in _LOW_COMP_STYLES:
                # i power chord in basso (sol3-re4): all'ottava 4 stavano sulla melodia; restano li' anche dove il
                # registro libero sopra il basso li spingeva in su
                octave_opt = {"octave": 3, "leave_space": False}
            body = E.generate(reg_text, "comping", {**common, **octave_opt, "source": chords_track, "style": c["styles"][part],
                                                "instrument": c["instruments"][part],
                                                "voice_leading": options.get("voice_leading", True) not in (False, 0, "0", "no"),
                                                "symbols": options.get("symbols", True) not in (False, 0, "0", "no")
                                                and not (part == "horn" and "melody" in bodies)})["text"]
            if part == "horn" and c["genre"] in _CHART_GENRES:
                # la big band: i colpi degli ottoni (l'introduzione, le risposte al riff e nel ponte, i riff di sottofondo
                # dietro l'assolo, lo shout dell'ultima A)
                from .bigband import brass_part
                if role == "chorus" and not c["_turn"] and c["duration"] and float(c["duration"]) > 45:
                    continue                                 # la prima A: il tema e i sassofoni soli; gli ottoni rispondono dalla seconda
                made = brass_part(role, bodies.get("melody"), E._chords_of(project_color, chords_track, None)[0],
                                  bars * bar_beats, bar_beats, seed_of(part, p + 1))
                if made:
                    body, bodies["_hits"] = made
                else:
                    body = _scale_velocity(body, 0.8)
            if part == "horn" and "melody" in bodies and c["styles"].get("horn") == "horn_stabs":
                # nel soul i fiati rispondono alla voce dappertutto; negli altri generi nella strofa, e nel ritornello spingono
                body = _horns_in_gaps(body, bodies["melody"], answer=role == "verse" or c["genre"] in _HORN_ANSWER_GENRES)
                if not _plays(body):
                    continue                           # tutte pause: il box non si scrive
        elif part == "bass":
            kicks = ({"kick_beats": _style_kicks(c["styles"]["drums"], bars, beats_per_bar)}
                     if c["genre"] in _BASS_ON_KICK and c["styles"].get("drums") else {})
            steady = {"variability": 0} if c["genre"] in _STEADY_BASS_GENRES else {}
            body = E.generate(temp_bass, "bass", {**common, **kicks, **steady, "source": chords_track, "style": bass_style,
                                             "instrument": c["instruments"]["bass"],
                                             "ending": closing and c["ending"] != "sfumato"})["text"]
            body = _fold_into_range(body, c["instruments"]["bass"])      # un riff largo, con una tonalita' alta, esce dall'estensione
        else:
            body, verse_mean = _melody_part(c, options, form, role, bars, lvl, skey, project_color, chords_track, seed_of, bodies, beats_per_bar,
                                         verse_mean)
        if role == "break" and _GENRE_BREAK[c["genre"]][1] == "hit":
            from .arrange import _first_hit_only
            body = _first_hit_only(body)
            if body is None:
                continue
        bodies[part] = body
        if part == "melody" and c["genre"] in _CHART_GENRES and "harm" in active and role in _CHART_MELODY_ROLE:
            # la big band: la sezione dei sassofoni a blocchi sotto il tema (anche nel ponte e nell'ultima A)
            from .bigband import sax_section
            from core.instruments import get_instrument as _gi
            section = sax_section(body, E._chords_of(project_color, chords_track, None)[0], bars * bar_beats,
                                  max(_gi(c["instruments"]["harm"]).range_low, E.REAL_LOW.get(c["instruments"]["harm"], 0)))
            if section:
                bodies["harm"] = section
            if "bari" in active:                              # il baritono: il tema un'ottava sotto, il fondo della sezione
                from .bigband import baritone
                low_bari = _gi(c["instruments"]["bari"]).range_low
                bari = baritone(body, bars * bar_beats, low_bari, _COMFORT_HIGH.get(c["instruments"]["bari"], 68) + 1,
                                E._chords_of(project_color, chords_track, None)[0])
                if bari:
                    bodies["bari"] = bari
        elif part == "melody" and (role == "chorus" or c["genre"] == "polka" and role in ("bridge", "end")
                                  or c["genre"] in ("marcia", "mazurka") and role == "bridge" and c.get("_turn")) and "harm" in active:
            from core.instruments import get_instrument as _gi
            voice_kind = auto_voice or "thirds"
            harm_instrument = _gi(c["instruments"]["harm"])
            tonic_pc, mode_now = parse_key_now(skey)
            voice = _second_voice(body, E._chords_of(project_color, chords_track, None)[0],
                                  _melody_scale(c["genre"], tonic_pc, mode_now), voice_kind,
                                  max(harm_instrument.range_low, E.REAL_LOW.get(c["instruments"]["harm"], 0)),
                                  harm_instrument.range_high, bars * bar_beats, held_on_chord=c["genre"] == "polka",
                                  apart=c["genre"] == "metal")
            if voice:
                bodies["_voice"] = voice
        if part in ("bass", "melody") and role != "break":
            try:
                grown = E.add_track(reg_text, _REGISTER_STAND_IN.get(part, c["instruments"][part]), body, name="Registro" + part,
                                    compact=False)["text"]
                parse_project_text(grown, "Brano")
                reg_text = grown
            except Exception:
                # il registro e' solo un riguardo: senza, l'accompagnamento resta com'era
                log.debug("quick_song: errore ignorato", exc_info=True)
    return bodies, verse_mean


def _write_part(c, active, auto_voice, bar_beats, bars, beats_per_bar, boxes, bpm, chorus_ids, compact_on, develop, fading, human, patterns, raw_patterns, role, swing, bass_style, bodies, closing, idx, part, sec_start, skey, sname, dev_pattern, harm_body):
    """Una parte di una sezione scritta nel brano: velocita', pattern, umanizzazione, sviluppo del tema; il box va in boxes. Restituisce (pattern del tema, testo della seconda voce)."""
    from . import song_generate as E
    body = bodies[part].strip("\n")
    vfactor = _MOOD_COLOR.get(c["mood"], {}).get("velocity")
    if vfactor and vfactor != 1:                       # l'atmosfera suona piu' piano o piu' forte
        body = _scale_velocity(body, vfactor)
    hot = _part_velocity(part, c["instruments"].get(part, ""))
    if (c["genre"], part) in _GENRE_PART_VELOCITY:          # una parte che nel genere fa un altro lavoro
        hot = _GENRE_INSTRUMENT_VELOCITY.get((c["genre"], part, c["instruments"].get(part)), _GENRE_PART_VELOCITY[(c["genre"], part)])
    if c["genre"] == "afro68" and part != "melody" and c["instruments"].get("melody") in _VILLAGE_SOFT:
        hot *= _VILLAGE_ROOM                               # un solista a corde pizzicate: la band sta un passo indietro
    if c["genre"] in _CHART_GENRES and part == "horn" and role == "end":
        hot = max(hot, 0.85)                           # lo shout: gli ottoni a piena voce sopra la sezione (con 0,61 restavano sotto il contralto)
    if c["genre"] == "grunge" and part == "melody":           # la chitarra solista forte, ma con gli accenti: niente tutto al massimo
        hot = min(hot, 122.0 / max([int(v) for v in re.findall(r"(\d+)@", body)] or [90]))
    if hot != 1:                                       # gli strumenti che a pari velocity coprono le altre parti suonano piu' piano
        body = _scale_velocity(body, hot)
    if fading and role == "end":
        body = _scale_velocity(body, 0.85)
    # lo sfumato: il decrescendo si scrive per ultimo (dopo l'umanizzazione, che rifa' le velocity), senza pattern
    if closing and part == "comp" and c["ending"] != "sfumato" and c["genre"] in _FINAL_CHORD:
        body = _color_last_voicing(body, skey, _FINAL_CHORD[c["genre"]])
    if closing and c["ending"] == "rallentando" and part == "comp" and "tempo=" not in body:
        body = _rallentando(body, bars * beats_per_bar, bpm)
    if compact_on and role == "fade":                 # lo sfumato: le barre e le righe, senza pattern
        from .compact_text import compact
        body = compact(body, bar_beats, part, make_patterns=False)["text"]
    if compact_on and role != "fade":                 # barre e pattern: il testo si legge e si modifica, il suono e' lo stesso
        from .compact_text import compact
        label = {"melody": "Melodia", "harm": "Sezione", "bari": "Baritono"}.get(part) or ("Ottoni" if part == "horn" and c["genre"] in _CHART_GENRES else None) or (
            {("reggae", "bass"): "Riddim", ("hiphop", "comp"): "Campione", ("hiphop", "bass"): "Basso"}.get((c["genre"], part))
            if bodies.get("_chords") and c["genre"] in ("reggae", "hiphop") and not (c["parts"].get(part) or {}).get("style") else None) or (
            "Riff" if part == "comp" and c["genre"] in ("metal", "grunge") and not (c["parts"].get("comp") or {}).get("style") else None) or (bass_style if part == "bass" else c["styles"].get(part)) or part
        made_text = compact(body, bar_beats, label, existing=raw_patterns)
        raw_patterns.update(made_text["patterns"])
        patterns.update({n: (humanize_drums(b, c["styles"]["drums"], human) if part == "drums" and c["genre"] != "newwave" else b)
                         for n, b in made_text["patterns"].items()})
        body = made_text["text"]
    if part == "drums" and not (c["genre"] == "newwave" and bodies.get("_chords")):      # la drum machine sta sulla griglia
        body = humanize_drums(body, c["styles"]["drums"], human)
    elif part in ("bass", "comp"):
        body = humanize_part(body, part, c["genre"], human)
    if c["genre"] == "preludio" and part == "comp" and c["instruments"]["comp"] == "Piano" and c["meter"] == "4/4" and bodies.get("_chords") \
            and not (c["parts"].get("comp") or {}).get("style") and role != "fade":
        from .preludio import pedalled                     # il pedale di risonanza: per ultimo, sul testo gia' con le stanghette
        body = pedalled(body)
        if compact_on:
            patterns.update({n: pedalled(b) for n, b in made_text["patterns"].items()})
    if part == "melody" and c["genre"] in _TRIPLET_GENRES and c["meter"] in ("4/4", "3/4") \
            and not any(bodies.get(v) for v in ("harm", "bari", "_voice")) and not (       # la seconda voce canta le note del tema: due contro tre stonerebbe
                "harm" in active and (role == "chorus" or c["genre"] in _CHART_GENRES and role in _CHART_MELODY_ROLE    # e se entra solo ai ritorni,
                                      or c["genre"] in ("marcia", "mazurka", "polka") and role in ("bridge", "end")
                                      or c["genre"] == "mazurka" and role == "verse")):      # il tema e' lo stesso da subito
        # dopo le barre e i pattern, che vogliono una griglia sola
        from .instruments import get_instrument
        from .rhythm_generate import parse_key
        from .terzine import with_triplets
        voice = get_instrument(c["instruments"]["melody"])
        how = dict(scale=sorted(_melody_scale(c["genre"], *parse_key(skey)[:2])), tonic=parse_key(skey)[0], seed=c["seeds"]["melody"], swing=swing, bpm=bpm,
                   kind="solo" if role.startswith("solo") else "theme", blue=c["genre"] == "blues", beats=int(beats_per_bar),
                   often=_TRIPLET_GENRES[c["genre"]], turns=bool(swing) or c["genre"] in ("blues", "jazz"),
                   quarters=c["genre"] in ("ballata", "lofi", "valzer", "soul"),
                   low=voice.range_low, high=min(voice.range_high, _COMFORT_HIGH.get(c["instruments"]["melody"]) or 127))
        body = with_triplets(body, **how)
        if compact_on and role != "fade":
            patterns.update({n: with_triplets(b, **how) for n, b in made_text["patterns"].items()})
    if role == "fade":
        body = _fade_velocity(body, bars * beats_per_bar)
    if develop and part == "melody" and role == "chorus" and not (c["genre"] in ("polka", "chitarrasola") and c.get("_turn")):
        from .compact_text import _camel
        if c["genre"] in _NEW_CHORUS_GENRES and c.get("_turn"):      # il ritornello che torna ha la seconda frase cambiata: un altro pattern
            dev_pattern = "Melodia" + _camel(sname) + "BCDEFGH"[(c["_turn"] - 1) % 7]
        dev_pattern = dev_pattern or "Melodia" + _camel(sname)
        patterns.setdefault(dev_pattern, body)
        body = "%" + dev_pattern
        if idx == chorus_ids[-1]:
            from core.instruments import get_instrument
            top = _top_pitch(patterns[dev_pattern], c["instruments"]["melody"], c["meter"])
            # l'ultimo ritornello all'ottava sopra, se ci sta: dentro l'estensione e dentro il registro dove lo
            # strumento suona bene (l'armonica arrivava al sol6, stridula)
            ceiling = min(get_instrument(c["instruments"]["melody"]).range_high,
                          _OCTAVE_LIFT_HIGH.get(c["instruments"]["melody"], 127),
                          (_COMFORT_HIGH.get(c["instruments"]["melody"]) or 127)
                          + (0 if c["genre"] == "fusion" and c["instruments"]["melody"] == "Vibraphone" else _SCREAM))
            # la seconda voce a terze (.thirds) sta sopra la melodia: la sua nota piu' alta deve stare dentro l'estensione
            low_voice = c["genre"] in ("grunge", "marcia", "folk") or c["genre"] == "newwave" and skey.endswith("m")        # la voce resta bassa
            if top is not None and not low_voice and top + 12 + (4 if "harm" in active else 0) <= ceiling:
                body += ".octave(1)"
            harm_body = "%" + dev_pattern + ".thirds"
        if auto_voice:
            harm_body = "%" + dev_pattern + {"thirds": ".step(-2)", "sixths": ".step(-5)"}[auto_voice] + \
                (".octave(1)" if body.endswith(".octave(1)") else "")
        if bodies.get("_voice") and (auto_voice or idx == chorus_ids[-1]):
            voice_pattern = next(name for name in [dev_pattern + "Voce"] + [f"{dev_pattern}Voce{x}" for x in "BCDEFGH"]
                                 if patterns.get(name, bodies["_voice"]) == bodies["_voice"] or name.endswith("VoceH"))
            patterns.setdefault(voice_pattern, bodies["_voice"])      # la voce scansa il gruppo, che a ogni ritorno puo' cambiare
            harm_body = "%" + voice_pattern + (".octave(1)" if body.endswith(".octave(1)") else "")
        elif auto_voice and "harm" in c["instruments"] and not harm_body.endswith(".octave(1)"):
            # la seconda voce sta sotto la melodia (terze, seste): se esce sotto l'estensione del suo strumento sale d'ottava
            from core.instruments import get_instrument
            low = _top_pitch(patterns[dev_pattern], c["instruments"]["melody"], c["meter"], lowest=True)
            if low is not None and low - (9 if auto_voice == "sixths" else 4) < get_instrument(c["instruments"]["harm"]).range_low:
                harm_body += ".octave(1)"
    if swing and part in _SWING_PARTS:
        body = swing + " " + body.lstrip()
    boxes.append(E._box_header(part_track(c, part), sname, sec_start) + "\n" + E._indent(body))
    return dev_pattern, harm_body


def quick_song(options: Optional[dict] = None) -> dict:
    """Un brano completo.

    options (tutte facoltative): genre, mood, duration (secondi; oppure bars o loop), seed, key, bpm, meter, form, ensemble,
    melody ('nessuna' o uno stile), ending, modulation, density (0-1, piu' semplice o piu' ricco), chords (un giro scritto a
    mano), variability, e parts: {parte: {seed, style, instrument}} per le scelte di ogni parte (PARTS).
    Restituisce {text, name, seed, key, bpm, meter, bars, seconds, genre, mood, form, ensemble, fallback, sections, loop,
    seeds, choices}."""
    from . import song_generate as E
    from .rhythm_generate import parse_key as rg_parse_key
    parse_key_now = lambda k: tuple(rg_parse_key(k)[:2])
    from core.instruments import make_instrument_available
    from core.project_io import parse_project_text
    c = resolve(options)
    meter, bpm, key = c["meter"], c["bpm"], c["key"]
    header = lambda k: f"ST: 2.6\nTempo: {bpm} BPM\nMetrica: {meter}\nTonalita: {k}\n\n"
    bar_beats = E._bar_beats(parse_project_text(header(key), "Brano"))
    beats_per_bar = bar_beats

    # la durata: secondi -> battute, a frasi intere
    if c["bars"]:
        target = c["bars"]
    elif c["duration"]:
        target = _phrases(float(c["duration"]) * bpm / 60.0 / beats_per_bar, 4)
    else:
        target = _phrases(60.0 * bpm / 60.0 / beats_per_bar, 4)
    form = "loop" if c["loop"] else c["form"]
    loops = 4 if c["loop"] else None
    short = bool(c["duration"]) and float(c["duration"]) <= 20 and not c["bars"]
    long = c["duration"] and float(c["duration"]) > _LONG_SECONDS and not c["bars"] and not loops
    if long:
        sections, staged = _long_sections(c, form, int(float(c["duration"]) * bpm / 60.0 / beats_per_bar), meter, options)
    else:
        sections, staged = _song_sections(c, form, target, loops, short, meter, options)
    total_bars = sum(b for _n, _r, b in sections)

    # l'intensita' di ogni ruolo, spostata dalla densita'
    shift = int(round((c["density"] - 0.5) * 2))
    def level(name):
        return _LEVELS[max(0, min(2, _LEVELS.index(name) + shift))]
    verse_i, chorus_i = (level(c["intensities"][0]), level(c["intensities"][1]))
    intensity = {"intro": _GENRE_INTRO_INTENSITY.get(c["genre"], "light"), "verse": verse_i, "chorus": chorus_i, "bridge": verse_i if verse_i != "light" else "normal",
                 "solo": chorus_i, "end": chorus_i, "loop": chorus_i}
    if c["genre"] in _ALWAYS_NORMAL:                         # l'arpeggio, il corale: leggero vorrebbe dire note lunghe
        intensity = {role: ("normal" if level == "light" else level) for role, level in intensity.items()}
    variability = c["variability"] if c["variability"] is not None else 0.2 + 0.4 * c["density"]
    variability = float(variability)
    styles = {"verse": c["prog"][0], "intro": c["prog"][c["genre"] == "grunge"], "chorus": c["prog"][1], "solo": c["prog"][0], "bridge": c["prog"][2],
              "end": c["prog"][1], "loop": c["prog"][0]}

    if c["genre"] == "balcanico78":                          # l'assolo: quasi fermo sulla tonica
        light = parse_key_now(key)[1] == "major"
        styles["solo"], styles["end"] = ("balkan_vamp", "balkan_hijaz") if light else ("balkan_vamp_minor", "balkan_kolo")
    if c["genre"] in ("marcia", *_DANCE_GENRES) and not staged and parse_key_now(key)[1] == "minor":
        styles["bridge"] = c["prog"][0]                      # senza il Trio il ponte resta nella tonalita' minore
    if staged and not c["chords"]:                           # i giri delle sezioni che solo questi generi hanno
        light = parse_key_now(key)[1] == "major"
        if c["genre"] == "marcia":                           # la fanfara resta sospesa; dal Trio in poi si e' in maggiore
            styles.update({"intro": "half_cadence" if light else "andalusian", "solo": "half_cadence", "end": "liscio_short"})
            if not any(role == "bridge" for _n, role, _b in sections):
                styles["end"] = "liscio_short" if light else "liscio_minor_short"
        elif c["genre"] == "orchestrale":                    # lo sviluppo passa da una dominante all'altra
            styles["bridge"] = "bridge_dominants" if light else "bridge_relative"
        elif c["genre"] in _DANCE_GENRES:                    # le frasi corte sospese o chiuse; il Trio e' sempre in maggiore
            styles.update({"intro": "half_cadence" if light else "andalusian", "end": "liscio_short" if light else "liscio_minor_short"})
        else:
            styles["bridge"] = c["prog"][1]
    if c["genre"] in _OWN_PROGS:
        light = parse_key_now(key)[1]
        styles["bridge"] = c["prog"][2]
        if c["genre"] in _OWN_SHORT:
            opening, coda = _OWN_SHORT[c["genre"]][light]
            styles["intro"], styles["end"] = opening, coda or styles["end"]
        else:
            styles["end"] = styles["verse"]
        if staged and c["genre"] == "quartetto":
            from .quartetto import ends_bright
            styles["end"] = _OWN_SHORT["quartetto"]["major" if ends_bright(sections, light == "minor") else "minor"][1]
        if staged and c["genre"] == "napoletana":            # il mandolino suona il ritornello
            styles["solo"] = c["prog"][1]
        if staged and c["genre"] == "salsa":                 # il montuno e il mambo girano sul giro corto
            styles["solo"] = c["prog"][2]
        if staged and c["genre"] == "ragtime":               # dal trio in poi si e' in maggiore, una quarta sopra
            styles["solo"] = "rag_finish"
            if any(one[1] == "solo" and two[1] == "end" for one, two in zip(sections, sections[1:])):
                styles["end"] = "rag_close"
        if c["genre"] in _KEYED_GENRES and not staged:         # fuori dalla forma sonata non si cambia modo
            styles.update({role: c["prog"][0] for role in ("chorus", "bridge", "end", "loop", "solo")})
        elif c["genre"] in ("modale", "folk") and not staged:
            styles["solo"] = c["prog"][0]
    if c["genre"] == "polka":                                # le frasi di due e quattro battute: I-V7-V7-I
        for role in styles:
            if any(r == role and b % 8 for _n, r, b in sections):
                styles[role] = "liscio_minor_short" if parse_key_now(key)[1] == "minor" and role != "bridge" else "liscio_short"
    if c["genre"] == "rocknroll":
        # il blues di dodici battute solo dove ci sta: le frasi di quattro e otto battute fanno I-IV-I-V e la chiusa I-IV-V-I
        minor_key = parse_key_now(key)[1] == "minor"
        short_prog = "minor_cadence" if minor_key else "rock"
        for role in ("verse", "chorus", "solo", "bridge", "loop"):
            if any(r == role and b % 12 for _n, r, b in sections):
                styles[role] = short_prog
        styles["end"] = styles["end"] if any(r == "end" and b % 12 == 0 for _n, r, b in sections) else (
            "minor_three" if minor_key else "three_chord")

    # quali parti suonano
    active = [p for p in PARTS if p != "progression" and p in c["instruments"]]
    if "comp2" in active and c["density"] < 0.25:
        active.remove("comp2")                              # piu' semplice: un solo accompagnamento
    if "pad" in active and c["density"] < 0.25:
        active.remove("pad")
    if c["melody"] == "nessuna" and "melody" in active:
        active.remove("melody")
    if _MOOD_COLOR.get(c["mood"], {}).get("sparse"):          # l'intimita': meno parti (niente secondo accompagnamento, pad, fiati)
        active = [p for p in active if p not in ("comp2", "pad", "horn")]
    for name in set(c["instruments"].values()):
        make_instrument_available(name)

    # il finale che sfuma: un'ultima frase in cui resta solo l'accompagnamento, piano piano
    if c["ending"] == "sfumato":
        name, role, bars = sections[-1]
        if role == "end" and bars >= 8:
            sections[-1] = (name, role, bars - 4)
        sections.append((tr("Sfumato"), "fade", 4))
        total_bars = sum(b for _n, _r, b in sections)
    intensity["fade"] = "normal"
    styles["fade"] = styles["end"] if staged and c["genre"] == "marcia" and not c["chords"] else c["prog"][1]
    if c["genre"] in _KEYED_GENRES and not staged:              # senza la forma del genere si resta nella tonalita': anche lo sfumato
        styles["fade"] = styles["chorus"]
    if form == "aaba":
        # le A sono tutte la stessa sezione: lo stesso giro (l'ultima con la cadenza finale), non quello del ritornello
        styles["chorus"] = styles["end"] = styles["verse"]
    if form == "binaria":
        styles["end"] = styles["chorus"]                    # le B sono la stessa sezione (l'ultima con la cadenza)
    # lo stacco del genere (3c): una o due battute prima dell'ultimo ritornello (o dell'assolo), solo con almeno due ritornelli
    brk = _GENRE_BREAK.get(c["genre"]) if options.get("breaks", True) not in (False, 0, "0", "no") else None
    if c["genre"] == "reggae" and any(role == "solo" for _n, role, _b in sections):
        brk = None                                           # lo stacco e' il dub
    if staged and c["genre"] in _LATE_BREAK_GENRES:
        brk = None                                           # la marcia ha lo scontro prima del gran finale, l'elettronica la salita
    if brk and not short:
        where, kind, brk_bars = brk
        chorus_at = [i for i, (_n, r, _b) in enumerate(sections) if r == "chorus"]
        at = (chorus_at[-1] if len(chorus_at) >= 2 else None) if where == "before_last_chorus" else \
            next((i for i, (_n, r, _b) in enumerate(sections) if r == "solo"), None)
        if at is not None and at > 0:
            sections.insert(at, (tr("Break"), "break", brk_bars))
            total_bars = sum(b for _n, _r, b in sections)
    intensity["break"] = "full"
    styles["break"] = c["prog"][1]
    # la curva dell'energia (8.6): sale, picco o cala, al posto dell'intensita' ricavata dal nome della sezione
    curve = options.get("energy") if options.get("energy") in ENERGY_CURVES else None
    section_level: Dict[int, str] = {}
    if curve:
        movable = [i for i, (_n, r, _b) in enumerate(sections) if r in ("verse", "chorus", "bridge", "solo", "loop")]
        for i, name in zip(movable, energy_levels(curve, len(movable))):
            section_level[i] = level(name)

    # la modulazione: dall'ultimo ritornello in poi un tono sopra
    mod_from = -1
    if c["modulation"] and not (staged and c["genre"] in ("marcia", "modale", "klezmer", "flamenco", "rumba", *_KEYED_GENRES, *_DANCE_GENRES)):      # la marcia e i balli cambiano gia' tonalita' col Trio
        chorus_idx = [i for i, (_n, r, _b) in enumerate(sections) if r == "chorus"]
        mod_from = chorus_idx[-1] if chorus_idx else -1          # senza un ritornello (aaba, blues) niente modulazione: il salto arriverebbe secco
    last = len(sections) - 1
    fading = c["ending"] == "sfumato"
    harmony: Dict[Tuple, dict] = {}                          # accordi, accompagnamenti, basso, melodia: uguali nelle ripetizioni
    drum_texts: Dict[Tuple, str] = {}                        # la batteria: in un loop cambia a ogni giro (i fill)
    section_filled: Dict[int, bool] = {}                     # le sezioni che finiscono con un fill (quella dopo entra col crash)
    boxes: List[str] = []
    patterns: Dict[str, str] = {}                            # i pattern del testo compatto (core.compact_text), uno per battuta ripetuta
    raw_patterns: Dict[str, str] = {}                        # gli stessi, come li ha scritti il generatore (prima del micro-tempo)
    human = _float(options.get("human"), 1.0)                # «Umano» (8.3): 0 = griglia esatta, 1 = il micro-tempo dello stile
    compact_on = options.get("compact", True) not in (False, 0, "0", "no")
    out_sections: List[dict] = []
    swing = swing_word(c["genre"], bpm, options.get("swing"))
    if c.get("straight") and options.get("swing") in (None, ""):
        swing = ""                                          # l'hip hop della old school: la drum machine dritta
    delta = _MOOD_COLOR.get(c["mood"], {}).get("swing", 0)
    if swing and delta and options.get("swing") in (None, ""):
        word, _eq, value = swing.partition("=")
        swing = f"{word}={max(52, min(72, int(value) + delta))}"                 # l'atmosfera tira o rilassa lo swing del genere
    start_bar = 0
    chords_track = "Piano"
    # sviluppo del tema (8.2, 8.4): con piu' ritornelli nella stessa tonalita' e un finale dopo, la melodia del ritornello si scrive
    # una volta in un pattern e l'ultimo ritornello la riprende un'ottava sopra (il culmine del brano), se lo strumento ci arriva
    chorus_ids = [i for i, (_n, r, _b) in enumerate(sections) if r == "chorus"]
    develop = (options.get("development", True) not in (False, 0, "0", "no") and "melody" in active and len(chorus_ids) >= 2
               and mod_from < 0 and c["genre"] not in _KEYED_GENRES and chorus_ids[-1] < last and any(r == "end" for _n, r, _b in sections[chorus_ids[-1] + 1:]))
    dev_pattern = ""
    harm_body = ""
    # la melodia anche nella strofa (3a): non nei brani brevissimi (una o due sezioni), dove la strofa e' l'attesa del ritornello
    verse_melody = options.get("verse_melody", True) not in (False, 0, "0", "no") and not short and len(sections) >= 3
    # la seconda voce: su richiesta il tema in terze nell'ultimo ritornello; senza richiesta, quella del genere (terze o seste
    # parallele sotto la melodia, 2c) in ogni ritornello. second_voice=False la toglie
    asked = options.get("second_voice")
    auto_voice = (_GENRE_SECOND_VOICE.get(c["genre"]) or (_MOOD_COLOR.get(c["mood"], {}).get("voice") if c["genre"] not in _NO_TONE_GENRES else None)) \
        if asked in (None, "") else None
    if c["genre"] in _SOLO_GENRES:
        auto_voice = None                                   # lo strumento solo e la classica: niente seconda voce aggiunta
    if develop and "melody" in c["instruments"] and (asked in (True, 1, "1", "si") or auto_voice):
        taken = {c["instruments"][p] for p in active if p in c["instruments"]}
        harm = _GENRE_HARM.get(c["genre"]) if _GENRE_HARM.get(c["genre"]) not in taken else None
        if c["genre"] in _CHART_GENRES and _CHART_SECTION.get(c["instruments"]["melody"]) not in taken | {None}:
            harm = _CHART_SECTION[c["instruments"]["melody"]]     # la sezione dei sassofoni sotto lo strumento del tema
        if c["genre"] == "polka" and harm is None and "Accordion" not in taken:
            harm = "Accordion"                               # la fisarmonica c'e' sempre: se canta il clarinetto, gli fa la voce
        harm = harm or _HARM_FOR.get(c["instruments"]["melody"], "Flute")
        if c["genre"] == "metal" and "Guitar" in c["instruments"]["melody"]:
            harm, taken = c["instruments"]["melody"], set()  # le due chitarre soliste: lo stesso strumento, un'altra traccia
            c["track_names"] = {**(c.get("track_names") or {}), "harm": _track_label("guitar2")}
        if harm in taken:                                     # due parti non possono avere lo stesso strumento (il nome della traccia)
            harm = next((h for h in ("Flute", "Clarinet", "Oboe", "Violin", "Alto_Sax") if h not in taken), harm)
        c["instruments"]["harm"] = harm
        active.append("harm")
        from core.instruments import make_instrument_available as _available
        _available(c["instruments"]["harm"])
        if c["genre"] in _CHART_GENRES and "Baritone_Sax" not in taken | {harm}:
            c["instruments"]["bari"] = "Baritone_Sax"         # la sezione a cinque: il baritono sotto le voci strette
            active.append("bari")
            _available("Baritone_Sax")
    if c["genre"] == "sinfonica" and c["instruments"].get("pad") == "Timpani":      # i fiati dell'orchestra (core.sinfonica), non scelti a mano
        from .sinfonica import seats
        for part, name in seats({c["instruments"][p] for p in active}).items():
            if not (_MOOD_COLOR.get(c["mood"], {}).get("sparse") and part == "trumpet"):
                c["instruments"][part] = name
                active.append(part)
                make_instrument_available(name)
    song_seeds = c["seeds"]
    verse_mean = None                                       # l'altezza media della melodia della strofa
    for idx, (sname, role, bars) in enumerate(sections):
        skey = _shift_key(key, 2) if 0 <= mod_from <= idx else key
        if c["genre"] == "polka" and role == "bridge" and not c["chords"]:
            skey = _trio_key(key)
        if staged and c["genre"] == "marcia" and not c["chords"] and any(
                r == "bridge" and not any(later == "verse" for _m, later, _c in sections[i:idx + 1])
                for i, (_n, r, _b) in enumerate(sections[:idx + 1])):
            skey = _trio_key(key)                             # dal Trio alla fine (o al da capo): una quarta sopra, come nelle marce da banda
        if staged and c["genre"] in _DANCE_GENRES and not c["chords"] and role == "bridge":
            skey = _trio_key(key)                             # solo il Trio: poi si torna a casa
        if c["genre"] == "fusion" and role == "solo" and idx and sections[idx - 1][1] == "solo" and not c["chords"]:
            skey = _shift_key(key, 3)                         # il secondo giro dell'assolo: una terza minore sopra
        if staged and c["genre"] == "modale" and not c["chords"] and (role == "bridge" or role == "solo" and sum(r == "solo" for _n, r, _b in sections[:idx]) % 4 == 2):
            from .modale import away                          # lo stesso modo, in un altro posto
            skey = _shift_key(key, away(song_seeds["progression"]))
        if staged and c["genre"] in _KEYED_GENRES and not c["chords"]:
            from . import concerto, gospel, napoletana, notturno, quartetto, ragtime, reel, sinfonica, tango
            skey = _in_mode(key, *{"concerto": concerto, "notturno": notturno, "quartetto": quartetto, "reel": reel, "tango": tango, "napoletana": napoletana, "ragtime": ragtime, "gospel": gospel}.get(c["genre"], sinfonica).journey([(n, "chorus" if r == "fade" else r, b) for n, r, b in sections], idx, key.endswith("m")))
        if c["genre"] == "chitarrasola" and role == "bridge" and not c["chords"]:
            skey = _other_light(skey)                         # il ponte di un brano in minore passa in maggiore sulla stessa tonica
        closing = idx == last and not fading or (fading and role == "end")
        base = header(skey)
        sidx = 0 if form == "loop" else idx                  # in un loop l'armonia e' sempre la stessa
        if form in ("aaba", "binaria") or c["genre"] in ("polka", "bossa") and form != "loop":        # l'AABA, la binaria: ogni A (ogni B) e' la prima (stessi accordi e tema)
            sidx = next(i for i, (n, _r, _b) in enumerate(sections) if n == sname)
        seed_of = lambda part, offset=0: (c["seeds"][part] * 1000 + sidx * 17 + offset) % (2 ** 31)
        lvl = section_level.get(idx, intensity[role])
        # il ponte di un'atmosfera quieta, sul pedale (8.5): il basso tiene la tonica sotto gli accordi che cambiano
        pedal_bridge = role == "bridge" and c["genre"] != "polka" and MOODS_DATA[c["mood"]][4] <= 2
        pedal_verse = role in ("verse", "intro") and _MOOD_COLOR.get(c["mood"], {}).get("pedal_verse")      # la tesa: la tonica tenuta sotto la strofa
        pedal_ok = not (c["parts"].get("bass") or {}).get("style") and c["styles"]["bass"] not in ("walking", "blues", "shuffle", "boogie",
                                                                                                    "riff8")
        # il pedale (8.5): il basso tiene la tonica sotto gli accordi che cambiano. Una nota lunga per battuta; solo il basso a
        # ottavi del rock tiene il suo disegno, ma sempre sulla tonica
        bass_style = "pedal" if (pedal_bridge or (pedal_verse and c["styles"]["bass"] != "eighths")) and pedal_ok else c["styles"]["bass"]
        tonic_bass = bool((pedal_bridge or pedal_verse) and pedal_ok)
        # l'assolo della big band e del jazz gira sugli accordi del tema: quelli dell'A e del B
        # (ogni giro dell'assolo e' nuovo: le altre parti e la melodia hanno i semi della sezione, non quelli del tema)
        h_role, h_sidx = role, sidx
        solo_turn = None
        if role == "solo" and form == "aaba":
            h_name = sname.split()[-1]
            h_role = next((r for n, r, _b in sections if n == h_name), "bridge" if h_name == tr("B") else "chorus")
            h_sidx = next((i for i, (n, _r, _b) in enumerate(sections) if n == h_name), sidx)
            solo_turn = idx
            sidx = idx
            seed_of = lambda part, offset=0: (c["seeds"][part] * 1000 + sidx * 17 + offset) % (2 ** 31)
        c["_turn"] = sum(1 for s in out_sections if s["role"] == "verse") if c["genre"] in _SAME_THEME_GENRES and role == "verse" else (
            sum(1 for s in out_sections if s["role"] == "solo") if c["genre"] in (*_SOLO_CHORUS_GENRES, "blues", "fusion", "modale", "bluesacustico", "rurale", "folk") and role == "solo" else
            # la polka: la ripresa della strofa e l'ultimo ritornello, fioriti
            int(any(s["role"] == role for s in out_sections) and (role == "verse" or role == "chorus" and idx == chorus_ids[-1]))
            if c["genre"] == "polka" else
            # la marcia: l'ultimo Trio e' il gran finale
            int(idx == max(i for i, (_n, r, _b) in enumerate(sections) if r == "bridge")) if staged and c["genre"] == "marcia" and role == "bridge" else
            sum(1 for s in out_sections if s["role"] == role) if staged and c["genre"] in _DANCE_GENRES else
            # la seconda parte della marcia, il secondo tema e il drop: la ripresa e' piu' ricca
            min(1, sum(1 for s in out_sections if s["role"] == "chorus")) if staged and role == "chorus" and c["genre"] != "afro68" else
            # questi gruppi cambiano qualcosa a ogni volta: la figura della chitarra, la risposta dei fiati, la rullata
            sum(1 for s in out_sections if s["role"] == role) if c["genre"] in _GROWING_GENRES and role in ("verse", "chorus") else
            sum(1 for s in out_sections if s["name"] == sname) if c["genre"] in _LAP_GENRES and role not in ("break", "fade") else
            int(len(chorus_ids) > 1 and idx == chorus_ids[-1]) if c["genre"] == "chitarrasola" and role == "chorus" else 0)
        c["seeds"] = song_seeds
        if long and role == "solo" and not c["_turn"]:       # un brano lungo ha piu' assoli: ognuno e' nuovo
            c["_turn"] = sum(1 for s in out_sections if s["role"] == "solo")
            c["seeds"] = {**song_seeds, "melody": (song_seeds["melody"] + 7919 * c["_turn"]) % 2 ** 31}
        c["_again"] = idx > 0 and sections[idx - 1][0] == sname      # il jazz: la seconda A di fila ribadisce il tema
        c["_lap"] = idx if form == "loop" else 0             # in un loop solo la batteria cambia da un giro all'altro
        # il blues: l'ultimo giro si ferma all'undicesima battuta (non se sfuma)
        c["_stop"] = c["genre"] == "blues" and closing and c["ending"] != "sfumato" and bars == 12
        c["_before_growth"] = c["genre"] == "sinfonica" and role != "bridge" and idx < last and sections[idx + 1][1] == "bridge"
        cache = ("loop" if form == "loop" else sname, role, bars, skey, closing, lvl, bass_style, tonic_bass, solo_turn, c["_turn"])
        if cache not in harmony:
            bodies, verse_mean = _section_bodies(c, options, form, key, bars, role, beats_per_bar, bar_beats, active, styles, variability, verse_melody,
                                                 auto_voice, chords_track, parse_key_now, base, skey, closing, lvl, bass_style, tonic_bass, h_role,
                                                 h_sidx, seed_of, solo_turn, verse_mean)
            harmony[cache] = bodies
        bodies = dict(harmony[cache])
        _section_drums(c, active, bars, beats_per_bar, role, form, idx, last, sections, section_filled, drum_texts, cache, base, closing, lvl,
                       variability, bodies)
        if bodies.get("_hits") and bodies.get("drums"):
            from .bigband import add_kicks
            bodies["drums"] = add_kicks(bodies["drums"], bodies["_hits"])        # la cassa sotto i colpi degli ottoni
        if c["genre"] == "rocknroll" and bodies.get("_chords") and role != "break":
            from .chord_symbols import chords_as_symbols
            from .instruments import get_instrument
            from .rocknroll_gruppo import band as boppers        # il boogie, la chitarra a due corde, il pianoforte a martello
            made = boppers(c, bodies, bodies["_chords"], role, sorted(bodies["_scale"]), parse_key_now(skey)[0], bars * bar_beats, lvl, c["_turn"],
                           len(chorus_ids) > 1 and idx == chorus_ids[-1], closing and idx == last and not c["loop"] and c["ending"] != "sfumato")
            if made.get("comp") and options.get("symbols", True) not in (False, 0, "0", "no"):
                made["comp"] = chords_as_symbols(made["comp"], get_instrument(c["instruments"]["comp"]))
            bodies.update({part: _fold_into_range(text, c["instruments"]["bass"]) if part == "bass" else text
                           for part, text in made.items() if part in active and text})
        if c["genre"] in ("rocknroll", "blues", "ska") and bodies.get("bass") and bodies.get("_chords") and role != "break" and not (c["parts"].get("bass") or {}).get("style"):
            from .ska import steady_bass                     # il passo del basso che farebbe un tritono tenuto sotto il canto
            bodies["bass"] = steady_bass(bodies["bass"], bodies.get("melody"), bodies["_chords"], total=bars * bar_beats)
        if c["genre"] == "rocknroll" and role == "verse" and bars == 12 and any(s["role"] == "verse" for s in out_sections):
            from .rocknroll import stop_time                 # dalla seconda strofa: la band batte solo il primo tempo, la voce scoperta
            bodies.update({part: stop_time(bodies[part], drums=part == "drums") for part in ("drums", "bass", "comp", "comp2")
                           if bodies.get(part)})
        if c["genre"] == "ska" and "horn" in active and bodies.get("_chords") and role != "break":
            from .ska import horns                               # i fiati dello ska: il riff, le risposte, il canto del ponte
            made = None if (c["parts"].get("horn") or {}).get("style") else horns(
                role, bodies.get("melody"), bodies["_chords"], sorted(bodies["_scale"]), parse_key_now(skey)[0], bars * bar_beats, bar_beats,
                _ska_seed(c), c["seeds"]["horn"], c["_turn"], bool(chorus_ids) and idx == chorus_ids[-1])
            if made:
                bodies["horn"] = made
        if c["genre"] == "newwave" and bodies.get("_chords") and role != "break":
            from .newwave import band as machine                 # il riff di synth, il basso a crome, la drum machine, il colpo finale
            stop = 0.0 if not closing or c["loop"] or idx != last or c["ending"] == "sfumato" else 1.0 if c["ending"] == "cadenza" else 4.0
            made = machine(c, bodies, bodies["_chords"], role, sorted(bodies["_scale"]), parse_key_now(skey)[0], bars * bar_beats, lvl,
                           len(chorus_ids) > 1 and idx == chorus_ids[-1],
                           idx < last and sections[idx + 1][1] not in ("break", "fade"), idx > 0 and role not in ("solo", "fade"), stop)
            for part in active:
                if made.get(part):
                    bodies[part] = made[part]
                elif part in made:
                    bodies.pop(part, None)                       # una parte che tace: niente box vuoto
        if c["genre"] == "psichedelico" and bodies.get("_chords") and role != "break":
            from .psichedelia import band as trip                # il riff, il bordone, l'organo, la batteria che cresce
            made = trip(c, bodies, bodies["_chords"], role, sorted(bodies["_scale"]), parse_key_now(skey)[0], bars * bar_beats, lvl, c["_turn"],
                        bool(chorus_ids) and len(chorus_ids) > 1 and idx == chorus_ids[-1],
                        idx < last and sections[idx + 1][1] not in ("break", "fade"), idx > 0 and role not in ("solo", "fade"))
            bodies.update({part: text for part, text in made.items() if part in active and text})
        if c["genre"] == "grunge" and bodies.get("_chords") and role != "break":
            from .grunge import band as power                    # il riff e il suo raddoppio, il basso, la rullata, l'accordo finale
            made = power(c, bodies, bodies["_chords"], role, sorted(bodies["_scale"]), parse_key_now(skey)[0], bars * bar_beats, lvl, c["_turn"],
                         len(chorus_ids) > 1 and idx == chorus_ids[-1],
                         idx < last and sections[idx + 1][1] not in ("break", "fade"),
                         closing and idx == last and not c["loop"] and c["ending"] != "sfumato")
            for part, text in made.items():
                if text and part in active:
                    bodies[part] = _fold_into_range(text, c["instruments"]["bass"]) if part == "bass" else text
                else:
                    bodies.pop(part, None)
        if c["genre"] in ("rock", "soul", "fusion", "reggae", "hiphop", "punk", "disco", "funk", "ballata68", "samba", "country", "pop", "ballata", *_LAP_GENRES, *_STAGED_GENRES) and bodies.get("_chords") and (role != "break" or c["genre"] == "fusion"):
            # il rock: il riff, l'inno o la ballata che cresce; il soul: i fiati che rispondono alla voce, il basso che canta
            from .rock import band as rockers
            from .soul import band as soulful
            from .fusion import band as electric              # la fusion: il basso a incastro, gli stacchi all'unisono
            from .reggae import band as riddim                # il reggae: il giro di basso, il levare, il dub
            from .hiphop import band as beat                  # l'hip hop: il campione, il basso sulla cassa, i vuoti
            from .marcia import band as street                # la marcia: la tuba e il levare, il controcanto, il tamburo
            from .orchestrale import band as orchestra        # l'orchestrale: le famiglie che si parlano, i timpani
            from .elettronica import band as club             # l'elettronica: la salita e il drop
            from .danze import band as dancers                # la mazurka e la tarantella: il controcanto, il tamburello
            from .afro import band as village                 # l'etnico 6/8: la campana, la chiamata e la risposta
            from .lofi import band as room                    # il lo-fi: gli accordi pigri, la batteria molle
            from .punk import band as garage                  # il punk: chitarra e basso insieme, gli stop
            from .disco import band as dancefloor             # la disco: il basso a ottave, gli archi che corrono
            from .funk import band as groove                  # il funk: il riff del basso e gli spazi che lascia
            from .ballata68 import band as lullaby            # la ballata in 6/8: il gruppo che entra un poco alla volta
            from .samba import band as street_drums           # il samba: il tamburo grave sul due, le chitarre a sedicesimi
            from .country import band as barn                 # il country: il boom-chick, il treno, il banjo
            from .pop import band as studio                   # il pop: il gancio strumentale, il ritornello che si apre
            from .ballata import band as evening              # la ballata: il gruppo che cresce
            from .swing import band as dance_band             # lo swing e la big band: il basso che cammina, la chitarra in quattro
            from .bossa_gruppo import band as beach           # la bossa: il pollice e le dita della chitarra
            from .minuetto import band as chamber             # il minuetto: il basso che conversa, il clavicembalo
            from .valzer import band as ballroom              # il valzer: il controcanto, la chitarra che arpeggia
            from .pianosolo import band as recital            # il pianoforte solo: le due mani
            from .corale import band as choir                 # il corale: quattro voci, un accordo per tempo
            from .modale import band as quartet               # il jazz modale: le quarte, l'ostinato
            from .blues_acustico import band as porch         # il folk rurale: il pollice, le dita, il piede
            from .blues_delta import band as juke             # il blues acustico: la mano, le risposte, il piede che cambia
            from .folk import band as troubadours             # il folk d'autore: la chitarra a pizzico, l'armonica che risponde
            from .quartetto import band as strings            # il quartetto: le quattro voci che si passano il tema
            from .concerto import band as ripieno             # il concerto: il tutti, il solista, il basso continuo
            from .reel import band as session                 # il reel: la chitarra, il tamburo a cornice
            from .tango import band as orquesta               # il tango: il marcato, la sincope, i due colpi
            from .napoletana import band as serenade          # la canzone napoletana: la chitarra e il mandolino
            from .ragtime import band as parlour              # il ragtime: la sinistra che marcia
            from .klezmer import band as kapelye              # il klezmer: il tamburo del bulgar, il levare
            from .gospel import band as congregation          # il gospel: il coro che risponde, le mani
            from .flamenco import band as tablao, rumba_band  # il flamenco e la rumba: il ventaglio, le mani
            from .salsa import band as orquesta_salsa         # la salsa: la clave, il montuno, gli ottoni
            from .notturno import band as nocturne            # il notturno: la sinistra aperta
            from .sinfonica import band as symphony           # la sinfonica: il piano e il forte, i corni e i timpani
            from .preludio import band as figure              # il preludio: una figura sola, la linea in alto, il pedale
            made = {"rock": rockers, "soul": soulful, "fusion": electric, "reggae": riddim, "hiphop": beat,
                    "marcia": street, "orchestrale": orchestra, "elettronica": club, "mazurka": dancers, "tarantella": dancers, "afro68": village, "lofi": room,
                    "punk": garage, "disco": dancefloor, "funk": groove, "ballata68": lullaby,
                    "samba": street_drums, "country": barn, "pop": studio, "ballata": evening, "swing": dance_band, "bigband": dance_band, "bossa": beach, "minuetto": chamber,
                    "jazz": dance_band, "valzer": ballroom, "pianosolo": recital, "preludio": figure, "corale": choir,
                    "modale": quartet, "bluesacustico": juke, "rurale": porch, "folk": troubadours, "sinfonica": symphony,
                    "quartetto": strings, "concerto": ripieno, "notturno": nocturne, "reel": session, "tango": orquesta, "napoletana": serenade,
                    "ragtime": parlour, "klezmer": kapelye, "gospel": congregation, "flamenco": tablao, "rumba": rumba_band, "salsa": orquesta_salsa}[c["genre"]](c, bodies, bodies["_chords"], role, sorted(bodies["_scale"]), parse_key_now(skey)[0], bars * bar_beats, lvl, c["_turn"],
                len(chorus_ids) > 1 and idx == chorus_ids[-1],
                idx < last and sections[idx + 1][1] not in ("break", "fade"), idx > 0 and role not in ("solo", "fade"),
                closing and idx == last and not c["loop"] and c["ending"] != "sfumato",
                any(s["role"] == "chorus" for s in out_sections))
            if c["genre"] in ("samba", "country", "pop", "ballata", *_LAP_GENRES) and options.get("symbols", True) not in (False, 0, "0", "no"):
                from .chord_symbols import chords_as_symbols     # le sigle dove suonano le stesse note: il testo si legge meglio
                from .instruments import get_instrument
                made = {part: chords_as_symbols(text, get_instrument(c["instruments"][part])) if text and part not in ("drums", "bass") else text
                        for part, text in made.items()}
            if closing and idx == last and not c["loop"] and c["ending"] != "sfumato" and c["genre"] in (*_LAP_GENRES, "country") and c["genre"] in _FINAL_CHORD and made.get("comp"):
                made = {**made, "comp": _color_last_voicing(made["comp"], skey, _FINAL_CHORD[c["genre"]])}
            for part, text in made.items():
                if text and part in active:
                    bodies[part] = _fold_into_range(text, c["instruments"]["bass"]) if part == "bass" else text
                else:
                    bodies.pop(part, None)
            if c["genre"] in ("swing", "bigband", "bossa", "jazz", "samba", "modale"):      # nessuno a un semitono dal tema, niente tritoni fermi col basso
                from .riprese import clear_text, sounding
                from .ska import steady_bass
                reeds = sounding({p: bodies[p] for p in ("harm", "bari") if p in active and bodies.get(p)}, c["instruments"]) if c["genre"] in _CHART_GENRES else []
                for part in [p for p in ("comp", "comp2", "horn", "pad", "harm") if bodies.get(p) and not (c["parts"].get(p) or {}).get("style")]:
                    bodies[part] = clear_text(bodies[part], bodies.get("melody"), c["instruments"][part], bars * bar_beats, () if part == "harm" else reeds)
                if bodies.get("bass") and not (c["parts"].get("bass") or {}).get("style"):
                    bodies["bass"] = steady_bass(bodies["bass"], bodies.get("melody"), bodies["_chords"], reeds, bars * bar_beats)
        if c["genre"] == "balcanico78" and bodies.get("_chords") and role != "break":
            from .balcanico import band as brass_band            # la banda balcanica: tutti sul 3+2+2, gli ottoni che rispondono
            made = brass_band(c, bodies, bodies["_chords"], role, sorted(bodies["_scale"]), parse_key_now(skey)[0], bars * bar_beats, lvl, c["_turn"],
                              len(chorus_ids) > 1 and idx == chorus_ids[-1],
                              closing and idx == last and not c["loop"] and c["ending"] == "cadenza")
            for part, text in made.items():
                if text and part in active:
                    bodies[part] = _fold_into_range(text, c["instruments"]["bass"]) if part == "bass" else text
                else:
                    bodies.pop(part, None)
        if c["genre"] == "chitarrasola" and bodies.get("_chords"):
            from .chitarra import band as guitar                 # la chitarra sola: il pollice, le dita, il tema a note doppie
            bodies.update({part: text for part, text in guitar(
                c, bodies, bodies["_chords"], role, sorted(bodies["_scale"]), parse_key_now(skey)[0], bars * bar_beats, lvl, c["_turn"],
                c["ending"] if closing and idx == last and not c["loop"] and c["ending"] != "sfumato" else "").items() if part in active and text})
        if c["genre"] == "chacha" and bodies.get("_chords") and role not in ("break", "fade"):
            from .chacha import band as son                      # il montuno, i fiati, i tre colpi finali
            made = son(c, bodies, bodies["_chords"], role, sorted(bodies["_scale"]), parse_key_now(skey)[0], bars * bar_beats, bar_beats, lvl,
                       _ska_seed(c), closing and c["ending"] == "cadenza" and idx == last and not c["loop"], c["_turn"],
                       bool(chorus_ids) and idx == chorus_ids[-1])
            from .riprese import clear_text
            made.update({part: clear_text(made[part], bodies.get("melody"), c["instruments"][part], bars * bar_beats)
                         for part in ("comp", "comp2") if made.get(part) and part in active})
            bodies.update({part: text for part, text in made.items() if part in active and text})
            if made.get("horn") == "":
                bodies.pop("horn", None)                         # i fiati tacciono: niente box vuoto
        if c["genre"] == "polka" and closing and c["ending"] == "cadenza" and idx == last:
            from .polka import snap_ending                       # la chiusa a tempo, tutti insieme: «ta-ta»
            bodies.update({part: snap_ending(bodies[part], part) for part in ("comp", "bass", "drums") if bodies.get(part)})
        if c["genre"] == "blues" and bodies.get("_chords") and role != "break":
            from .blues import band                              # le risposte, il turnaround, lo stop
            bodies.update(band(c, bodies, bodies["_chords"], role, sorted(bodies["_scale"]), parse_key_now(skey)[0],
                               closing and c["ending"] != "sfumato", seed_of("comp"), bars))
        if c["genre"] == "blues" and c["meter"] == "4/4":
            from .blues import solo_pickup
            if role == "break" and "melody" in active and "melody" not in bodies and idx < last and sections[idx + 1][1] == "solo":
                from .instruments import get_instrument
                voice = get_instrument(c["instruments"]["melody"])
                bodies["melody"] = solo_pickup(parse_key_now(skey)[0], bars, bar_beats, voice.range_low,
                                               min(voice.range_high, _COMFORT_HIGH.get(c["instruments"]["melody"]) or 127), c["seeds"]["melody"])
        if c["genre"] == "metal" and bodies.get("_chords") and role != "break":            # il metal: riff, basso e batteria scritti insieme
            from .metal import rhythm_section
            made = rhythm_section(c, bodies["_chords"], bars, role, bodies["_scale"], parse_key_now(skey), closing and c["ending"] != "sfumato",
                                  idx < last and sections[idx + 1][1] not in ("break", "fade"), c["_turn"],
                                  len(chorus_ids) > 1 and idx == chorus_ids[-1])
            if role in ("chorus", "end") and made.get("comp"):    # nel ritornello la ritmica lascia libero il tema; i riff restano aspri
                from .riprese import clear_text
                made["comp"] = clear_text(made["comp"], bodies.get("melody"), c["instruments"]["comp"], bars * bar_beats)
            elif bodies.get("melody") and made.get("comp"):       # nella strofa e nell'assolo e' il tema che ascolta il riff
                from .metal import fit_theme
                bodies["melody"] = fit_theme(bodies["melody"], made["comp"], bodies["_scale"])
            bodies.update({part: text for part, text in made.items() if bodies.get(part)})
        if c["genre"] in _CHART_GENRES and bodies.get("comp") and bodies.get("_chords") and c["instruments"].get("comp") == "Jazz_Guitar" \
                and not (c["parts"].get("comp") or {}).get("style") and role != "intro":
            from .bigband import freddie_green               # la chitarra alla Freddie Green: terza e settima a quarti, nel grave
            from .riprese import clear_text
            green = freddie_green(bodies["_chords"], bars * bar_beats, bar_beats)
            if green:                                        # e lontana un semitono dal tema (scende d'ottava o tace)
                from .riprese import sounding
                reeds = sounding({p: bodies[p] for p in ("harm", "bari") if p in active and bodies.get(p)}, c["instruments"])
                bodies["comp"] = clear_text(green, bodies.get("melody"), c["instruments"]["comp"], bars * bar_beats, reeds)
        if c["genre"] in _CHART_GENRES and closing and idx == last and role == "end" and c["ending"] == "cadenza" and not c["loop"]:
            # il finale alla Basie: tre tempi di silenzio con le tre note acute del pianoforte, poi il colpo di tutta la band
            from .bigband import basie_ending
            tonic, mode = parse_key_now(skey)
            for part in active:
                if bodies.get(part):
                    bodies[part] = basie_ending(bodies[part], bars * bar_beats, bar_beats, tonic, mode,
                                                plinks=c["instruments"].get(part) == "Piano")
        if c["genre"] in _DODGING_BASS_GENRES and role != "break" and bodies.get("bass") and bodies.get("_harmony") and not (c["parts"].get("bass") or {}).get("style"):
            from .ska import steady_bass
            bodies["bass"] = steady_bass(bodies["bass"], bodies.get("melody"), bodies["_harmony"], total=bars * bar_beats)
        if c["genre"] in ("psichedelico", "rock") and role != "break" and bodies.get("melody"):
            from .bigband import _melody_notes                   # l'organo lascia passare il canto, anche nell'ultimo ritornello all'ottava sopra
            from .riprese import clear_text
            high = [(t, d, n + 12, v) for t, d, n, v in _melody_notes(bodies["melody"]) or []] if chorus_ids and idx == chorus_ids[-1] else []
            for part in [p for p in ("comp", "comp2", "pad") if p in active and bodies.get(p) and "Guitar" not in c["instruments"][p]
                         and not (c["parts"].get(p) or {}).get("style")]:
                bodies[part] = clear_text(bodies[part], bodies["melody"], c["instruments"][part], bars * bar_beats, high)
        if any(c["variants"][1:3]):                          # l'altra figura e l'altra batteria (core.varianti)
            ends = closing and idx == last and not c["loop"]
            bodies.update(varianti.groove(c, bodies, active, role, bars, bar_beats, ends))
            bodies["drums"] = varianti.drums(c, bodies.get("drums"), role, bars, bar_beats, ends)
            if not bodies["drums"]:
                bodies.pop("drums")
        if c["genre"] == "blues" and c["meter"] == "4/4" and role not in ("break", "fade") and bodies.get("bass") and bodies.get("_chords") \
                and not (c["parts"].get("bass") or {}).get("style"):
            from .blues import on_the_one                    # nessuna battuta comincia senza il basso (lo stop finale resta)
            bodies["bass"] = on_the_one(bodies["bass"], bodies["_chords"], bars, bars - 2 if closing else bars)
        if "harm" in active and c["genre"] not in _CHART_GENRES:
            from .riprese import clear_voice                     # la seconda voce non sta a un semitono da chi suona con lei
            for voice in [v for v in ("_voice", "harm") if bodies.get(v)]:
                bodies[voice] = clear_voice(
                    bodies[voice], bodies.get("melody"), {p: bodies[p] for p in active if bodies.get(p) and p not in ("drums", "melody", "harm")},
                    c["instruments"], bodies.get("_chords") or bodies.get("_harmony") or (),
                    bodies.get("_scale") or _melody_scale(c["genre"], *parse_key_now(skey)), bars * bar_beats,
                    lifted=bool(chorus_ids) and idx == chorus_ids[-1], blue=c["genre"] in TRITONE_GENRES)
        sec_start = start_bar * beats_per_bar
        for part in active:
            if part not in bodies:
                continue
            dev_pattern, harm_body = _write_part(c, active, auto_voice, bar_beats, bars, beats_per_bar, boxes, bpm, chorus_ids, compact_on, develop,
                                                 fading, human, patterns, raw_patterns, role, swing, bass_style, bodies, closing, idx, part,
                                                 sec_start, skey, sname, dev_pattern, harm_body)
        if c["genre"] == "polka" and "harm" in active and bodies.get("_voice") and (role in ("bridge", "end") or role == "chorus" and c["_turn"]):
            # il trio, l'ultimo ritornello fiorito e il finale: la seconda voce scritta per esteso
            boxes.append(E._box_header(part_track(c, "harm"), sname, sec_start) + "\n" + E._indent(bodies["_voice"]))
            harm_body = ""
        if c["genre"] in ("marcia", "mazurka") and "harm" in active and role == "bridge" and bodies.get("_voice"):
            boxes.append(E._box_header(part_track(c, "harm"), sname, sec_start) + "\n" + E._indent(bodies["_voice"]))
        # (la big band ha la sua sezione dei sassofoni, scritta come le altre parti: bodies["harm"])
        if harm_body and "harm" in active and c["genre"] not in _CHART_GENRES and (idx == chorus_ids[-1]
                                                                                   or (auto_voice and role == "chorus")):
            boxes.append(E._box_header(part_track(c, "harm"), sname, sec_start) + "\n" + E._indent((swing + " " if swing else "") + harm_body))
        out_sections.append({"name": sname, "role": role, "bars": bars, "start_bar": start_bar, "key": skey})
        start_bar += bars

    return _song_result(c, options, key, bpm, meter, header, active, patterns, boxes, out_sections, total_bars, target, form,
                       beats_per_bar)


def _bass_notes(body: Optional[str]) -> List[Tuple[float, float, int]]:
    """(inizio, fine, nota MIDI) delle note del basso gia' generato della sezione: la melodia evita il tritono con quella che
    suona davvero (il basso che cammina passa su note che l'accordo non dice, la sesta del boogie)."""
    if not body:
        return []
    from core.chords import pitch_to_midi
    from core.notation import parse_track_text
    try:
        events = parse_track_text(body, {})
    except Exception:
        return []
    return [(float(e.start), float(e.start + e.duration), pitch_to_midi(e.letter, e.octave))
            for e in events if e.kind == "note" and e.letter]


def part_track(c: dict, part: str) -> str:
    """Il nome della traccia di una parte: lo strumento (intestazione breve, «Bass:»), o il nome che il genere le da' quando due
    parti suonano lo stesso strumento (le due mani del pianoforte solo: «Traccia ManoDestra [Piano]:»)."""
    return (c.get("track_names") or {}).get(part) or c["instruments"][part]


def _float(value, default: float) -> float:
    try:
        return max(0.0, min(1.0, float(value)))
    except (TypeError, ValueError):
        return default


def _second_voice(body: str, chords, scale: set, kind: str, low: int, high: int, total: float,
                  held_on_chord: bool = False, apart: bool = False) -> Optional[str]:
    """La seconda voce sotto la melodia, costruita sugli accordi: per ogni nota la nota dell'accordo una terza (o una sesta) sotto;
    se l'accordo non ce l'ha, la nota della scala a quella distanza che non sta a un semitono da una nota dell'accordo; altrimenti la
    nota dell'accordo piu' vicina sotto. Con 'held_on_chord' le note di un beat o piu' stanno sempre sull'accordo; con 'apart' mai a una seconda dal tema. Gli abbellimenti non si raddoppiano, un bend si armonizza sulla nota d'arrivo. Il testo e'
    sulla griglia dei sedicesimi; None se la melodia non ci sta (terzine): allora resta la voce per gradi della scala."""
    from core.notation import parse_track_text
    from .melody_generate import _chord_pcs
    from .rhythm_generate import _note_token, pitch_to_midi
    try:
        events = parse_track_text(body, {}, default_octave=4)
    except Exception:
        return None
    want = (3, 4) if kind == "thirds" else (8, 9)
    center = sum(want) / 2.0

    def chord_at(t):
        current = chords[0]
        for span in chords:
            if span.start_beat <= t + 1e-6:
                current = span
        return current

    def pick(m, span, held=False):
        chord = set(_chord_pcs(span))
        for d in want:
            if (m - d) % 12 in chord:
                return m - d
        for d in () if held else want:
            p = m - d
            if p % 12 in scale and not any((p - c) % 12 in (1, 11) for c in chord):
                return p
        near = [m - d for d in range(3 if apart else 2, 10) if (m - d) % 12 in chord]
        return min(near, key=lambda p: abs((m - p) - center)) if near else None

    tokens, cursor = [], 0.0
    for ev in events:
        if ev.kind not in ("note", "slide", "rest"):
            return None
        if ev.kind == "rest" or getattr(ev, "grace", None) or ev.duration <= 0:
            continue
        units, at = ev.duration * 4, ev.start * 4
        if abs(units - round(units)) > 1e-6 or abs(at - round(at)) > 1e-6:
            return None
        if ev.start < cursor - 1e-6:
            continue
        letter, octave = (ev.slide_points[-1] if ev.kind == "slide" and ev.slide_points else (ev.letter, ev.octave))
        melody_pitch = pitch_to_midi(letter, octave)
        span = chord_at(ev.start)
        later = chord_at(ev.start + 0.5)
        if later is not span and ev.duration > 0.5 + 1e-6:
            # la nota anticipata (entra un ottavo prima del nuovo accordo, legata): la voce sta sul nuovo accordo, e tace se
            # nell'ottavo prima stride con l'accordo che finisce (seconda minore con le sue note, tritono col basso)
            pitch = pick(melody_pitch, later)
            old_bass = span.bass_pc if span.bass_pc is not None else span.root_pc
            if pitch is not None and (any((pitch - c) % 12 in (1, 11) for c in _chord_pcs(span))
                                      or (pitch - old_bass) % 12 == 6):
                continue
        else:
            pitch = pick(melody_pitch, span, held_on_chord and ev.duration >= 1.0 - 1e-6)
        if pitch is None:
            continue
        while pitch < low:
            pitch += 12
        if pitch > high or pitch >= melody_pitch:
            continue                                   # alzata d'ottava salirebbe sopra la melodia: le voci non si incrociano
        if ev.start > cursor + 1e-6:
            gap = int(round((ev.start - cursor) * 4))
            tokens.append(f"{gap if gap > 1 else ''}r")
        velocity = max(1, int((ev.velocity or 90) * 0.85))
        n = int(round(units))
        tokens.append(f"{velocity}@ {n if n > 1 else ''}{_note_token(pitch % 12, pitch // 12 - 1)}")
        cursor = ev.start + ev.duration
    if not tokens:
        return None
    if total > cursor + 1e-6:
        gap = int(round((total - cursor) * 4))
        if gap > 0:
            tokens.append(f"{gap if gap > 1 else ''}r")
    return "16: " + " ".join(tokens)


def _fill_every(bars: int, beats_per_bar: float, bpm: float) -> int:
    """Ogni quante battute un fill: quelle della ricetta e dell'atmosfera, raddoppiate finche' fra un fill e l'altro passano
    almeno _FILL_SECONDS secondi (l'atmosfera energica a 180 BPM ne metteva uno ogni 2,7 secondi)."""
    if bars <= 0:
        return bars
    bar_seconds = beats_per_bar * 60.0 / max(1.0, float(bpm))
    while bars < 8 and bars * bar_seconds < _FILL_SECONDS - 1e-9:
        bars *= 2
    return bars




def _downbeat_fit(body: str, instrument: str, meter: str, spans, bar_beats: float) -> int:
    """Quante note della melodia sul primo tempo delle battute (anche anticipate di un ottavo) sono note della triade dell'accordo."""
    try:
        from core.model import Project
        from st_language.midi import resolve_event_notes, sounding_events
        project = Project(name="t", time_sig=meter)
        track = project.add_track("M", instrument, body)
        fit = 0
        for ev in sounding_events(track.parsed_events(project.patterns, meter=project.meter())):
            if ev.kind in ("control", "sustain", "tempo_marker", "rest") or getattr(ev, "grace", None) or ev.duration <= 0:
                continue
            start = float(ev.start)
            if abs((start + 0.5) / bar_beats - round((start + 0.5) / bar_beats)) < 1e-6 and float(ev.duration) > 0.5 + 1e-6:
                start += 0.5                                 # la nota anticipata e legata oltre la stanghetta vale per il primo tempo
            if abs(start / bar_beats - round(start / bar_beats)) > 1e-6:
                continue
            notes, _v = resolve_event_notes(ev, track.instrument)
            span = next((sp for sp in spans if sp.start_beat - 1e-6 <= start < sp.start_beat + sp.duration_beats - 1e-6), None)
            if not notes or span is None:
                continue
            # la triade: la settima dell'accordo spesso l'accompagnamento non la suona
            tones = {span.root_pc, (span.root_pc + (span.third or 4)) % 12, (span.root_pc + 7) % 12}
            fit += max(notes) % 12 in tones
        return fit
    except Exception:
        return 0


def _mean_pitch(body: str, instrument: str, meter: str) -> Optional[float]:
    """L'altezza media (MIDI) delle note di un testo di melodia, o None se non ce ne sono o non si legge."""
    try:
        from core.model import Project
        from st_language.midi import resolve_event_notes, sounding_events
        project = Project(name="t", time_sig=meter)
        track = project.add_track("M", instrument, body)
        values = []
        for ev in sounding_events(track.parsed_events(project.patterns, meter=project.meter())):
            notes, _v = resolve_event_notes(ev, track.instrument)
            values.extend(notes)
        return sum(values) / len(values) if values else None
    except Exception:
        return None


def _melody_pitches(body: str, instrument: str, meter: str) -> List[int]:
    """Le note (MIDI, la piu' alta di ogni evento) di un testo di melodia, in ordine; [] se non si legge."""
    try:
        from core.model import Project
        from st_language.midi import resolve_event_notes, sounding_events
        project = Project(name="t", time_sig=meter)
        track = project.add_track("M", instrument, body)
        pitches = []
        for ev in sounding_events(track.parsed_events(project.patterns, meter=project.meter())):
            if ev.kind in ("control", "sustain", "tempo_marker", "rest") or getattr(ev, "grace", None) or ev.duration <= 0:
                continue
            notes, _v = resolve_event_notes(ev, track.instrument)
            if notes:
                pitches.append(max(notes))
        return pitches
    except Exception:
        return []


def _leap_share(body: str, instrument: str, meter: str) -> float:
    """La quota di salti (una quarta o piu') fra le note consecutive di un testo di melodia (0 se non si legge)."""
    pitches = _melody_pitches(body, instrument, meter)
    steps = [abs(b - a) for a, b in zip(pitches, pitches[1:])]
    return sum(s >= 5 for s in steps) / len(steps) if steps else 0.0


def _peak_count(body: str, instrument: str, meter: str) -> int:
    """Quante volte la melodia tocca la sua nota piu' alta."""
    pitches = _melody_pitches(body, instrument, meter)
    return pitches.count(max(pitches)) if pitches else 0


def _top_pitch(body: str, instrument: str, meter: str, lowest: bool = False) -> Optional[int]:
    """La nota piu' alta (MIDI; la piu' bassa con lowest=True) di un testo di melodia, o None se non si legge."""
    try:
        from core.model import Project
        from st_language.midi import resolve_event_notes, sounding_events
        project = Project(name="t", time_sig=meter)
        track = project.add_track("M", instrument, body)
        found = None
        for ev in sounding_events(track.parsed_events(project.patterns, meter=project.meter())):
            notes, _v = resolve_event_notes(ev, track.instrument)
            if notes:
                value = min(notes) if lowest else max(notes)
                found = value if found is None else (min(found, value) if lowest else max(found, value))
        return found
    except Exception:
        return None


def _rallentando(body: str, bar_beats_total: float, bpm: int) -> str:
    """Il tempo che scende nelle ultime due battute di un box (core.arrange); se il testo non si legge, resta com'e'."""
    try:
        from core.arrange import _with_rallentando
        return _with_rallentando(body, max(0.0, bar_beats_total - 8.0), bar_beats_total, float(bpm))
    except Exception:
        return body


def quick_surprise(seed: Optional[int] = None) -> dict:
    """Una combinazione a caso fra quelle ammesse: genere, atmosfera ammessa, forma, organico e durata."""
    rng = random.Random(seed if seed is not None else random.randrange(2 ** 31))
    genre = rng.choice(GENRES)
    recipe = GENRES_DATA[genre]
    return {"genre": genre, "mood": rng.choice(recipe["moods"]), "duration": rng.choice(DURATIONS[:6]),
            "form": rng.choice(FORMS) if rng.random() < 0.3 else recipe["form"],
            "ensemble": rng.choice(ENSEMBLES) if rng.random() < 0.3 else recipe["ens"], "seed": rng.randrange(2 ** 31)}


def quick_daily(day: Optional[str] = None) -> dict:
    """Il brano del giorno: genere, atmosfera, durata e seme che dipendono solo dalla data (AAAA-MM-GG, di default quella di oggi
    in UTC), uguali per tutti. Si passa a quick_song; lo stesso giorno, con la stessa versione di SoundText, esce lo stesso brano
    su ogni computer e telefono. {day, genre, mood, duration, seed}."""
    import datetime
    import hashlib
    if day is None:
        day = datetime.datetime.now(datetime.timezone.utc).date().isoformat()
    day = datetime.date.fromisoformat(day).isoformat()
    digest = int(hashlib.sha256(("soundtext-brano-del-giorno/" + day).encode()).hexdigest(), 16)
    rng = random.Random(digest)
    genre = rng.choice(GENRES)
    return {"day": day, "genre": genre, "mood": rng.choice(GENRES_DATA[genre]["moods"]), "duration": 60, "seed": rng.randrange(2 ** 31)}


def quick_read(text: str) -> Optional[dict]:
    """Le scelte salvate in un brano fatto da «Un brano in 60 secondi» (il commento «// quick: {...}»), o None."""
    for line in text.split("\n")[:8]:
        if line.startswith("// quick: "):
            try:
                data = json.loads(line[len("// quick: "):])
            except ValueError:
                return None
            if isinstance(data, dict) and data.get("genre") in GENRES_DATA:
                return data
    return None

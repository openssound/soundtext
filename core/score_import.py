"""
Importazione delle partiture: MusicXML (.musicxml, .xml, .mxl) e ABC (.abc).

La partitura la legge la libreria st-language, che ne fa un brano ST con i
ritornelli e i salti com'erano scritti, e dice che cosa non ha potuto
scrivere. Qui si aggiunge quello che serve a SoundText:
  - il nome del brano, se la partitura non ha un titolo, e' quello del file;
  - se il file non dice nessuno strumento, quelli che la libreria non ricava
    dal nome della parte ("Violino I", "Soprano") si cercano in _NAME_PROGRAMS;
  - i salti scritti solo a parole ("D.C. al Fine", "To Coda") si suonano;
  - le sigle degli accordi diventano anche una traccia "Accordi", udibile in
    un lead sheet (melodia + sigle), muta se altre parti suonano gia'
    l'armonia.
"""

import io
import os
import re
import zipfile
import zlib
from fractions import Fraction
from typing import List, Optional, Tuple

from st_language import ScoreImportError, musicxml_to_text
from st_language.abc_import import read_tunes, tune_to_text
from st_language.musicxml_import import MAX_XML_BYTES

from .i18n import tr
from .instruments import get_instrument, resolve_or_create_instrument_by_program
from .model import Project, Track
from .notation import NotationError, PitchRewriter, rewrite_tokens, validate_track_text

CHORDS_TRACK_NAME = "Accordi"
CHORDS_INSTRUMENT = "Piano"

# Parti senza programma MIDI: strumento dal nome della parte (in varie lingue).
_NAME_PROGRAMS = [
    (("organ", "orgue", "órgano"), 19), (("contrab", "double bass"), 43),
    (("clarin",), 71), (("bassoon", "fagott", "basson", "fagot"), 70),
    (("violonc", "cello"), 42), (("violin", "violín", "violon"), 40), (("viola",), 41),
    (("voice", "voce", "voix", "voz", "sopran", "contralto", "tenor", "bariton", "choir", "coro", "chœur"), 52),
    (("bass", "bajo"), 33), (("guitar", "chitarr"), 24),
    (("flute", "flaut", "flûte"), 73), (("oboe", "hautbois"), 68), (("sax",), 65),
    (("trumpet", "tromb", "trompet"), 56), (("horn", "corno", "trompa"), 60), (("tuba",), 58), (("harp", "arpa"), 46),
]
_TROMBONE = re.compile(r"tromb[oó]n", re.IGNORECASE)
_STATED_PROGRAM = re.compile(rb"<midi-program>|%%MIDI\s+program", re.IGNORECASE)


def read_abc_titles(path: str) -> List[str]:
    """I titoli dei brani di un file ABC, nell'ordine del file."""
    out = []
    for number, lines in read_tunes(_read(path)):
        title = next((line[2:].strip() for line in lines if line.startswith("T:")), "")
        out.append(title or f"X:{number}")
    return out


def import_score_file(path: str, project_name: Optional[str] = None, tune: int = 0) -> Tuple[Project, List[str]]:
    """(progetto, avvisi) della partitura in path. In un file ABC con piu'
    brani, 'tune' e' la posizione di quello da leggere (da 0).
    ScoreImportError, col motivo, se non si puo' leggere."""
    from .project_io import parse_project_text
    data = _read(path)
    if path.lower().endswith(".abc"):
        text, warnings = tune_to_text(read_tunes(data)[tune][1])
    else:
        text, warnings = musicxml_to_text(_with_jumps(data))
    project = parse_project_text(text)
    warnings = list(warnings) + [message for _line, message in project.file_warnings]
    project.file_warnings, project.skipped_lines = [], []        # le righe del testo di passaggio, non di un file
    project.name = project.title or project_name or os.path.splitext(os.path.basename(path))[0]
    if not _STATED_PROGRAM.search(_plain(data)):
        for track in project.tracks:
            _instrument_from_name(track)
    _add_chords_track(project)
    return project, warnings


def _read(path: str) -> bytes:
    try:
        with open(path, "rb") as f:
            return f.read()
    except OSError as e:
        raise ScoreImportError(tr("Impossibile leggere il file '{0}': {e}", os.path.basename(path), e=e)) from e


def _plain(data: bytes) -> bytes:
    """Il contenuto senza la compressione di un .mxl (gia' letto dalla libreria, che ne ha controllato la misura)."""
    if data[:2] != b"PK":
        return data
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        return b"".join(z.read(name) for name in z.namelist() if name.lower().endswith((".xml", ".musicxml")))


# --------------------------------------------------------------- salti scritti a parole

_DIRECTION = re.compile(rb"<direction\b.*?</direction>", re.DOTALL)
_WORDS = re.compile(rb"<words\b[^>]*>([^<]*)</words>")
_SOUND_JUMP = re.compile(rb"<sound\b[^>]*\b(dacapo|dalsegno|tocoda|fine)=")
_JUMP_WORDS = [
    (re.compile(rb"\s*(d\.?\s*c\.?(\s|$|al)|da\s+capo)", re.IGNORECASE), b'<sound dacapo="yes"/>'),
    (re.compile(rb"\s*(d\.?\s*s\.?(\s|$|al)|dal\s+segno)", re.IGNORECASE), b'<sound dalsegno="segno"/>'),
    (re.compile(rb"\s*fine\.?\s*$", re.IGNORECASE), b'<sound fine="yes"/>'),
    (re.compile(rb"\s*(to|al|alla|a\s+la)\s+coda", re.IGNORECASE), b'<sound tocoda="coda"/>'),
]


def _with_jumps(data: bytes) -> bytes:
    """La partitura con <sound> accanto ai salti scritti solo a parole: la
    libreria segue quello, e non tutti i programmi lo scrivono. Se il file
    ne ha gia' uno, valgono i suoi."""
    if data[:2] == b"PK":
        try:
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                if sum(i.file_size for i in z.infolist()) > MAX_XML_BYTES:
                    return data
                files = [(i.filename, z.read(i)) for i in z.infolist()]
        except (zipfile.BadZipFile, RuntimeError, OSError, zlib.error):
            return data                         # lo dira' la libreria
        changed = [(name, _with_jumps(content) if name.lower().endswith((".xml", ".musicxml")) else content)
                   for name, content in files]
        if changed == files:
            return data
        out = io.BytesIO()
        with zipfile.ZipFile(out, "w") as z:
            for name, content in changed:
                z.writestr(name, content)
        return out.getvalue()
    if _SOUND_JUMP.search(data):
        return data

    def complete(m):
        for words in _WORDS.findall(m.group()):
            sound = next((s for rx, s in _JUMP_WORDS if rx.match(words)), None)
            if sound:
                return m.group()[:-len(b"</direction>")] + sound + b"</direction>"
        return m.group()
    return _DIRECTION.sub(complete, data)


# --------------------------------------------------------------- strumenti

def _instrument_from_name(track: Track) -> None:
    """Da' lo strumento del nome a una traccia che la libreria ha lasciato al
    piano. Le note scritte senza ottava prendono quella dello strumento
    nuovo: si riscrivono, cosi' restano all'altezza della partitura."""
    name = track.name.lower()
    program = 57 if _TROMBONE.search(name) else next((p for words, p in _NAME_PROGRAMS if any(w in name for w in words)), None)
    if program is None or track.instrument.is_percussion or track.instrument.gm_program != 0:
        return
    instrument = resolve_or_create_instrument_by_program(program, False)
    octave = get_instrument(instrument).default_octave
    if octave != track.instrument.default_octave:
        rewriter = PitchRewriter(0, track.instrument.default_octave)
        rewriter.dst = PitchRewriter(0, octave).dst
        track.text = rewrite_tokens(track.text, rewriter)
    track.instrument_name = instrument


# --------------------------------------------------------------- sigle

def _add_chords_track(project: Project) -> None:
    symbols, end = {}, Fraction(0)
    pitched = 0
    for track in project.tracks:
        try:
            events = track.parsed_events(project.patterns)
        except NotationError:
            continue
        notes = [e for e in events if e.kind in ("note", "block", "percussion")]
        end = max([end] + [_beats(e.start + e.duration) for e in events])
        pitched += bool(notes) and not track.instrument.is_percussion
        for e in events:
            if e.kind == "harmony":
                symbols.setdefault(_beats(e.start), e.symbol + (f"/{e.bass}" if e.bass else ""))
            elif e.kind == "text" and re.fullmatch(r"n\.?c\.?", (e.name or "").strip(), re.IGNORECASE):
                symbols.setdefault(_beats(e.start), None)        # N.C.: gli accordi tacciono
    chords = sorted((t, s) for t, s in symbols.items() if t < end)
    while chords and chords[0][1] is None:
        chords.pop(0)
    if not chords:
        return
    text = _chords_text(chords, end)
    if not validate_track_text(text, project.patterns)[0]:
        return
    if not pitched and not any(t.instrument.is_percussion for t in project.tracks):
        project.tracks = []                     # solo sigle: le parti vuote non servono
    names = {t.name for t in project.tracks}
    name, n = CHORDS_TRACK_NAME, 2
    while name in names:
        name, n = f"{CHORDS_TRACK_NAME} {n}", n + 1
    project.add_track(name, CHORDS_INSTRUMENT, text).mute = pitched > 1


def _beats(value: float) -> Fraction:
    return Fraction(value).limit_denominator(960)


def _chords_text(chords: List[Tuple[Fraction, Optional[str]]], end: Fraction) -> str:
    """Testo della traccia delle sigle: ogni sigla dura fino alla successiva
    (N.C. = pausa), sulla griglia piu' larga che le contiene tutte."""
    times = [t for t, _s in chords] + [end]
    grid = next((g for g in (1, 2, 4, 8, 16) if all((t * g / 4).denominator == 1 for t in times)), 16)
    steps = [round(t * grid / 4) for t in times]
    tokens = [f"{grid}:"]
    if steps[0]:
        tokens.append(f"{steps[0]}r")
    for (_t, symbol), here, after in zip(chords, steps, steps[1:]):
        if after > here:
            tokens.append(f"{after - here}{symbol or 'r'}")
    return " ".join(tokens)

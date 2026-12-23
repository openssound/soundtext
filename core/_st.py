"""
Collega la libreria st_language (la notazione, usabile anche senza
SoundText) al resto del programma: i suoi messaggi passano dalle
traduzioni di SoundText (core.i18n) e i riferimenti &Nome si risolvono
nella libreria MIDI (core.midi_library). Mette anche un limite a quanto un
testo puo' allungarsi svolgendo i pattern (vedi expand_patterns).
"""

import threading

from st_language import _i18n, notation, transform

from .i18n import tr


def _midi_ref_tokens(name_path, midi_dir):
    from . import midi_library     # import locale: evita una dipendenza circolare
    return midi_library.get_midi_ref_tokens(name_path, midi_dir)


_i18n.set_translator(tr)
notation.set_midi_ref_resolver(_midi_ref_tokens)


# Quanti elementi (note, accordi, segni) puo' aggiungere una traccia svolgendo pattern, gruppi N(...) e file MIDI. Pattern
# che si richiamano a vicenda moltiplicano le note a ogni livello: 14 livelli da 4 richiami farebbero 268 milioni di
# note, e il programma restava fermo. Il limite vale circa un'ora di sedicesimi, e si legge in pochi secondi.
MAX_EXPANDED_TOKENS = 60_000

_library_expand = notation.expand_patterns


def _expanded_length(tokens, patterns, midi_dir, known, depth=0):
    """Quanti token darebbe expand_patterns, senza svolgerli. I richiami sbagliati o ciclici contano zero: l'errore lo da'
    la libreria."""
    if depth > 32:
        return 0
    total = 0
    for tok in tokens:
        ref = notation.RE_PATTERN_REF.match(tok)
        name, mult = (ref.group(2), ref.group(1)) if ref else (None, "")
        if not ref and (tok.startswith("%") or tok[:1].isdigit()) and transform.is_transform_reference(tok):
            try:
                reference = transform.parse_reference(tok)
            except (notation.NotationError, ValueError):
                continue
            name, mult = reference.pattern, reference.mult
        midi, voices, group = (None, None, None) if name else (
            notation.RE_MIDI_REF.match(tok), notation.RE_VOICES.match(tok), notation.RE_REPEAT_GROUP.match(tok))
        if name:
            if name not in known:
                known[name] = 0             # finche' si conta: un pattern che richiama se stesso si ferma qui
                if name in patterns:
                    known[name] = _expanded_length(patterns[name].tokens, patterns, midi_dir, known, depth + 1) + 2
            total += known[name] * int(mult or 1)
        elif midi:
            key = tok[len(midi.group(1)):]
            if key not in known:
                try:
                    known[key] = len(_midi_ref_tokens(midi.group(2), midi_dir))
                except Exception:           # manca o non si legge: lo dice la libreria
                    known[key] = 0
            total += known[key] * int(midi.group(1) or 1)
        elif voices:
            total += sum(_expanded_length(notation.tokenize(v), patterns, midi_dir, known, depth + 1)
                         for v in notation.split_voices(voices.group(1)))
        elif group:
            total += int(group.group(1) or 1) * (
                _expanded_length(notation.tokenize(group.group(2)), patterns, midi_dir, known, depth + 1) + 1)
        else:
            total += 1
    return total


def check_expanded_length(tokens, patterns, midi_dir=None):
    """NotationError se svolgendo i token se ne aggiungono piu' di MAX_EXPANDED_TOKENS. Da chiamare prima di ogni
    funzione che svolge i pattern per conto suo."""
    # quello che e' gia' scritto per esteso non conta: un MIDI importato puo' essere lungo quanto vuole
    if _expanded_length(tokens, patterns, midi_dir, {}) - len(tokens) > MAX_EXPANDED_TOKENS:
        raise notation.NotationError(
            tr("Pattern e ripetizioni danno troppe note: il massimo è {limit}, compresi i segni. Togli qualche livello di "
               "pattern dentro altri pattern, o abbassa le ripetizioni.", limit=MAX_EXPANDED_TOKENS))


def expand_patterns(tokens, patterns, midi_dir=None, default_octave=4, _depth=0):
    """expand_patterns della libreria, che pero' rifiuta con un messaggio un testo che diventerebbe enorme."""
    if _depth == 0:
        check_expanded_length(tokens, patterns, midi_dir)
    return _library_expand(tokens, patterns, midi_dir, default_octave, _depth)


for _module in (notation, transform):       # la libreria la chiama col nome che ha in questi moduli
    _module.expand_patterns = expand_patterns


# Lo stato che lascia un pattern, usato convertendo i brani di prima della 2.12: la libreria lo ricalcola a ogni richiamo,
# e con i pattern annidati i richiami si moltiplicano. Qui ogni pattern si calcola una volta per conversione.
_library_state_effect = notation._state_effect
_effects = threading.local()


def _state_effect(tokens, patterns, seen=()):
    if not seen:
        _effects.known = {}
        return _library_state_effect(tokens, patterns, seen)
    if tokens is not patterns[seen[-1]].tokens:         # un gruppo o una voce dentro un pattern
        return _library_state_effect(tokens, patterns, seen)
    if seen[-1] not in _effects.known:
        _effects.known[seen[-1]] = _library_state_effect(tokens, patterns, seen)
    return _effects.known[seen[-1]]


notation._state_effect = _state_effect

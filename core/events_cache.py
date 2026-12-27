"""
Le note gia' lette di una traccia, finche' non cambia niente di quello da cui
dipendono: esportare, suonare e dividere in box rileggono le stesse tracce
molte volte (una sola lettura di un brano lungo costa decimi di secondo).

La chiave e' il contenuto, non l'oggetto: testo, pattern, strumento, metrica e
tonalita'. Cosi' non c'e' niente da invalidare quando si modifica il brano. Un
testo che richiama un file MIDI (&Nome) si rilegge sempre, perche' il file puo'
cambiare. Chi chiede gli eventi ne riceve una copia, e puo' modificarla.
"""

import threading
from collections import OrderedDict
from dataclasses import astuple
from typing import Callable, List, Optional

from .notation import Event

MAX_EVENTS = 200_000            # eventi tenuti in tutto: qualche brano lungo, circa 100 MB nel caso peggiore

_lock = threading.Lock()
_known: "OrderedDict[tuple, List[Event]]" = OrderedDict()
_count = 0


def parsed(text: str, patterns, instrument, meter, read: Callable[[], List[Event]]) -> List[Event]:
    """Gli eventi di 'text': quelli gia' letti, o quelli di read()."""
    global _count
    key = _key(text, patterns, instrument, meter)
    if key is None:
        return read()
    with _lock:
        events = _known.get(key)
        if events is not None:
            _known.move_to_end(key)
    if events is not None:
        return _copy(events)
    events = read()
    if len(events) <= MAX_EVENTS // 4:
        kept = _copy(events)
        with _lock:
            if key not in _known:
                _known[key] = kept
                _count += len(kept)
            while _count > MAX_EVENTS:
                _count -= len(_known.popitem(last=False)[1])
    return events


def clear_caches() -> None:
    global _count
    with _lock:
        _known.clear()
        _count = 0


def _key(text: str, patterns, instrument, meter) -> Optional[tuple]:
    if "&" in text or (meter is not None and not hasattr(meter, "content")):
        return None
    used = ()
    if "%" in text:
        used = tuple((name, tuple(p.tokens)) for name, p in sorted(patterns.items()))
        if any("&" in tok for _name, tokens in used for tok in tokens):
            return None
    return text, used, astuple(instrument), meter.content if meter is not None else None


def _copy(events: List[Event]) -> List[Event]:
    out = []
    for event in events:
        new = Event.__new__(Event)
        new.__dict__.update({k: (_copy_list(v) if type(v) is list else v) for k, v in event.__dict__.items()})
        out.append(new)
    return out


def _copy_list(values: list) -> list:
    return [dict(v) if type(v) is dict else list(v) if type(v) is list else v for v in values]

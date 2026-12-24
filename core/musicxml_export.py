"""
Questo modulo e' st_language.musicxml (esportazione MusicXML), che sta nella libreria
st_language perche' si possa usare anche senza SoundText (vedi
st_language/README.md): core.musicxml_export e' lo stesso modulo, con gli stessi
nomi, cosi' il resto del programma continua a importarlo da qui.
"""

import sys

from . import _st  # noqa: F401  (traduzioni e libreria MIDI per la notazione)
from st_language import musicxml as _module

_library_swing_changes = _module._swing_changes


def _swing_changes(items):
    """Dove la partitura scrive «Swing» e «Straight». Una terzina in mezzo allo swing e' scritta con lo swing sospeso (vedi
    core.terzine) solo perche' suoni regolare: chi legge vede gia' la terzina, e l'indicazione non cambia."""
    if any(i.swing for i in items):
        items = [i for i in items if i.swing or (i.end - i.start).denominator % 3]
    return _library_swing_changes(items)


_module._swing_changes = _swing_changes
sys.modules[__name__] = _module

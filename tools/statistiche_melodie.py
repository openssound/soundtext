"""Costruisce core/melody_stats.py, il piccolo modello statistico delle melodie vere che melody_score usa come termine in piu'.

Si lancia a mano, con music21 installato (pip install music21), come gli script dei pacchetti di suoni:

    python tools/statistiche_melodie.py

Fonti (melodie di pubblico dominio, trascrizioni incluse in music21, libreria con licenza BSD): corali di Bach (soprano),
Aird's Airs (1778-1803), Northumbrian Minstrelsy (1882), O'Neill (1903), Ryan's Mammoth (1883). Nel repository va solo il
file di conteggi che ne esce, mai i file ABC. La raccolta Essen resta fuori: e' concessa solo per uso non commerciale.

Il modello (pochi KB):
  - gli intervalli in gradi della scala, dati i due precedenti (trigrammi, conteggi);
  - le figure ritmiche di una battuta (inizi delle note sulla griglia degli ottavi), per metrica;
  - dove cade la nota piu' alta nella frase di quattro battute (in quarti di frase);
  - il grado della nota finale rispetto alla tonica.
Il modulo si scrive in Python e non in JSON perche' il pacchetto di SoundText Mobile (mobile/build.py) porta solo i moduli.
"""

import collections
import glob
import os
import pprint
import random
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from core.melody_generate import _scale_degree  # noqa: E402

LIMIT = 250                  # brani per raccolta
METERS = ("2/4", "3/4", "4/4", "6/8")   # le metriche delle figure ritmiche (quelle di SoundText)
MIN_COUNT = 5                # i trigrammi visti meno volte restano fuori (contano come mai visti)
MAX_INTERVAL = 7             # gli intervalli in gradi oltre l'ottava si contano come un'ottava
MAJOR, MINOR = (0, 2, 4, 5, 7, 9, 11), (0, 2, 3, 5, 7, 8, 10)


def _collections():
    import music21
    from music21 import converter, corpus
    base = os.path.join(os.path.dirname(music21.__file__), "corpus")

    def abc(pattern):
        out = []
        for f in sorted(glob.glob(os.path.join(base, pattern))):
            try:
                s = converter.parse(f)
            except Exception:
                continue
            out.extend(list(s.scores) if hasattr(s, "scores") else [s])
        return out

    def chorales():
        out = []
        for i, c in enumerate(corpus.chorales.Iterator()):
            if i >= LIMIT:
                break
            out.append(c.parts[0])
        return out

    return {
        "Corali di Bach (soprano)": chorales,
        "Aird's Airs 1778-1803": lambda: abc("airdsAirs/*.abc"),
        "Northumbrian Minstrelsy 1882": lambda: abc("miscFolk/northumbrian*.abc"),
        "O'Neill 1903": lambda: abc("oneills1850/*.abc"),
        "Ryan's Mammoth 1883": lambda: abc("ryansMammoth/*.abc"),
    }


def _tune(score):
    """(note [(inizio, durata, MIDI)], battuta in beat, metrica "n/d", tonica, scala) o None."""
    from music21 import note as m21note
    s = score.stripTies()
    flat = s.flatten()
    ts = flat.getElementsByClass("TimeSignature")
    if not ts:
        return None
    bar = float(ts[0].barDuration.quarterLength)
    meter = ts[0].ratioString
    notes = [(float(n.offset), float(n.quarterLength), n.pitch.midi) for n in flat.notes if isinstance(n, m21note.Note)]
    if len(notes) < 16:
        return None
    key = s.analyze("key")
    tonic = key.tonic.pitchClass
    scale = tuple(sorted((tonic + i) % 12 for i in (MINOR if key.mode == "minor" else MAJOR)))
    return notes, bar, meter, tonic, scale


def degree_intervals(pitches, scale):
    """Gli intervalli fra note consecutive in gradi della scala (interi, fra -7 e 7)."""
    degrees = [_scale_degree(p, scale) for p in pitches]
    return [max(-MAX_INTERVAL, min(MAX_INTERVAL, int(round(b - a)))) for a, b in zip(degrees, degrees[1:])]


def bar_figure(onsets_in_bar):
    """La figura ritmica di una battuta: gli inizi delle note sulla griglia degli ottavi, come stringa ("0,1,2,4")."""
    return ",".join(str(int(round(o * 2))) for o in sorted(set(onsets_in_bar)))


def main():
    trigrams, figures = collections.Counter(), collections.defaultdict(collections.Counter)
    peaks, finals = collections.Counter(), collections.Counter()
    tunes_used = collections.Counter()
    random.seed(1)
    for name, get in _collections().items():
        scores = get()
        random.shuffle(scores)
        for score in scores[:LIMIT]:
            try:
                tune = _tune(score)
            except Exception:
                tune = None
            if tune is None:
                continue
            notes, bar, meter, tonic, scale = tune
            # sulla griglia degli ottavi, come in tools/misura_melodie.py
            notes = [(round(s * 2) / 2, max(0.5, round(d * 2) / 2), p) for s, d, p in notes]
            tunes_used[name] += 1
            ints = degree_intervals([p for _s, _d, p in notes], scale)
            trigrams.update(zip(ints, ints[1:], ints[2:]))
            bars = collections.defaultdict(list)
            for s, _d, _p in notes:
                bars[int(s // bar + 1e-6)].append(s % bar)
            meter = {"2/2": "4/4", "C": "4/4"}.get(meter, meter)   # il tempo tagliato ha le stesse figure del 4/4
            if meter in METERS:
                figures[meter].update(bar_figure(b) for b in bars.values())
            phrase = 4 * bar
            last = int(notes[-1][0] // phrase)
            for k in range(last):                          # frasi intere di quattro battute
                inside = [(s, p) for s, _d, p in notes if k * phrase <= s < (k + 1) * phrase]
                if len(inside) >= 6:
                    top = max(p for _s, p in inside)
                    first_top = min(s for s, p in inside if p == top)
                    peaks[int((first_top - k * phrase) / phrase * 4)] += 1
            finals[int(round(_scale_degree(notes[-1][2], scale) - _scale_degree(60 + tonic, scale))) % 7] += 1
        print(name, tunes_used[name], flush=True)

    meters = {m: dict(c.most_common(40)) for m, c in figures.items()}
    # la media del logaritmo della probabilita' dei trigrammi nelle frasi vere: la soglia del termine in melody_score
    model = {"trigrams": {k: v for k, v in trigrams.items() if v >= MIN_COUNT}, "figures": meters,
             "peak_quarter": dict(peaks), "final_degree": dict(finals), "tunes": dict(tunes_used)}
    model["trigram_mean_logp"] = round(_mean_logp_on_corpus(model, trigrams), 3)
    out = os.path.join(ROOT, "core", "melody_stats.py")
    with open(out, "w", encoding="utf-8") as f:
        f.write('"""Il modello statistico delle melodie vere usato da melody_score (core/melody_generate.py).\n\n'
                "Scritto da tools/statistiche_melodie.py, non a mano. Fonti: melodie di pubblico dominio incluse in music21\n"
                "(licenza BSD): corali di Bach (soprano), Aird's Airs 1778-1803, Northumbrian Minstrelsy 1882, O'Neill 1903,\n"
                "Ryan's Mammoth 1883. Qui ci sono solo conteggi, nessuna melodia.\n"
                '"""\n\n# flake8: noqa\nMODEL = ')
        f.write(pprint.pformat(model, width=120, compact=True, sort_dicts=True))
        f.write("\n")
    print("scritto", out, os.path.getsize(out) // 1024, "KB; brani", sum(tunes_used.values()))


def _mean_logp_on_corpus(model, trigrams):
    from core.melody_generate import _trigram_logp
    total = sum(trigrams.values())
    return sum(v * _trigram_logp(model, k) for k, v in trigrams.items()) / max(1, total)


if __name__ == "__main__":
    main()

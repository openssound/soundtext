"""Misura le melodie di «Un brano in 60 secondi»: genera brani (tutti i generi x 5 semi; --generi per sceglierne) e stampa, per la traccia della
melodia, le misure di core.melody_generate.melody_measures: intervalli per grado, ribattute, terze, salti, battute con lo stesso
ritmo / le stesse note (anche trasposte), durate diverse, culmine e cadenza; poi le stesse misure sul solo ritornello.

    PYTHONPATH=<st-language> QT_QPA_PLATFORM=offscreen python tools/misura_melodie.py [--generi pop,rock] [--semi 1-5] [--dettaglio]

L'uscita di una versione si salva e si confronta con quella di un'altra (stessi generi, stessi semi)."""
import argparse
import os
import statistics
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

BASE_GENRES = ("pop", "ballata", "rock", "country", "soul", "valzer", "bossa", "blues")   # gli otto del confronto prima/dopo


def _all_genres() -> tuple:
    from core.quicksong import GENRES
    return tuple(GENRES)


GENRES = _all_genres()      # tutti i generi: quelli senza melodia (strumentali) si saltano da soli
KEYS = ("step", "repeat", "third", "leap", "same_rhythm", "same_notes", "same_notes_transposed", "same_degrees", "same_contour",
        "breath")
LABELS = {"step": "grado", "repeat": "ribattute", "third": "terze", "leap": "salti", "same_rhythm": "ritmo uguale",
          "same_notes": "note uguali", "same_notes_transposed": "note uguali (trasp.)", "same_degrees": "uguali per gradi",
          "same_contour": "stesso profilo", "breath": "respiro ogni 2 batt."}


def melody_of(genre: str, seed: int, mood=None, duration: int = 60):
    """(note della melodia [(inizio, durata, MIDI)], battuta in beat, dati del brano, {nome del box: (inizio, fine)}, secondi)."""
    from st_language.midi import resolve_event_notes, sounding_events
    from core.project_io import parse_project_text
    from core.quicksong import GENRES_DATA, quick_song
    mood = mood or GENRES_DATA[genre]["moods"][seed % len(GENRES_DATA[genre]["moods"])]
    t0 = time.time()
    made = quick_song({"genre": genre, "mood": mood, "duration": duration, "seed": seed, "variety": 0})
    elapsed = time.time() - t0
    project = parse_project_text(made["text"], "Prova")
    track = next((t for t in project.tracks if t.name == made["choices"]["instruments"].get("melody")), None)
    if track is None:                                  # un genere senza melodia (strumentale, solo ritmo)
        return [], 4.0, made, {}, elapsed
    notes = []
    for ev in sounding_events(track.parsed_events(project.patterns, meter=project.meter())):
        if ev.kind in ("control", "sustain", "tempo_marker", "rest") or getattr(ev, "grace", None) or ev.duration <= 0:
            continue
        pitches, _v = resolve_event_notes(ev, track.instrument)
        if pitches:
            # sulla griglia degli ottavi, dove la melodia e' scritta: suonata, una nota prima di una pausa si accorcia di un
            # sedicesimo e lo swing sposta i levare (contavano come durate e ritmi diversi)
            start = round(ev.start * 2) / 2
            notes.append((start, max(0.5, round(ev.duration * 2) / 2), max(pitches)))
    bar = {"4/4": 4.0, "3/4": 3.0, "6/8": 3.0, "7/8": 3.5, "12/8": 6.0}.get(made["meter"], 4.0)
    # le sezioni per ruolo (verse, chorus, bridge...), non per nome: il nome cambia con la lingua (Ritornello, Chorus)
    spans = {}
    for section in made.get("sections") or []:
        start = section["start_bar"] * bar
        spans.setdefault(section.get("role") or section["name"], []).append((start, start + section["bars"] * bar))
    return notes, bar, made, spans, elapsed


def scale_of(genre: str, key: str):
    """Le classi di altezza della scala che la melodia del genere usa nella tonalita' 'key'."""
    from core.quicksong import _melody_scale
    from core.rhythm_generate import parse_key
    tonic, mode, _flats = parse_key(key)
    return sorted(_melody_scale(genre, tonic, mode))


def measure_all(genres=GENRES, seeds=range(1, 6), verbose=False):
    from core.melody_generate import melody_measures
    rows, choruses, secs = [], [], []
    for genre in genres:
        for seed in seeds:
            notes, bar, made, spans, elapsed = melody_of(genre, seed)
            if len(notes) < 8:
                continue
            secs.append(elapsed)
            scale = scale_of(genre, made["key"])
            m = melody_measures(notes, bar, scale)
            m.update(genre=genre, seed=seed, key=made["key"])
            rows.append(m)
            for a, b in spans.get("chorus", []):           # ogni ritornello per conto suo (le ripetizioni uguali non contano)
                chorus = [n for n in notes if a <= n[0] < b]
                if len(chorus) >= 4:
                    c = melody_measures([(s - a, d, p) for s, d, p in chorus], bar, scale)
                    c.update(genre=genre, seed=seed)
                    choruses.append(c)
            if verbose:
                print(f"{genre:8} {seed} {made['key']:3} " + " ".join(f"{LABELS[k]}={m[k]:.2f}" for k in KEYS)
                      + f" durate={m['durations']} {elapsed:.1f}s")
    return rows, choruses, secs


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--generi", default=",".join(GENRES))
    ap.add_argument("--semi", default="1-5")
    ap.add_argument("--dettaglio", action="store_true")
    ap.add_argument("--per-genere", action="store_true", help="una riga di misure per ogni genere (tutti i generi se --generi non c'e')")
    args = ap.parse_args()
    a, _, b = args.semi.partition("-")
    seeds = range(int(a), int(b or a) + 1)
    genres = args.generi.split(",")
    rows, choruses, secs = measure_all(genres, seeds, args.dettaglio)
    if args.per_genere:
        print(f"{'genere':13}{'grado':>7}{'ribat.':>7}{'terze':>7}{'salti':>7}{'note=':>7}{'levare':>7}{'sincopi':>8}{'brevi':>7}{'durate':>7}")
        for g in genres:
            mine = [r for r in rows if r["genre"] == g]
            if mine:
                print(f"{g:13}" + "".join(f"{100 * statistics.mean(r[k] for r in mine):6.0f}%" for k in ("step", "repeat", "third", "leap", "same_notes_transposed", "offbeat_start"))
                      + f"{100 * statistics.mean(r['synco'] for r in mine):7.0f}%{100 * statistics.mean(r['short_notes'] for r in mine):6.0f}%"
                      + f"{statistics.mean(r['durations'] for r in mine):7.1f}")
    print(f"\n{len(rows)} brani; tempo di generazione medio {statistics.mean(secs):.2f} s, massimo {max(secs):.2f} s")
    for title, data in (("Tutta la melodia", rows), ("Solo il ritornello (ognuno per conto suo)", choruses)):
        print(f"\n{title}" + ("" if data else ": nessuno"))
        if not data:
            continue
        for k in KEYS:
            print(f"  {LABELS[k]:22} {100 * statistics.mean(r[k] for r in data):5.1f} %")
        print(f"  {'durate diverse':22} {statistics.mean(r['durations'] for r in data):5.1f}")
        print(f"  {'culmine: una volta sola':22} {100 * statistics.mean(r['top_count'] == 1 for r in data):5.1f} %")
        print(f"  {'finisce su nota lunga':22} {100 * statistics.mean(r['last_duration'] >= 1.0 for r in data):5.1f} %")
        print(f"  {'note uguali di fila':22} {statistics.mean(r['max_run'] for r in data):5.1f} in media, al massimo {max(r['max_run'] for r in data)}")
        print(f"  {'estensione':22} {statistics.mean(r['range'] for r in data):5.1f} semitoni, al minimo {min(r['range'] for r in data)}")
    keys = {}
    for r in rows:
        keys[r["key"]] = keys.get(r["key"], 0) + 1
    print("\nTonalita':", ", ".join(f"{k} {v}" for k, v in sorted(keys.items(), key=lambda kv: -kv[1])))
    print("Generi per tonalita':")
    for g in args.generi.split(","):
        print(f"  {g:8}", " ".join(sorted({r['key'] for r in rows if r['genre'] == g})))


if __name__ == "__main__":
    main()

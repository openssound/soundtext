"""
Motore del prototipo SoundText Mobile (fase 0): gira in Pyodide, nel Web
Worker della PWA (mobile/app/worker.js), e anche in Python normale per le
misure di confronto e i test (python mobile/engine.py esempio.st).

Riusa i moduli di core/ senza Qt: legge il brano con
core.project_io.parse_project_text, lo esporta in MIDI con
core.midi_export.export_project_to_midi (lo stesso file che suona
SoundText) e calcola con compute_token_spans di st-language la mappa
eventi -> token del testo, come l'evidenziazione di SoundText
(gui.play_highlight), ma sul testo intero del file .st: i box e le
tracce puntano ai pattern, e dentro un riferimento %Nome si scende nel
corpo del pattern, cosi' si vede la nota che suona e non solo il box.
"""

import io
import math
import random
import re
import time
from typing import Dict, Iterable, List, Optional, Tuple

# I moduli di core/ usati dall'app: tests/test_mobile_engine.py controlla
# che nessuno importi PySide6, nemmeno indirettamente.
ENGINE_MODULES = (
    "core.project_io",
    "core.midi_export",
    "core.notation",
    "core.model",
    "core.instruments",
    "core.syntax",
    "core.completion",
    "core.musicxml_export",
    "core.rhythm_generate",
    "core.performance_style",
    "core.dictation",
    "core.generate_labels",
)

RE_PATTERN_HDR = re.compile(r"^Pattern\s+%([\w.\-]+)\s*:\s*$")
RE_BOX_HDR = re.compile(r'^Box\s+(.+?)\s+"[^"]*"\s*\|\s*([0-9.]+)\s*:\s*$')
RE_PATTERN_REF = re.compile(r"^%([\w\-]+)$")
MAX_DEPTH = 8


def _blank_comments(body: str) -> str:
    """Il corpo con i commenti // sostituiti da spazi: stesse posizioni dei
    caratteri, nessun token in piu'."""
    return re.sub(r"//[^\n]*", lambda m: " " * len(m.group(0)), body)


def file_blocks(text: str) -> List[dict]:
    """I blocchi del file con il corpo indentato: intestazione (riga non
    indentata che finisce con ':') e posizione del corpo nel testo."""
    blocks = []
    pos = 0
    current = None
    for line in text.splitlines(keepends=True):
        stripped = line.strip()
        if line[:1] not in (" ", "\t") and stripped and not stripped.startswith("//"):
            current = None
            if stripped.endswith(":"):
                current = {"header": stripped, "hstart": pos, "start": pos + len(line), "end": pos + len(line)}
                blocks.append(current)
        elif current is not None and stripped:
            current["end"] = pos + len(line.rstrip("\r\n"))
        pos += len(line)
    return blocks


# ------------------------------------------------------------ canali

MELODIC_CHANNELS = [ch for ch in range(16) if ch != 9]


# Strumenti General MIDI che si somigliano: le famiglie di 8 mescolano suoni lontani (timpani, arpa e violini insieme)
TIMBRES = [range(0, 8), range(8, 16), range(16, 24), range(24, 32), range(32, 40), (*range(40, 45), *range(48, 52), 110), (45, 46),
           (47, *range(112, 120)), range(52, 55), range(56, 64), range(64, 68), (68, 69), (70, 71), range(72, 80), range(80, 88),
           range(88, 104), (55, *range(104, 110), 111), range(120, 128)]


def _timbre(program: int) -> int:
    return next(i for i, group in enumerate(TIMBRES) if program in group)


def _merge_cost(a: dict, b: dict, total: int) -> float:
    """Quanto si perde a far suonare due gruppi di parti sullo stesso canale (vedi share_channels)."""
    cost = (abs(a["pan"] - b["pan"]) + abs(a["reverb"] - b["reverb"]) / 2 + abs(a["chorus"] - b["chorus"]) / 2) / 127
    cost += 2.0 * (a["moving"] + b["moving"]) + 0.01 * (len(a["tracks"]) + len(b["tracks"]))
    if a["program"] != b["program"]:             # un altro strumento: solo se non c'e' altro, e che gli somigli
        cost += 20 + abs(a["program"] - b["program"]) / 2 + (0 if _timbre(a["program"]) == _timbre(b["program"]) else 100)
        cost += 50.0 * min(a["notes"], b["notes"]) / total       # cambia suono la parte che suona meno: che siano poche note
    elif a["bank"] != b["bank"]:
        cost += 10
    return cost


def share_channels(mid) -> List[dict]:
    """Un MIDI su piu' «porte» (oltre 15 parti melodiche) riscritto sui 16 canali che il lettore dell'app sa suonare.

    FluidSynth ignora le porte: le parti in piu' finivano sui canali delle prime e ne cambiavano lo strumento. Qui
    dividono il canale le parti con lo stesso strumento, a partire da quelle che si somigliano di piu' (posizione stereo,
    riverbero, niente automazioni); solo se gli strumenti diversi sono piu' di 15 uno suona con quello piu' vicino. Dentro
    un canale il volume (CC 7 e 11) di ogni parte passa nella velocity delle sue note, posizione e riverbero sono la
    media, e una nota che due parti fanno insieme suona una volta sola, piu' forte. Le tracce restano tutte, con i loro
    nomi e la loro durata. Torna le parti che suonano con un altro strumento: [{"name", "program", "as"}]."""
    import mido
    groups = []
    for index, track in enumerate(mid.tracks):
        events, t = [], 0
        for m in track:
            t += m.time
            if m.type != "midi_port":
                events.append((t, m))
        track[:] = _delta(events)
        if not any(m.type == "note_on" and m.velocity and m.channel != 9 for _, m in events):
            continue                             # la batteria sta sempre sul canale 10
        first = {}
        moving = 0
        for t, m in events:
            if m.type == "control_change":
                if m.control in (7, 10, 11, 64) and (m.control in first or m.control == 64):
                    moving = 1
                first.setdefault(m.control, m.value)
            elif m.type == "pitchwheel":
                moving = 1
        groups.append({"tracks": [index], "program": next((m.program for _, m in events if m.type == "program_change"), 0),
                       "bank": first.get(0, 0), "pan": first.get(10, 64), "reverb": first.get(91, 0), "chorus": first.get(93, 0),
                       "moving": moving, "notes": sum(m.type == "note_on" and m.velocity > 0 for _, m in events)})
    # le tracce senza note (mute, vuote) non occupano un canale
    playing = {i for g in groups for i in g["tracks"]}
    for index, track in enumerate(mid.tracks):
        if index not in playing and not any(getattr(m, "channel", None) == 9 for m in track):
            events, t = [], 0
            for m in track:
                t += m.time
                if m.is_meta:
                    events.append((t, m))
            track[:] = _delta(events)
    programs = {i: g["program"] for g in groups for i in g["tracks"]}
    total = max(1, sum(g["notes"] for g in groups))
    while len(groups) > len(MELODIC_CHANNELS):
        _, i, j = min((_merge_cost(a, b, total), i, j) for i, a in enumerate(groups) for j, b in enumerate(groups[:i]))
        a, b = sorted((groups.pop(i), groups.pop(j)), key=lambda g: (-g["notes"], g["tracks"]))
        na, nb = len(a["tracks"]), len(b["tracks"])
        merged = {k: round((a[k] * na + b[k] * nb) / (na + nb)) for k in ("pan", "reverb", "chorus")}
        groups.append({"tracks": sorted(a["tracks"] + b["tracks"]), "program": a["program"], "bank": a["bank"],
                       "moving": max(a["moving"], b["moving"]), "notes": a["notes"] + b["notes"], **merged})
    groups.sort(key=lambda g: g["tracks"])
    replaced = []
    for channel, group in zip(MELODIC_CHANNELS, groups):
        if len(group["tracks"]) > 1:
            _join_parts(mid, group)
            replaced += [{"name": mid.tracks[i].name, "program": programs[i], "as": group["program"]}
                         for i in group["tracks"] if programs[i] != group["program"]]
        for i in group["tracks"]:
            for m in mid.tracks[i]:
                if vars(m).get("channel", 9) != 9:
                    vars(m)["channel"] = channel
    return replaced


def _delta(events) -> list:
    """Da [(tick assoluto, messaggio)] in ordine ai messaggi con i tempi relativi."""
    out, last = [], 0
    for t, m in events:
        vars(m)["time"] = t - last               # i messaggi sono quelli appena letti dal file: si cambiano sul posto,
        out.append(m)                            # senza i controlli di mido (sul telefono sarebbero secondi)
        last = t
    return out


def _join_parts(mid, group: dict) -> None:
    """Le parti di un gruppo di share_channels, riscritte per stare sullo stesso canale."""
    import mido
    rest, notes, loudest = {}, [], 1.0
    for index in group["tracks"]:
        level = {7: 100, 11: 127}
        open_notes, keep, t = {}, [], 0
        for m in mid.tracks[index]:
            t += m.time
            if m.type == "note_on" and m.velocity:
                volume = level[7] * level[11] / 127
                loudest = max(loudest, volume)
                note = {"start": t, "end": t, "pitch": m.note, "level": m.velocity * volume, "track": index, "on": m, "off": None}
                open_notes.setdefault(m.note, []).append(note)
                notes.append(note)
            elif m.type in ("note_on", "note_off"):
                if open_notes.get(m.note):
                    open_notes[m.note].pop(0).update(end=t, off=m)
            elif m.type == "control_change" and m.control in level:
                level[m.control] = m.value
            elif not (m.type == "program_change" or (m.type == "control_change" and m.control in (0, 10, 91, 93))):
                keep.append((t, 1, m))
        for left in open_notes.values():
            for note in left:
                note["end"] = t
        rest[index] = keep
    volume = max(1, min(127, round(loudest)))
    # la stessa altezza su un canale suona una volta: insieme si sommano; se una riattacca l'altra finisce li', ma una
    # nota tenuta molto piu' forte copre quella piano e resta
    near = max(1, mid.ticks_per_beat // 48)
    last, sounding = {}, []
    for note in sorted(notes, key=lambda n: (n["start"], n["track"])):
        before = last.get(note["pitch"])
        if before and before["end"] > note["start"]:
            if note["start"] - before["start"] <= near:
                before["level"] = (before["level"] ** 4 + note["level"] ** 4) ** 0.25
                before["end"] = max(before["end"], note["end"])
                continue
            if note["level"] < before["level"] / 2:
                before["end"] = max(before["end"], note["end"])
                continue
            note["end"] = max(note["end"], before["end"])
            before["end"] = note["start"]
        last[note["pitch"]] = note
        sounding.append(note)
    head, channel = group["tracks"][0], notes[0]["on"].channel
    for note in sounding:
        vars(note["on"])["velocity"] = max(1, min(127, round(note["level"] / volume)))
        off = note["off"] or mido.Message("note_off", note=note["pitch"], velocity=0, channel=channel)
        rest[note["track"]] += [(note["start"], 2, note["on"]), (note["end"], 0, off)]
    setup = [mido.Message("control_change", control=0, value=group["bank"], channel=channel)] if group["bank"] else []
    setup += [mido.Message("program_change", program=group["program"], channel=channel)]
    setup += [mido.Message("control_change", control=cc, value=value, channel=channel)
              for cc, value in ((7, volume), (10, group["pan"]), (91, group["reverb"]), (93, group["chorus"])) if value or cc < 90]
    for index in group["tracks"]:
        events = sorted(rest[index], key=lambda e: (e[0], e[2].type == "end_of_track", e[1]))
        first = [(0, -1, m) for m in setup] if index == head else []
        mid.tracks[index][:] = _delta([(t, m) for t, _, m in first + events])


class Engine:
    def __init__(self):
        self.project = None
        self.text = ""
        self.timings: Dict[str, float] = {}
        self._shared = None                      # il MIDI di un brano con tante parti, gia' sui 16 canali
        self.replaced: List[dict] = []           # le parti che li' suonano con un altro strumento

    # ------------------------------------------------------------ lettura

    def load(self, text: str, name: str = "Brano") -> dict:
        from core.instruments import sound_bank
        from core.project_io import parse_project_text
        t0 = time.perf_counter()
        self.project = parse_project_text(text, name)
        self._midi = None
        self._shared = None
        self._length = None
        self.text = text
        self.timings = {"parse_s": time.perf_counter() - t0}
        tracks = [{"name": t.name, "instrument": t.instrument_name,
                   "percussion": bool(t.instrument.is_percussion),
                   "program": int(getattr(t.instrument, "gm_program", 0) or 0),
                   "bank": sound_bank(t.instrument),
                   "volume": int(getattr(t, "volume", 100) or 0)}
                  for t in self.project.tracks if not t.is_audio]
        return {"name": name, "tracks": tracks, "bpm": self.project.tempo_bpm}

    # ------------------------------------------------------------ MIDI

    def _base_midi(self) -> bytes:
        """Il MIDI del brano com'e' scritto. L'esportazione si fa una volta
        sola per brano."""
        if getattr(self, "_midi", None) is None:
            from core.midi_export import export_project_to_midi
            t0 = time.perf_counter()
            # un file temporaneo del sistema (/tmp non esiste su Windows)
            import os
            import tempfile
            fd, path = tempfile.mkstemp(suffix=".mid")
            os.close(fd)
            try:
                export_project_to_midi(self.project, path)
                with open(path, "rb") as f:
                    self._midi = f.read()
            finally:
                os.remove(path)
            self.timings["midi_s"] = time.perf_counter() - t0
        return self._midi

    def midi_bytes(self, transpose: int = 0, muted: Iterable[str] = (), metronome: bool = False,
                   banks: Optional[Dict[str, int]] = None, sends: Optional[Dict[str, Dict[str, int]]] = None) -> bytes:
        """Il brano in MIDI, come lo suona il lettore dell'app.

        'transpose': le note non percussive si spostano di tanti semitoni.
        La trasposizione si fa sulle note del MIDI e non con transpose=N
        davanti al testo delle tracce: i box degli esempi cominciano con
        reset: e hanno un loro transpose= (es. il sax di jazz_aaba.st,
        un'ottava sotto), che annullerebbero quello aggiunto. Le percussioni
        stanno sempre sul canale 10 (st_language.midi.assign_channels) e
        non si toccano.

        'muted': i nomi delle tracce da non sentire (mute, o le altre quando
        una e' in solo): le loro note spariscono, il resto della traccia
        (strumento, controlli) resta, cosi' riattivarla a meta' suona giusto.

        'metronome': un click sul canale 10 a ogni battito, piu' forte
        sul primo della battuta (con la metrica del brano).

        'banks': {nome della traccia: banco}: all'inizio delle sue note un
        «Bank Select» (CC 0) sceglie quel banco. E' come un brano suona con un
        SoundFont per traccia: ogni SoundFont caricato oltre al predefinito ha
        un suo scostamento di banco (setSFontBankOffset) e il banco della
        traccia punta ai suoi suoni. Le percussioni non si toccano.

        'sends': {nome della traccia: {controller: valore}}: l'invio al riverbero
        (CC 91) e al chorus (CC 93) di FluidSynth, per gli effetti di traccia che
        l'app puo' fare (vedi effects_plan)."""
        base = self._base_midi()
        self.replaced = []
        muted = set(muted)
        banks = {name: int(bank) for name, bank in (banks or {}).items() if int(bank) > 0}
        sends = {name: {int(cc): int(v) for cc, v in ccs.items()} for name, ccs in (sends or {}).items() if ccs}
        plain = not transpose and not muted and not metronome and not banks and not sends
        crowded = b"\xff\x21\x01" in base       # le porte MIDI: piu' di 15 parti melodiche
        if plain and not crowded:
            return base
        if plain and self._shared is not None:
            self.replaced = self._shared[1]
            return self._shared[0]
        import mido
        from st_language.instruments import DRUM_MIDI_CHANNEL
        t0 = time.perf_counter()
        mid = mido.MidiFile(file=io.BytesIO(base))
        for track in mid.tracks:
            silent = track.name in muted
            kept = []
            carry = 0
            if track.name in banks or track.name in sends:
                channels = sorted({m.channel for m in track if hasattr(m, "channel") and m.channel != DRUM_MIDI_CHANNEL})
                if track.name in banks:
                    kept += [mido.Message("control_change", channel=ch, control=0, value=min(127, banks[track.name]), time=0)
                             for ch in channels]
                for cc, value in sorted(sends.get(track.name, {}).items()):
                    kept += [mido.Message("control_change", channel=ch, control=cc, value=max(0, min(127, value)), time=0)
                             for ch in channels]
            for msg in track:
                if msg.type in ("note_on", "note_off", "polytouch"):
                    if silent:
                        carry += msg.time
                        continue
                    if transpose and msg.channel != DRUM_MIDI_CHANNEL:
                        msg = msg.copy(note=min(127, max(0, msg.note + int(transpose))))
                if carry:
                    msg = msg.copy(time=msg.time + carry)
                    carry = 0
                kept.append(msg)
            track[:] = kept
        if crowded:
            self.replaced = share_channels(mid)
        if metronome:
            mid.tracks.append(self._metronome_track(mid))
        out = io.BytesIO()
        mid.save(file=out)
        if plain:
            self._shared = (out.getvalue(), self.replaced)
        self.timings["render_s"] = time.perf_counter() - t0
        return out.getvalue()

    # ------------------------------------------------------------ effetti

    # Gli effetti che l'app sa fare con il Web Audio, sul mix finale (catena master)
    FX_MASTER = ("eq", "compressore", "limiter", "volume", "passa_alto", "passa_basso", "delay", "riverbero", "chorus")

    def effects_plan(self) -> dict:
        """Gli effetti del brano che l'app puo' sentire, dato che tutte le tracce escono
        mischiate da un solo sintetizzatore:
        - master: la catena master, in ordine, con gli effetti che il Web Audio sa fare
          (EQ, compressore, limiter, volume, filtri, delay, riverbero, chorus);
        - reverb, sends: il riverbero (e il chorus) di traccia diventano l'invio al riverbero
          (CC 91) e al chorus (CC 93) di FluidSynth, un riverbero condiviso con la stanza, lo
          smorzamento e l'ampiezza medi dei riverberi del brano;
        - ignored: i tipi di effetto che non si sentono (amplificatore, NAM, plugin, e quelli di
          traccia che non sono riverbero o chorus), perche' le tracce non escono separate."""
        from core import effects as fx
        project = self.project
        master, ignored = [], set()
        for e in project.master_effects:
            if not e.enabled:
                continue
            if e.kind in self.FX_MASTER:
                params = fx.clamp_params(e.kind, e.params)
                item = {"kind": e.kind, "params": params}
                if e.kind == "delay":
                    item["seconds"] = fx.delay_seconds(params, project.tempo_bpm)
                master.append(item)
            else:
                ignored.add(e.kind)
        sends: Dict[str, Dict[str, int]] = {}
        rooms, damps, widths = [], [], []
        for track in project.tracks:
            if track.is_audio:
                continue
            for e in track.effects:
                if not e.enabled:
                    continue
                params = fx.clamp_params(e.kind, e.params) if e.kind in fx.EFFECT_KINDS else {}
                if e.kind == "riverbero":
                    sends.setdefault(track.name, {})["91"] = min(127, round(params["mix"] / 100 * 127 * 2.5))
                    rooms.append(params["stanza"]); damps.append(params["smorzamento"]); widths.append(params["ampiezza"])
                elif e.kind == "chorus":
                    sends.setdefault(track.name, {})["93"] = min(127, round(params["mix"] / 100 * 127))
                else:
                    ignored.add(e.kind)
        average = lambda values: sum(values) / len(values) / 100 if values else 0.0
        reverb = {"room": round(average(rooms), 3), "damp": round(average(damps), 3), "width": round(average(widths), 3),
                  "level": 0.9} if rooms else None
        return {"master": master, "reverb": reverb, "sends": sends, "ignored": sorted(ignored)}

    def effects_plan_json(self) -> str:
        import json
        return json.dumps(self.effects_plan())

    def _metronome_track(self, mid):
        import mido
        from st_language.instruments import DRUM_MIDI_CHANNEL
        tpb = mid.ticks_per_beat
        end = self.length_beats()
        bars = set(self.bar_list())
        track = mido.MidiTrack([mido.MetaMessage("track_name", name="Metronomo", time=0)])
        clicks = sorted({float(b) for b in range(int(math.ceil(end)))} | {b for b in bars if b < end})
        last = 0
        for beat in clicks:
            tick = round(beat * tpb)
            accent = beat in bars
            note = 76 if accent else 77        # Hi / Low Wood Block (GM)
            track.append(mido.Message("note_on", channel=DRUM_MIDI_CHANNEL, note=note,
                                      velocity=110 if accent else 75, time=tick - last))
            track.append(mido.Message("note_off", channel=DRUM_MIDI_CHANNEL, note=note,
                                      velocity=0, time=tpb // 8))
            last = tick + tpb // 8
        return track

    # ------------------------------------------------------------ partitura

    def musicxml(self, track_names: Optional[Iterable[str]] = None) -> str:
        """La partitura in MusicXML (st_language.musicxml, la stessa della
        vista Partitura di SoundText): le tracce udibili, oppure solo
        quelle nominate, nell'ordine del file. La impagina verovio nella
        pagina (mobile/score-worker.js)."""
        from core.musicxml_export import project_to_musicxml
        t0 = time.perf_counter()
        tracks = [t for t in self.project.audible_tracks() if not t.is_audio]
        if track_names is not None:
            wanted = set(track_names)
            tracks = [t for t in self.project.tracks if t.name in wanted and not t.is_audio]
        xml = project_to_musicxml(self.project, tracks=tracks)
        self.timings["musicxml_s"] = time.perf_counter() - t0
        return xml

    # ------------------------------------------------------------ linea del tempo

    def length_beats(self) -> float:
        """Dove finisce il brano, in battiti: l'ultimo evento del MIDI."""
        if getattr(self, "_length", None) is None:
            import mido
            mid = mido.MidiFile(file=io.BytesIO(self._base_midi()))
            ticks = max((sum(m.time for m in t) for t in mid.tracks), default=0)
            self._length = ticks / mid.ticks_per_beat
        return self._length

    def bar_list(self) -> List[float]:
        """L'inizio di ogni battuta fino alla fine del brano, in battiti,
        con la metrica del brano (cambi e levare compresi)."""
        from st_language.notation import bar_starts
        end = self.length_beats()
        out = []
        for start in bar_starts(self.project.time_sig, self.project.metrica_changes, self.project.pickup):
            start = float(start)
            if start >= end - 1e-9 and out:
                break
            out.append(start)
            if len(out) > 100000:
                break
        return out

    def timeline(self) -> dict:
        """Lunghezza e battute, per la barra di avanzamento e il loop A-B."""
        return {"length": self.length_beats(), "bars": self.bar_list()}

    # ------------------------------------------------------------ evidenziazione

    def highlight_spans(self) -> List[Tuple[int, int, int, float, float, int]]:
        """(traccia, char_start, char_end, beat_start, beat_durata, livello)
        nel testo del file: livello 0 per i token di un box o di una traccia,
        poi +1 per ogni pattern in cui si scende. Uno span che ha figli
        (un %Nome) resta, con un livello minore dei figli."""
        from core.notation import compute_token_spans
        t0 = time.perf_counter()
        project = self.project
        text = self.text
        blocks = file_blocks(text)
        pattern_body = {}
        for b in blocks:
            m = RE_PATTERN_HDR.match(b["header"])
            if m:
                pattern_body[m.group(1)] = (b["start"], b["end"])
        tracks = [t for t in project.tracks if not t.is_audio]
        index = {t.name: i for i, t in enumerate(tracks)}
        meter = project.meter()
        cache: Dict[tuple, list] = {}

        def spans_of(start: int, end: int, octave: int, origin: float = 0.0):
            key = (start, end, octave, origin)
            if key not in cache:
                body = _blank_comments(text[start:end])
                try:
                    cache[key] = compute_token_spans(body, project.patterns, default_octave=octave,
                                                     meter=meter, origin_beat=origin)
                except Exception:
                    cache[key] = []
            return cache[key]

        out = []

        def walk(track_i: int, start: int, end: int, octave: int, base: float, depth: int,
                 origin: float = 0.0, limit: Optional[float] = None):
            for cs, ce, b0, dur in spans_of(start, end, octave, origin):
                if limit is not None and b0 >= limit:
                    break
                out.append((track_i, start + cs, start + ce, base + b0, dur, depth))
                m = RE_PATTERN_REF.match(text[start + cs:start + ce])
                if m and m.group(1) in pattern_body and depth < MAX_DEPTH:
                    ps, pe = pattern_body[m.group(1)]
                    walk(track_i, ps, pe, octave, base + b0, depth + 1, limit=dur)

        for b in blocks:
            header = b["header"]
            if b["end"] <= b["start"] or RE_PATTERN_HDR.match(header):
                continue
            m = RE_BOX_HDR.match(header)
            if m:
                name, beat = m.group(1), float(m.group(2))
            else:
                name, beat = self._track_of_header(header, index), 0.0
            if name not in index:
                continue
            track = tracks[index[name]]
            walk(index[name], b["start"], b["end"], track.instrument.default_octave, beat, 0, origin=beat)
        out.sort(key=lambda s: (s[0], s[3], s[5]))
        self.timings["spans_s"] = time.perf_counter() - t0
        return out

    @staticmethod
    def _track_of_header(header: str, index: Dict[str, int]) -> Optional[str]:
        """Il nome della traccia di un'intestazione "Traccia Nome [Strumento]:"
        o della forma breve "Nome:"."""
        head = header[:-1].strip()
        for prefix in ("Traccia ", "Track "):
            if head.startswith(prefix):
                head = head[len(prefix):]
        head = re.sub(r"\s*\[[^\]]*\]$", "", head).strip()
        return head if head in index else None


# ------------------------------------------------------------ controlli del testo

# Intestazioni che hanno la forma corta "Nome:" ma non sono tracce
_OTHER_HEADER_NAMES = ("RE_AMBIENTE", "RE_AUDIO_HDR", "RE_COMPOSER", "RE_CONVERSION_HDR", "RE_EFFECTS_HDR",
                       "RE_INSTRUMENT_HDR", "RE_KEY_LIST_HDR", "RE_LYRICIST", "RE_MASTER", "RE_MASTER_CHAIN_HDR",
                       "RE_METRICA_LIST_HDR", "RE_MIXER_HDR", "RE_SYNTH_HDR", "RE_TEMPO_LIST_HDR", "RE_TITLE")

# Categorie dei colori: quelle di core.syntax piu' "header" (intestazioni e
# righe di impostazioni del file, fuori dalla notazione).
def _names(names: List[str], most: int = 4) -> str:
    return ", ".join(names[:most]) + (", …" if len(names) > most else "")


def _unheard_effects(project) -> List[str]:
    """I tipi di effetto del brano che l'app non sa fare (vedi Engine.effects_plan)."""
    e = Engine()
    e.project = project
    return e.effects_plan()["ignored"]


def _unsupported_warnings(text: str, project, warn, tr) -> None:
    """Un avviso per ogni genere di parte che l'app non suona, sul primo
    blocco che la scrive: strumenti SFZ o plugin (suonano col SoundFont
    General MIDI), effetti e catena master, tracce audio. Il file le
    conserva com'erano (l'app modifica solo il testo cambiato)."""
    import st_language.stfile as stfile
    first = {}
    for b in file_blocks(text):
        header = b["header"]
        if stfile.RE_SYNTH_HDR.match(header):
            kind = "synth"
        elif stfile.RE_EFFECTS_HDR.match(header) or stfile.RE_MASTER_CHAIN_HDR.match(header):
            kind = "effects"
        elif stfile.RE_AUDIO_HDR.match(header):
            kind = "audio"
        else:
            continue
        first.setdefault(kind, (b["hstart"], b["hstart"] + len(header)))
    synth = [t.name for t in project.tracks if t.synth and not t.is_audio]
    effects = [t.name for t in project.tracks if t.effects]
    audio = [t.name for t in project.tracks if t.is_audio]
    if synth:
        start, end = first.get("synth", (0, 0))
        warn(start, end, "unsupported",
             tr("Strumenti SFZ o plugin ({tracks}): nell'app suonano con il SoundFont General MIDI.",
                tracks=_names(synth)))
    if effects or project.master_effects:
        kinds = _unheard_effects(project)
        if kinds:
            start, end = first.get("effects", (0, 0))
            warn(start, end, "unsupported",
                 tr("Effetti che nell'app non si sentono: {kinds}. Il file li conserva come sono.", kinds=", ".join(kinds)))
    programs = {(t.instrument.gm_program, t.synth) for t in project.tracks if not t.is_audio and not t.instrument.is_percussion}
    if len(programs) > len(MELODIC_CHANNELS):    # piu' strumenti diversi dei canali: qualcuno suona con uno vicino
        e = Engine()
        e.project = project
        e.midi_bytes()
        if e.replaced:
            warn(0, 0, "unsupported",
                 tr("L'app suona al massimo {n} strumenti diversi insieme: {tracks} suonano con uno simile.",
                    n=len(MELODIC_CHANNELS), tracks=_names([r["name"] for r in e.replaced])))
    if audio:
        start, end = first.get("audio", (0, 0))
        warn(start, end, "unsupported",
             tr("Tracce audio ({tracks}): nell'app non suonano; il file le conserva come sono.",
                tracks=_names(audio)))


def syntax_categories() -> list:
    from core.syntax import CATEGORIES
    return list(CATEGORIES) + ["header"]


def check_text(text: str, name: str = "Brano") -> dict:
    """I controlli del testo per l'editor, sul file intero:

    - syntax: colori, terne piatte (inizio, lunghezza, categoria) con la
      categoria come indice di syntax_categories(); la notazione si colora
      con core.syntax (come l'editor di SoundText), il resto del file solo
      nei commenti e nelle intestazioni;
    - voices: sfondi delle voci { ; }, terne (inizio, lunghezza, voce);
    - warnings: avvisi {start, end, kind, message}: "error" (il testo di un
      box, di una traccia o di un pattern non si legge), "bar", "anchor",
      "lyric"... (core.notation.notation_warnings, come SoundText),
      "ignored" (blocco "Nome:" di uno strumento sconosciuto, che il
      lettore dei file salta senza dirlo), "file" (Project.file_warnings);
    - blocks: tracce, box e pattern per il menu "Vai a" {start, label, kind};
      tracce e box dicono anche se sono di percussioni (percussion).
    Le posizioni sono indici di carattere nel testo."""
    import st_language.stfile as stfile
    from core.i18n import tr
    from core.notation import comment_spans, notation_warnings, validate_track_text
    from core.project_io import parse_project_text
    from core.syntax import LineState, line_spans
    from st_language.instruments import suggest_instrument

    categories = {c: i for i, c in enumerate(syntax_categories())}
    out = {"syntax": [], "voices": [], "warnings": [], "blocks": [], "error": ""}
    try:
        project = parse_project_text(text, name)
    except Exception as e:                     # il file intero non si legge
        project = None
        out["error"] = str(e)
    _last_check.update(text=text, project=project)
    patterns = project.patterns if project else {}
    tracks = [t for t in project.tracks if not t.is_audio] if project else []
    index = {t.name: i for i, t in enumerate(tracks)}
    meter = project.meter() if project else None
    other_headers = [getattr(stfile, n) for n in _OTHER_HEADER_NAMES if hasattr(stfile, n)]

    def warn(start, end, kind, message):
        out["warnings"].append({"start": start, "end": end, "kind": kind, "message": message})

    # che cos'e' ogni blocco
    notation = []           # (blocco, traccia o None, ottava, battito d'inizio, avvisi di battuta?)
    for b in file_blocks(text):
        header, hstart = b["header"], b["hstart"]
        hend = hstart + len(header)
        m = RE_PATTERN_HDR.match(header)
        if m:
            notation.append((b, None, 4, 0.0, False))
            out["blocks"].append({"start": hstart, "label": "%" + m.group(1), "kind": "pattern"})
            continue
        m = RE_BOX_HDR.match(header)
        if m:
            track_name = m.group(1)
            title = re.search(r'"([^"]*)"', header)
            track = tracks[index[track_name]] if track_name in index else None
            notation.append((b, track, track.instrument.default_octave if track else 4, float(m.group(2)),
                             track is not None))
            out["blocks"].append({"start": hstart, "label": f"{track_name} · {title.group(1) if title else ''}",
                                  "kind": "box",
                                  "percussion": bool(track and track.instrument.is_percussion)})
            if track is None and project:
                warn(hstart, hend, "ignored",
                     tr("Il box è della traccia «{track}», che nel brano non c'è.", track=track_name))
            continue
        if any(rx.match(header) for rx in other_headers):
            continue
        track_name = Engine._track_of_header(header, index)
        if track_name is not None:
            track = tracks[index[track_name]]
            notation.append((b, track, track.instrument.default_octave, 0.0, True))
            out["blocks"].append({"start": hstart, "label": track_name, "kind": "track",
                                  "percussion": bool(track.instrument.is_percussion)})
        elif project and stfile.RE_TRACK_HDR.match(header) and not stfile.RE_TRACK_HDR_EXPLICIT.match(header):
            # "Basso:": una traccia di uno strumento che non si conosce
            instrument = stfile.RE_TRACK_HDR.match(header).group(1)
            message = tr("«{header}» viene ignorato: «{instrument}» non è uno strumento noto.",
                         header=header, instrument=instrument)
            suggestion = suggest_instrument(instrument)
            if suggestion:
                message += " " + tr("Forse intendevi «{suggestion}»?", suggestion=suggestion)
            # da st-language 2.12.2 lo dice gia' il lettore dei file (avviso "file", qui sotto)
            if text.count("\n", 0, hstart) + 1 not in {line for line, _m in project.file_warnings}:
                warn(hstart, hend, "ignored", message)

    # parti del file che l'app non suona (restano nel file come sono)
    if project:
        _unsupported_warnings(text, project, warn, tr)

    # avvisi del lettore dei file (strumenti sconosciuti nelle intestazioni esplicite...)
    if project:
        line_starts = [0] + [i + 1 for i, ch in enumerate(text) if ch == "\n"]
        for line, message in project.file_warnings:
            if 1 <= line <= len(line_starts):
                start = line_starts[line - 1]
                end = text.find("\n", start)
                warn(start, end if end >= 0 else len(text), "file", message)

    # notazione: errori, avvisi e colori
    bodies = []
    for b, track, octave, beat, bar_checks in notation:
        start, end = b["start"], b["end"]
        if end <= start:
            continue
        bodies.append((start, end))
        body = _blank_comments(text[start:end])
        if not body.strip():
            continue
        errors = set()
        ok, msg = validate_track_text(body, patterns, default_octave=octave, meter=meter)
        pattern = RE_PATTERN_HDR.match(b["header"])
        if not ok and pattern and project and pattern.group(1) not in patterns:
            pass                    # un pattern che non si legge: lo dice gia' il lettore dei file (avviso "file", qui sopra)
        elif not ok:
            warn(b["hstart"], b["hstart"] + len(b["header"]), "error", msg)
        elif bar_checks and project:
            for issue in notation_warnings(body, patterns, project.time_sig, project.metrica_changes,
                                           start_beat=beat, default_octave=octave, pickup=project.pickup,
                                           key=project.key, key_changes=project.key_changes):
                warn(start + issue.char_start, start + issue.char_end, issue.kind, issue.message)
                errors.add(start + issue.char_start)
        state = LineState()
        pos = start
        for line in text[start:end].split("\n"):
            line_errors = [e - pos for e in errors if pos <= e < pos + len(line)]
            spans, voices, state = line_spans(line, state, line_errors)
            for s0, length, category in spans:
                out["syntax"] += [pos + s0, length, categories[category]]
            run = None
            for i, v in enumerate(voices + [None]):
                if run is not None and (v != run[1]):
                    out["voices"] += [pos + run[0], i - run[0], run[1]]
                    run = None
                if v is not None and run is None:
                    run = (i, v)
            pos += len(line) + 1

    # fuori dalla notazione: commenti e intestazioni
    bodies.sort()
    pos = 0
    body_i = 0
    for line in text.split("\n"):
        while body_i < len(bodies) and bodies[body_i][1] < pos:
            body_i += 1
        inside = body_i < len(bodies) and bodies[body_i][0] <= pos <= bodies[body_i][1]
        if not inside:
            comments = comment_spans(line)
            for s0, e0 in comments:
                out["syntax"] += [pos + s0, e0 - s0, categories["comment"]]
            code_end = comments[0][0] if comments else len(line)
            code = line[:code_end].rstrip()
            if code and line[:1] not in (" ", "\t"):
                out["syntax"] += [pos, len(code), categories["header"]]
        pos += len(line) + 1
    out["warnings"].sort(key=lambda w: w["start"])
    return out


# Il brano dell'ultimo controllo: il completamento, che si chiede a ogni
# tasto, usa i suoi pattern e strumenti invece di rileggere il file.
_last_check = {"text": None, "project": None}


def _project_for(text: str):
    from core.project_io import parse_project_text
    if _last_check["project"] is None or _last_check["text"] is None:
        try:
            _last_check.update(text=text, project=parse_project_text(text, "Brano"))
        except Exception:
            return None
    return _last_check["project"]


def _instrument_at(text: str, pos: int, project):
    """Lo strumento del blocco (box o traccia) in cui sta 'pos', None in un
    pattern o fuori dalla notazione."""
    if project is None:
        return None
    tracks = {t.name: t for t in project.tracks if not t.is_audio}
    for b in file_blocks(text):
        if b["hstart"] <= pos <= b["end"]:
            m = RE_BOX_HDR.match(b["header"])
            name = m.group(1) if m else Engine._track_of_header(b["header"], {n: 0 for n in tracks})
            return tracks[name].instrument if name in tracks else None
    return None


def complete(text: str, pos: int) -> dict:
    """I suggerimenti per la parola che finisce in 'pos', come l'editor di
    SoundText (core.completion): {start, end, items: [{text, label}]}; la
    parola da sostituire e' text[start:end]."""
    from core.completion import completions_for_word, current_word_bounds
    start, end = current_word_bounds(text, pos)
    word = text[start:end]
    project = _project_for(text)
    try:
        items = completions_for_word(word, patterns=project.patterns if project else {},
                                     instrument=_instrument_at(text, pos, project), text_before=text[:start])
    except Exception:
        items = []
    return {"start": start, "end": end,
            "items": [{"text": str(c), "label": getattr(c, "label", str(c))} for c in items[:20]]}


def transforms() -> list:
    """Le funzioni sui pattern per la barra musicale: nome nella lingua
    dell'interfaccia, argomenti e spiegazione."""
    from core.completion import _italian
    from st_language.transform import list_transforms
    italian = _italian()
    out = []
    for t in list_transforms():
        args = [a["name"] for a in t["arguments"] if a["required"]] or [a["name"] for a in t["arguments"]][:1]
        name = t["alias"] if italian else t["name"]
        # pronta da aggiungere a un richiamo: gli argomenti obbligatori con
        # il loro valore iniziale (Trasforma nell'app)
        values = [str(a["default"]).strip("'") if a["default"] is not None else a["name"]
                  for a in t["arguments"] if a["required"]]
        values = [v if not v.startswith("2") or a["type"] != "note_value" else "'" + v
                  for v, a in zip(values, [a for a in t["arguments"] if a["required"]])]
        out.append({"call": f".{name}({','.join(args)})" if args else f".{name}", "help": t["help"],
                    "ready": f".{name}({','.join(values)})" if values else f".{name}"})
    return out


# ------------------------------------------------------------ trasforma (fase 2)
#
# La finestra Trasforma di SoundText (gui/transform_dialog.py) nell'app: il
# richiamo di pattern sotto il cursore, la catena di funzioni passo per
# passo, le note che suona nel suo punto del brano (core.transform_preview,
# come l'anteprima del computer), il MIDI e il MusicXML di prima e di dopo
# per ascoltarli e vederli, e la sostituzione nel testo (anche scritta nota
# per nota, «Congela la trasformazione»).

def _notation_block_at(text: str, pos: int, project):
    """(blocco, strumento, battito d'inizio) del box, della traccia o del
    pattern che contiene 'pos'; None fuori dalla notazione."""
    from core.instruments import get_instrument
    index = {t.name: i for i, t in enumerate(project.tracks)}
    for b in file_blocks(text):
        if not (b["start"] <= pos <= max(b["end"], b["start"])):
            continue
        m = RE_BOX_LINE.match(b["header"])
        if m and m.group(1) in index:
            return b, project.tracks[index[m.group(1)]].instrument, float(m.group(3))
        if RE_PATTERN_HDR.match(b["header"]):
            return b, get_instrument("Piano"), 0.0
        name = Engine._track_of_header(b["header"], index)
        if name is not None:
            return b, project.tracks[index[name]].instrument, 0.0
    return None


def _project_midi(project) -> bytes:
    import os
    import tempfile
    from core.midi_export import export_project_to_midi
    fd, path = tempfile.mkstemp(suffix=".mid")
    os.close(fd)
    try:
        export_project_to_midi(project, path, only_audible=False)
        with open(path, "rb") as f:
            return f.read()
    finally:
        os.remove(path)


def transform_at(text: str, pos: int) -> Optional[dict]:
    """Il richiamo di pattern sotto il cursore: {start, end, token,
    pattern}, oppure None."""
    from core.project_io import parse_project_text
    from core.transform_preview import reference_at
    from st_language.transform import parse_reference
    try:
        project = parse_project_text(text, "Brano")
    except Exception:
        return None
    found = _notation_block_at(text, pos, project)
    if found is None:
        return None
    block = found[0]
    body = text[block["start"]:block["end"]]
    ref = reference_at(body, pos - block["start"], with_functions=False)
    if ref is None:
        return None
    start, end, token = ref
    try:
        pattern = parse_reference(token).pattern
    except Exception:
        return None
    return {"start": block["start"] + start, "end": block["start"] + end, "token": token, "pattern": pattern}


def transform_preview(text: str, pos: int, token: str) -> dict:
    """L'anteprima di 'token' al posto del richiamo sotto il cursore:
    {token (scritto nella lingua dell'interfaccia), stages: [[passo, note]],
    notation, warnings, error, midi_before, midi_after (base64), xml_before,
    xml_after}. Con un richiamo non valido c'e' solo 'error'."""
    import base64
    from core.i18n import current_language
    from core.musicxml_export import project_to_musicxml
    from core.project_io import parse_project_text
    from core.transform_preview import expansion, preview_notation, preview_project, reference_point, stage_lines
    from st_language.notation import NotationError
    from st_language.transform import format_reference, parse_reference
    ref = transform_at(text, pos)
    if ref is None:
        from core.i18n import tr
        return {"error": tr("Metti il cursore su un richiamo di pattern (%Nome).")}
    project = parse_project_text(text, "Brano")
    block, instrument, origin = _notation_block_at(text, pos, project)
    body = text[block["start"]:block["end"]]
    point = reference_point(body, ref["start"] - block["start"], project.patterns, instrument, project.meter(), origin)
    out = {"start": ref["start"], "end": ref["end"], "pattern": ref["pattern"], "position": point.position}
    try:
        written = format_reference(parse_reference(token.strip()), italian=current_language() == "it")
        result = expansion(written, project, point, instrument)
        out.update(token=written, stages=[list(x) for x in stage_lines(written, result)],
                   notation=preview_notation(written, project, point, instrument),
                   warnings=list(result.warnings), error="")
    except (NotationError, ValueError, KeyError) as e:
        return {**out, "error": str(e)}
    for which, tok in (("before", "%" + ref["pattern"]), ("after", out["token"])):
        preview = preview_project(project, tok, point, instrument.name)
        out["midi_" + which] = base64.b64encode(_project_midi(preview)).decode("ascii")
        out["xml_" + which] = project_to_musicxml(preview, tracks=preview.tracks)
    return out


def transform_apply(text: str, pos: int, token: str, freeze: bool = False) -> dict:
    """Il brano con 'token' al posto del richiamo sotto il cursore e, con
    freeze, scritto nota per nota (core.transform_preview.freeze_span, che
    rifiuta se il suono cambierebbe): {text, start, end}."""
    from core.project_io import parse_project_text
    from core.transform_preview import freeze_span
    ref = transform_at(text, pos)
    if ref is None:
        from core.i18n import tr
        raise ValueError(tr("Metti il cursore su un richiamo di pattern (%Nome)."))
    new = text[:ref["start"]] + token + text[ref["end"]:]
    end = ref["start"] + len(token)
    if freeze:
        project = parse_project_text(new, "Brano")
        block, instrument, origin = _notation_block_at(new, ref["start"], project)
        body = new[block["start"]:block["end"]]
        # freeze_span lavora sul testo della traccia, senza il rientro del file
        plain, offset = _dedent(body, [ref["start"] - block["start"], end - block["start"]])
        frozen = _indent(freeze_span(plain, offset[0], offset[1], project, instrument, origin))
        new = new[:block["start"]] + frozen + new[block["end"]:]
        end = block["end"] + len(frozen) - len(body)
    return {"text": new, "start": ref["start"], "end": end}


# ------------------------------------------------------------ dettatura (fase 2)

def accidental_token(text: str, end: int) -> Optional[list]:
    """Il token che finisce a 'end' riscritto con ♭ e ♯ («bb» -> «b♭»): [inizio, fine, testo nuovo], o None se non c'e' niente da
    cambiare (core.accidental_style, la stessa regola della scrittura sul computer)."""
    from core.accidental_style import closed_token_replacement
    found = closed_token_replacement(text, int(end))
    return list(found) if found else None


def percussion_keys() -> dict:
    """I pezzi della batteria con la loro abbreviazione («kick» -> «bd»), per i tasti dell'editor."""
    from core.instruments import PERCUSSION_MAP, percussion_short_name
    return {name: percussion_short_name(name) for name in PERCUSSION_MAP}


def style_text(text: str, symbols: bool = False, abbreviations: bool = False) -> str:
    """Il testo con ♭ ♯ al posto di b # e con le percussioni abbreviate, se richiesto; un testo che non si legge resta com'e'."""
    from core.accidental_style import abbreviate_percussion
    from st_language import normalize_track_text
    if not text:
        return text
    if abbreviations:
        text = abbreviate_percussion(text)
    if symbols:
        try:
            text = normalize_track_text(text, "symbols")
        except Exception:
            pass
    return text


def dictate(text: str, phrase: str, lang: Optional[str] = None, mode: str = "auto",
            symbols: bool = False, abbreviations: bool = False) -> dict:
    """La frase riconosciuta dalla dettatura -> testo ST, pezzi e comandi
    (core.dictation.interpret), nella lingua data o in quella
    dell'interfaccia; i pattern del brano si riconoscono per nome («Tema
    invertito»)."""
    from core.dictation import interpret
    from core.i18n import current_language
    from core.project_io import parse_project_text
    try:
        patterns = list(parse_project_text(text, "Brano").patterns)
    except Exception:                                  # il file non si legge: niente pattern
        patterns = []
    result = interpret(phrase, lang or current_language(), mode, patterns)
    if (symbols or abbreviations) and result.get("text"):
        result = {**result, "text": style_text(result["text"], symbols, abbreviations)}
    return result


def dictate_track(text: str, spoken: str, lang: Optional[str] = None) -> Optional[dict]:
    """«nuova traccia basso»: il brano con una traccia nuova in fondo, vuota,
    pronta per dettare: {text, name}. None se lo strumento non si conosce."""
    from core.dictation import instrument_name
    from core.i18n import current_language
    instrument = instrument_name(spoken, lang or current_language())
    if not instrument:
        return None
    # il nome della traccia: lo strumento, o la parola detta («Violino»)
    name = None if _has_short_header(instrument) else (spoken.strip().split() or [instrument])[-1].capitalize()
    r = add_track(text, instrument, "", name)
    return {"text": r["text"].rstrip("\n") + "\n  ", "name": r["name"]}


def track_instruments() -> list:
    """Gli strumenti proposti da «Nuova traccia»: quelli che la dettatura
    conosce (core.dictation), con l'intestazione corta («Flute:»)."""
    from core.dictation import _INSTRUMENT_NAMES
    return list(_INSTRUMENT_NAMES)


def new_track(text: str, instrument: str) -> dict:
    """Il brano con una traccia vuota di quello strumento in fondo, pronta
    per scrivere: {text, name}."""
    r = add_track(text, instrument, "")
    return {"text": r["text"].rstrip("\n") + "\n  ", "name": r["name"]}


def strip_comments(text: str) -> str:
    """Il brano senza commenti, per farlo stare in un QR code: le righe fatte
    solo di commento spariscono e le righe vuote di fila diventano una. I
    commenti si trovano come nel resto del motore (comment_spans), quindi un
    // dentro un testo fra virgolette resta."""
    from core.notation import comment_spans
    out: List[str] = []
    for line in text.replace("\r\n", "\n").split("\n"):
        spans = comment_spans(line)
        if spans:
            for start, end in reversed(spans):
                line = line[:start] + line[end:]
            line = line.rstrip()
            if not line:
                continue                                  # era solo un commento
        if not line.strip() and out and not out[-1].strip():
            continue
        out.append(line)
    return "\n".join(out).strip("\n") + "\n"


_CHART_NAMES = ("C", "Db", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B")
# le forme degli accordi della vista accordi: (sigla, intervalli dalla fondamentale, peso); la terza decide maggiore o minore
_CHART_SHAPES = (("", (0, 4, 7), 0.0), ("m", (0, 3, 7), 0.0), ("7", (0, 4, 7, 10), 0.3), ("maj7", (0, 4, 7, 11), 0.3),
                 ("m7", (0, 3, 7, 10), 0.3), ("dim", (0, 3, 6), -0.4), ("sus4", (0, 5, 7), -0.3),
                 ("9", (0, 4, 7, 10, 2), 0.2), ("maj9", (0, 4, 7, 11, 2), 0.2), ("m9", (0, 3, 7, 10, 2), 0.2),
                 ("add9", (0, 4, 7, 2), 0.1), ("6", (0, 4, 7, 9), 0.1), ("m6", (0, 3, 7, 9), 0.1))


def _chart_shape(weights: dict, prefer: Optional[int] = None):
    """(sigla, quanta parte delle note copre) per un insieme di note ({classe di altezza: peso}): la forma che ne copre
    di piu' e a cui ne mancano meno; a parita', la fondamentale 'prefer'. None se nessuna forma ha la sua terza."""
    total = sum(weights.values())
    best, best_key = None, None
    for root in range(12):
        if root not in weights:
            continue
        for suffix, shape, bonus in _CHART_SHAPES:
            if any((root + i) % 12 not in weights for i in shape[1:2]):         # la terza (o la quarta) ci vuole
                continue
            if any(weights.get((root + i) % 12, 0.0) < 0.12 * total for i in shape[3:]):
                continue                                                         # la settima (la nona, la sesta) deve sentirsi
            tones = {(root + i) % 12 for i in shape}
            covered = sum(w for pc, w in weights.items() if pc in tones) / total
            missing = sum(1 for pc in tones if pc not in weights)
            key = (round(covered, 6), -missing, root == prefer, bonus)
            if best_key is None or key > best_key:
                best, best_key = (_CHART_NAMES[root] + suffix, covered), key
    return best


def _chart_name(weights: dict, bass: Optional[int]) -> Optional[str]:
    """La sigla delle note di un accordo. Se il basso non e' fra le sue note e le completa in un accordo che le contiene
    tutte, il basso e' la fondamentale: un accordo senza fondamentale sul piano (si, re, fa# sopra il sol: Sol maj7, non
    Si minore), le due note del «broken chord» sopra la fondamentale suonata da sola."""
    if not weights:
        return _CHART_NAMES[bass] if bass is not None else None
    lowest_first = _chart_shape(weights, bass)
    if bass is not None and bass not in weights:
        above = {(pc - bass) % 12 for pc in weights}
        if {4, 9, 10} <= above <= {2, 4, 7, 9, 10}:            # terza, tredicesima e settima sopra il basso (la fusion): G13, non Bsus4
            return _CHART_NAMES[bass] + "13"
        with_bass = dict(weights)
        with_bass[bass] = 0.5 * max(weights.values())
        found = _chart_shape(with_bass, bass)
        if found and found[0].startswith(_CHART_NAMES[bass]) and found[1] > 0.999 \
                and found[0][len(_CHART_NAMES[bass]):] in {sfx for sfx, _s, _b in _CHART_SHAPES}:
            return found[0]
    if lowest_first:
        return lowest_first[0]
    return _CHART_NAMES[bass] if bass is not None else None


def chord_chart(text: str) -> list:
    """Gli accordi del brano, per la vista accordi e la clip video: [[battito, durata, sigla]]; [] se non ce n'e'.
    Si leggono traccia per traccia (non la batteria, la melodia e il basso): ogni accordo suonato prende la sigla dalle
    sue note, un arpeggio mezza battuta alla volta; il basso serve solo a completare un accordo senza fondamentale. Si
    tiene la traccia che dice piu' accordi, e dove tace per piu' di una battuta valgono le altre. Gli accordi uguali di
    fila diventano uno solo e ognuno dura fino al successivo: i colpi ripetuti dello skank o del comping non si ripetono."""
    import mido
    from core.project_io import parse_project_text
    from core.rhythm_generate import project_bar_beats
    from st_language.instruments import DRUM_MIDI_CHANNEL
    project = parse_project_text(text, "Brano")
    try:
        bar = float(project_bar_beats(project)) or 4.0
    except Exception:
        bar = 4.0
    mid = mido.MidiFile(file=io.BytesIO(_project_midi(project)))
    per_beat = float(mid.ticks_per_beat)
    tracks: Dict[str, list] = {}
    for tr in mid.tracks:
        at, open_notes, found = 0, {}, []
        for msg in tr:
            at += msg.time
            if not hasattr(msg, "channel") or msg.channel == DRUM_MIDI_CHANNEL:
                continue
            if msg.type == "note_on" and msg.velocity > 0:
                open_notes[(msg.channel, msg.note)] = at
            elif msg.type in ("note_off", "note_on") and (msg.channel, msg.note) in open_notes:
                found.append((open_notes.pop((msg.channel, msg.note)) / per_beat, at / per_beat, msg.note))
        if found:
            tracks.setdefault(tr.name or str(len(tracks)), []).extend(sorted(found))
    if not tracks:
        return []

    def monophonic(notes):
        return all(b[0] >= a[1] - 0.05 for a, b in zip(notes, notes[1:]))
    mean = {name: sum(n for _s, _e, n in notes) / len(notes) for name, notes in tracks.items()}
    mono = [name for name, notes in tracks.items() if monophonic(notes)]

    def mostly_one_voice(notes):
        """Una voce sola quasi sempre (lo slap e l'umanizzazione accavallano qualche nota)."""
        overlaps = sum(1 for a, b in zip(notes, notes[1:]) if b[0] < a[1] - 0.05)
        return overlaps <= 0.1 * len(notes)
    lowest = min(mean, key=lambda name: mean[name])
    # il basso: la traccia piu' grave, se suona a una voce sola
    bass = lowest if len(tracks) > 1 and mostly_one_voice(tracks[lowest]) else None
    melody = max((m for m in mono if m != bass), key=lambda name: mean[name], default=None)
    if melody is not None and mean[melody] < max(mean.values()) - 1e-9:
        melody = None                                                # la voce sola piu' acuta e' sotto un'altra: e' un arpeggio

    def bass_at(t):
        """La nota del basso all'inizio della finestra (non quelle di passaggio dopo)."""
        if bass is None:
            return None
        under = [b for b in tracks[bass] if b[0] <= t + 0.25 and b[1] > t + 1e-6]
        if not under:                   # una pausa del basso (lo slap, il reggae): l'ultima nota suonata da meno di una battuta
            under = [b for b in tracks[bass] if t - bar < b[0] <= t + 1e-6][-1:]
        return under[0][2] % 12 if under else None

    def merged(items):
        chart: list = []
        for start, duration, label in sorted(items):
            gap = start - (chart[-1][0] + chart[-1][1]) if chart else None
            if chart and chart[-1][2] == label and gap < bar - 1e-6:
                chart[-1][1] = round(max(chart[-1][1], start + duration - chart[-1][0]), 6)
                continue
            if chart and gap < bar - 1e-6:
                chart[-1][1] = round(start - chart[-1][0], 6)        # il precedente dura fino a questo
            chart.append([round(start, 6), round(duration, 6), label])
        return [c for c in chart if c[1] > 1e-6]

    candidates = []
    for name, notes in tracks.items():
        if name in (bass, melody):
            continue
        # mezza battuta alla volta (in 4/4; la battuta nelle altre metriche), con tutte le note della traccia che suonano
        items, weight, before = [], 0.0, None
        poly = not monophonic(notes)
        step = bar / 2.0 if abs(bar - 4.0) < 1e-6 else bar
        t, end = 0.0, max(e for _s, e, _n in notes)
        while t < end - 1e-6:
            weights: dict = {}
            first = None
            for s0, e0, n in notes:
                if s0 >= t + step - 0.5 - 1e-6 and e0 > t + step + 1e-6:
                    continue                    # l'anticipo dell'accordo dopo (la nota legata oltre la stanghetta)
                overlap = min(e0, t + step) - max(s0, t)
                if overlap > 1e-6:
                    weights[n % 12] = weights.get(n % 12, 0.0) + overlap
                    first = s0 if first is None else min(first, s0)
            if len(weights) >= 2:
                label = _chart_name(weights, bass_at(t))
                if before and before[2] == int(t / bar + 1e-6) and set(weights) <= before[0]:
                    label = before[1]                   # le stesse note a meta' battuta: l'accordo non cambia, si muove il basso
                before = (set(weights), label, int(t / bar + 1e-6))
                if label:
                    items.append((max(t, first), step, label))
                    weight += step * (1.0 if poly else 0.5)
            t += step
        if items:
            candidates.append((weight, merged(items)))
    # le sigle scritte (Dm7b5, C/E, Csus4): sono quelle dell'autore e vengono prima di quelle ricavate dalle note
    from core.rhythm_generate import parse_track_text
    written_best: list = []
    for track in project.tracks:
        if track.is_audio:
            continue
        try:
            symbols = [(ev.start, ev.duration, ev.symbol) for ev in
                       parse_track_text(track.text, project.patterns, default_octave=4, midi_dir=None) if ev.kind == "chord"]
        except Exception:
            continue
        chart = merged(symbols) if symbols else []
        if sum(c[1] for c in chart) > sum(c[1] for c in written_best):
            written_best = chart
    if written_best:
        candidates.append((float("inf"), written_best))
    if not candidates:
        return []
    candidates.sort(key=lambda c: -c[0])
    result = [list(c) for c in candidates[0][1]]
    for _w, chart in candidates[1:]:                                  # dove la traccia migliore tace: le altre
        for start, duration, label in chart:
            end = start + duration
            if all(end <= c[0] + 1e-6 or start >= c[0] + c[1] - 1e-6 for c in result):
                result.append([start, duration, label])
    return merged((c[0], c[1], c[2]) for c in result)


def track_notes(text: str, track: str) -> list:
    """Le note di una traccia, per «Suona con la base»: [[inizio, durata, nota MIDI]] in battiti, una voce sola
    (se suonano insieme, la piu' acuta: la melodia). Le percussioni e gli accordi non servono: [] se non ci sono note."""
    import mido
    from core.project_io import parse_project_text
    from st_language.instruments import DRUM_MIDI_CHANNEL
    project = parse_project_text(text, "Brano")
    mid = mido.MidiFile(file=io.BytesIO(_project_midi(project)))
    per_beat = float(mid.ticks_per_beat)
    found = []
    for tr in mid.tracks:
        if tr.name != track:
            continue
        at = 0
        open_notes: dict = {}
        for msg in tr:
            at += msg.time
            if not hasattr(msg, "channel") or msg.channel == DRUM_MIDI_CHANNEL:
                continue
            if msg.type == "note_on" and msg.velocity > 0:
                open_notes[(msg.channel, msg.note)] = at
            elif msg.type in ("note_off", "note_on") and (msg.channel, msg.note) in open_notes:
                begin = open_notes.pop((msg.channel, msg.note))
                found.append((begin, at, msg.note))
    found.sort()
    out: list = []
    for begin, end, note in found:
        if out and abs(out[-1][0] - begin / per_beat) < 1e-6:     # insieme a un'altra: la piu' acuta
            if note > out[-1][2]:
                out[-1] = [out[-1][0], round((end - begin) / per_beat, 6), note]
            continue
        out.append([round(begin / per_beat, 6), round((end - begin) / per_beat, 6), note])
    # niente sovrapposizioni: una nota finisce dove comincia la successiva
    for i in range(len(out) - 1):
        if out[i][0] + out[i][1] > out[i + 1][0]:
            out[i][1] = round(out[i + 1][0] - out[i][0], 6)
    return [n for n in out if n[1] > 0]


def visual_notes(text: str) -> dict:
    """Le note di tutte le tracce, per le forme e i colori della clip: {"tracks": [{"name", "percussion",
    "notes": [[inizio, durata, nota MIDI, dinamica]]}], "bpm"}, in battiti. Al massimo 6000 note per traccia."""
    import mido
    from core.project_io import parse_project_text
    from st_language.instruments import DRUM_MIDI_CHANNEL
    project = parse_project_text(text, "Brano")
    mid = mido.MidiFile(file=io.BytesIO(_project_midi(project)))
    per_beat = float(mid.ticks_per_beat)
    drums = {t.name for t in project.tracks if not t.is_audio and t.instrument.is_percussion}
    out = []
    for tr in mid.tracks:
        if not tr.name or not any(m.type == "note_on" for m in tr):
            continue
        at = 0
        open_notes: dict = {}
        notes = []
        for msg in tr:
            at += msg.time
            if not hasattr(msg, "channel"):
                continue
            percussion = msg.channel == DRUM_MIDI_CHANNEL
            if msg.type == "note_on" and msg.velocity > 0:
                open_notes[(msg.channel, msg.note)] = (at, msg.velocity)
            elif msg.type in ("note_off", "note_on") and (msg.channel, msg.note) in open_notes:
                begin, velocity = open_notes.pop((msg.channel, msg.note))
                notes.append([round(begin / per_beat, 4), round(max(0.05, (at - begin) / per_beat), 4), msg.note, velocity])
                if percussion:
                    notes[-1][1] = 0.25
        notes.sort()
        if notes:
            out.append({"name": tr.name, "percussion": tr.name in drums, "notes": notes[:6000]})
    return {"tracks": out, "bpm": float(project.tempo_bpm)}


def speak_at(text: str, pos: int, lang: Optional[str] = None) -> dict:
    """«Leggi»: la frase che dice la battuta sotto il cursore (speech.phrase); se il cursore e' in un pattern o in una
    riga fuori dalle battute, quella riga. {"text", "bar", "track"}; lingua: quella dell'interfaccia."""
    from core import speech_text as speech
    from core.i18n import current_language
    lang = lang or current_language()
    e = Engine()
    try:
        e.load(text)
        spans = e.highlight_spans()
    except Exception:
        spans = []
    tracks = [t.name for t in e.project.tracks if not t.is_audio] if e.project else []
    hit = [s for s in spans if s[1] <= pos <= s[2]]
    if hit:
        track_i, _cs, _ce, beat, _dur, _lv = max(hit, key=lambda s: s[5])
        bars = e.bar_list()
        bar = max(i for i, b in enumerate(bars) if b <= beat + 1e-6)
        start = bars[bar]
        end = bars[bar + 1] if bar + 1 < len(bars) else e.length_beats()
        # le note vere: i richiami di pattern (%Nome) si leggono dentro, con le loro note
        top = [s for s in spans if s[0] == track_i and start - 1e-6 <= s[3] < end - 1e-6
               and not text[s[1]:s[2]].startswith("%")]
        items = [(text[s[1]:s[2]], s[4]) for s in top]
        return {"text": speech.phrase(items, lang, bar + 1, tracks[track_i]), "bar": bar + 1, "track": tracks[track_i]}
    # fuori dalle battute (un pattern): la riga del cursore, senza durate
    begin = text.rfind("\n", 0, pos) + 1
    stop = text.find("\n", pos)
    line = text[begin: stop if stop >= 0 else len(text)]
    if line.strip().startswith("//") or ":" in line.split("//")[0] and not re.match(r"^\s*\d+[:T]", line):
        return {"text": speech.phrase([], lang), "bar": None, "track": None}       # un commento o un'intestazione
    line = re.sub(r"^\s*\d+[:T]*\s*", "", line.split("//")[0])
    items = [(w, None) for w in re.split(r"[\s|]+", line) if w]
    return {"text": speech.phrase(items, lang), "bar": None, "track": None}


def dictation_words(text: str, lang: Optional[str] = None) -> list:
    """La grammatica del riconoscimento locale (core.dictation.grammar): le
    parole e le frasi della dettatura, con i nomi dei pattern del brano."""
    from core.dictation import grammar
    from core.i18n import current_language
    from core.project_io import parse_project_text
    try:
        patterns = list(parse_project_text(text, "Brano").patterns)
    except Exception:
        patterns = []
    return grammar(lang or current_language(), patterns)


def _dedent(body: str, positions: List[int]) -> Tuple[str, List[int]]:
    """Il corpo di un blocco senza il rientro di ogni riga (due spazi o un
    tab), con le posizioni date riportate nel testo senza rientro."""
    out, mapped, pos, removed = [], list(positions), 0, 0
    for line in body.split("\n"):
        cut = 2 if line.startswith("  ") else 1 if line.startswith("\t") else 0
        for i, p in enumerate(positions):
            if p >= pos + cut:
                mapped[i] = p - removed - cut
        removed += cut
        out.append(line[cut:])
        pos += len(line) + 1
    return "\n".join(out), mapped


def bar_bounds(text: str, beat: float) -> list:
    """[inizio, fine] in battiti della battuta che contiene 'beat', con la
    metrica del brano (cambi e levare compresi)."""
    from st_language.notation import bar_starts
    project = _project_for(text)
    if project is None:
        return [0.0, 4.0]
    previous = 0.0
    if project.pickup:
        previous = 0.0
    for start in bar_starts(project.time_sig, project.metrica_changes, project.pickup):
        start = float(start)
        if start > beat + 1e-9:
            return [previous, start]
        previous = start
    return [previous, previous + 4.0]


# ------------------------------------------------------------ generatori (fase 2)
#
# Giro armonico, batteria, basso e accompagnamento, con i generatori di
# SoundText (core.rhythm_generate, core.performance_style). I parametri e i
# valori predefiniti sono quelli delle finestre «Genera ...» di SoundText
# (gui/rhythm_generate_dialog.py), che qui non si possono importare perche'
# usano Qt: tests/test_mobile_engine.py pilota quelle finestre e controlla
# che con gli stessi parametri e lo stesso seme il testo sia identico.

from core import song_generate as _sg  # noqa: E402  (spostati in core: li usano anche il brano in 60 secondi e il computer)

DEFAULT_VARIABILITY, GENERATORS = _sg.DEFAULT_VARIABILITY, _sg.GENERATORS
_bar_beats, _box_header, _chords_of, _format_beat = _sg._bar_beats, _sg._box_header, _sg._chords_of, _sg._format_beat
_has_short_header, _indent, _instrument, _performed = _sg._has_short_header, _sg._indent, _sg._instrument, _sg._performed
_quick_melody, _variation, add_track, generate = _sg._quick_melody, _sg._variation, _sg.add_track, _sg.generate


def _choice_labels() -> dict:
    """Le etichette degli stili, delle intensita' e delle durate degli
    accordi, nella lingua dell'interfaccia: le stesse delle finestre
    «Genera ...» di SoundText (core/generate_labels.py)."""
    from core.generate_labels import generator_labels
    return generator_labels()


# Strumenti proposti per ogni generatore (quelli che esistono nel motore)
_GENERATOR_INSTRUMENTS = {
    "progression": ("Piano", "Rhodes", "Guitar", "Hammond", "Strings"),
    "drums": ("Drums",),
    "bass": ("Bass", "FretlessBass", "DoubleBass", "SlapBass1", "SynthBass1"),
    "comping": ("Piano", "Rhodes", "Wurli", "Guitar", "Nylon", "Clean", "Hammond", "Strings", "Pad"),
}


def generator_choices(text: str = "") -> dict:
    """Quello che serve alla schermata Crea per il brano 'text': per ogni
    generatore gli stili [{value, label}] (la batteria solo per la metrica
    del brano, i giri con il loro modo), gli strumenti; intensita', durate
    degli accordi, tonalita'; la tonalita' del brano, le tracce che possono
    fare da sorgente di accordi o da cassa e le battute gia' scritte."""
    from core import rhythm_generate as rg
    from core.instruments import get_instrument
    from core.project_io import parse_project_text
    try:
        project = parse_project_text(text, "Brano") if text.strip() else None
    except Exception:
        project = None
    meter = project.time_sig if project else "4/4"
    labels = _choice_labels()
    drums = set(rg.drum_styles_for_meter(meter))
    instruments = {}
    for kind, names in _GENERATOR_INSTRUMENTS.items():
        available = []
        for name in names:
            try:
                get_instrument(name)
            except ValueError:
                continue
            available.append(name)
        instruments[kind] = available
    sources, kicks = [], []
    bars = 0
    if project:
        for track in project.tracks:
            if track.is_audio or not track.text.strip():
                continue
            try:
                if rg.extract_chords_from_track(track.text, project.patterns, midi_dir=None):
                    sources.append(track.name)
                if track.instrument.is_percussion:
                    kicks.append(track.name)
            except Exception:
                continue
        try:
            bars = round(rg.tracks_duration_beats(project) / _bar_beats(project))
        except Exception:
            bars = 0
    item = lambda pairs: [{"value": v, "label": label} for v, label in pairs]
    return {
        "progression": [{"value": v, "label": label, "mode": rg.PROGRESSION_STYLES[v]["mode"]}
                        for v, label in labels["progression"]],
        "drums": [{"value": v, "label": label} for v, label in labels["drums"] if v in drums],
        "bass": item(labels["bass"]),
        "comping": item(labels["comping"]),
        "intensities": item(labels["intensity"]),
        "chord_durations": item(labels["chord_duration"]),
        "keys": ["C", "C#", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B",
                 "Cm", "C#m", "Dm", "Ebm", "Em", "Fm", "F#m", "Gm", "G#m", "Am", "Bbm", "Bm"],
        "instruments": instruments,
        "key": ((project.key or "").strip() if project else "") or "C",
        "sources": sources,
        "kick_tracks": kicks,
        "bars": bars,
    }


# ------------------------------------------------------------ un brano in 60 secondi (fase 3)
#
# Genere, atmosfera, durata e, volendo, tutte le altre scelte diventano un brano completo con i generatori che
# ci sono gia' (giro armonico, accompagnamento, basso, batteria, melodia). Le ricette (i generi e le atmosfere),
# la forma, la durata e le parti sono in core/quicksong.py; qui restano gli aiuti che usano i generatori.

QUICK_GENRES = ("pop", "rock", "ballata", "bossa", "jazz", "swing", "funk", "soul", "disco", "lofi", "elettronica",
                "orchestrale", "blues", "reggae", "country", "punk", "metal", "rocknroll", "samba", "chacha", "valzer",
                "marcia", "ballata68", "afro68", "balcanico78", "ska", "grunge", "hiphop", "polka", "mazurka", "tarantella",
                "pianosolo", "chitarrasola", "minuetto", "preludio", "corale", "bigband", "fusion", "newwave",
                "psichedelico", "modale", "bluesacustico", "rurale", "folk", "sinfonica", "quartetto", "concerto", "notturno",
                "reel", "tango", "napoletana", "ragtime", "klezmer", "gospel", "flamenco", "rumba", "salsa")
QUICK_MOODS = ("allegra", "malinconica", "tesa", "epica", "calma", "sognante", "misteriosa", "romantica", "nostalgica",
               "festosa", "oscura")
QUICK_DURATIONS = (15, 30, 45, 60, 90, 120, 180, 240)


def quick_choices() -> dict:
    from core import quicksong
    return quicksong.quick_choices()


def import_midi(data_b64: str, name: str = "Import MIDI") -> dict:
    """Un file MIDI (in base64) come brano ST: {text} o {error}. Stesse
    impostazioni predefinite dell'importazione di SoundText (accordi non
    riconosciuti, curva del bend no), con le tracce in box e i ♭ ♯."""
    import base64
    import os
    import tempfile
    from core.accidental_style import styled_notes, rewrite_project_texts
    from core.box_conversion import split_track_into_boxes
    from core.midi_bend_curve import split_with_curves
    from core.midi_import import import_midi_file
    from core.project_io import project_to_text
    fd, path = tempfile.mkstemp(suffix=".mid")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(base64.b64decode(data_b64))
        project = import_midi_file(path, project_name=name)
    except Exception as e:
        return {"error": str(e) or e.__class__.__name__}
    finally:
        try:
            os.remove(path)
        except OSError:
            pass
    rewrite_project_texts(project, styled_notes)
    split_with_curves(project, split_track_into_boxes)
    return {"text": project_to_text(project), "tracks": len(project.tracks)}


def balance_roles(text: str) -> dict:
    """Bilancia i volumi, primo passo (core.auto_balance): il ruolo di ogni traccia da misurare, {roles: {traccia: ruolo}}.
    L'app suona ogni traccia da sola e ne misura il volume; poi chiede balance_apply."""
    from core.auto_balance import track_roles
    from core.project_io import parse_project_text
    project = parse_project_text(text, "Brano")
    return {"roles": track_roles(project, text)}


def balance_apply(text: str, levels: dict) -> dict:
    """Bilancia i volumi, secondo passo: dai volumi misurati ({traccia: dB o None}) il testo con i volumi nuovi delle tracce
    (blocchi «Mixer»): {text, changes: {traccia: [prima, dopo]}}."""
    from core.auto_balance import set_volumes_in_text, target_volumes, track_roles
    from core.project_io import parse_project_text
    project = parse_project_text(text, "Brano")
    volumes = target_volumes(project, {n: (None if v is None else float(v)) for n, v in (levels or {}).items()},
                             track_roles(project, text))
    changes = {n: [project.find_track(n).volume, v] for n, v in volumes.items() if v != project.find_track(n).volume}
    return {"text": set_volumes_in_text(text, {n: v for n, (_a, v) in changes.items()}), "changes": changes}


def set_track_volume(text: str, name: str, volume: int) -> dict:
    """Il volume di una traccia (blocco «Mixer», 0-200) cambiato a mano dal mixer: {text}, il resto del testo non si tocca."""
    from core.auto_balance import MAX_VOLUME, set_volumes_in_text
    return {"text": set_volumes_in_text(text, {name: max(0, min(MAX_VOLUME, int(volume)))})}


def quick_formation_catalog() -> list:
    """Tutti gli strumenti da proporre nella formazione, a gruppi: [{label, instruments: [{value, label, role}]}]."""
    from core import quick_formation
    return quick_formation.catalog()


def quick_formation_describe(names: list) -> dict:
    """La formazione scelta in una riga ({text}), con gli strumenti rimasti fuori ({left_out}); {error} se non si legge."""
    from core import quick_formation
    try:
        parts, left_out = quick_formation.assign([str(n) for n in names])
    except ValueError as e:
        return {"error": str(e)}
    return {"text": quick_formation.describe(parts), "left_out": left_out}


def _with_volumes(song: dict) -> dict:
    """Il brano generato coi volumi di partenza (core.stima_volumi): equilibrato dal primo istante, prima che il telefono lo misuri."""
    from core.stima_volumi import with_starting_volumes
    return {**song, "text": with_starting_volumes(song["text"])}


def quick_song(options: Optional[dict] = None) -> dict:
    from core import quicksong
    return _with_volumes(quicksong.quick_song(options))


def quick_surprise(seed: Optional[int] = None) -> dict:
    from core import quicksong
    return quicksong.quick_surprise(seed)


def quick_daily(day: Optional[str] = None) -> dict:
    from core import quicksong
    return quicksong.quick_daily(day)


def install_user_styles(json_text: str = "") -> dict:
    """Gli stili personali del computer (core.user_styles, il file generator_styles.json della cartella di
    configurazione di SoundText): si installano per questa sessione del motore e i generatori li riconoscono come
    «user:Nome». Testo vuoto: nessuno. {tipo: [nomi]}; ValueError se non e' un file di stili."""
    import json
    import os
    import tempfile
    from core import user_styles as us
    from core.i18n import tr
    if json_text and json_text.strip():
        try:
            raw = json.loads(json_text)
        except ValueError:
            raise ValueError(tr("Questo non è un file di stili personali di SoundText."))
        if not isinstance(raw, dict) or not any(isinstance(raw.get(k), dict) for k in us.KINDS):
            raise ValueError(tr("Questo non è un file di stili personali di SoundText."))
    fd, path = tempfile.mkstemp(suffix=".json")
    os.close(fd)
    try:
        with open(path, "w", encoding="utf-8") as f:
            f.write(json_text if json_text and json_text.strip() else "{}")
        us.USER_STYLES_FILE = path
        us.load_user_styles(reload=True)
    finally:
        pass
    return {kind: us.user_style_names(kind) for kind in us.KINDS}


def quick_from_melody(text: str, track: str, options: Optional[dict] = None) -> dict:
    """«Parti da una melodia»: la melodia di una traccia del brano aperto (per esempio canticchiata con «Canta») viene
    armonizzata (core.harmonize, un accordo a battuta), gli accordi diventano il giro del brano in 60 secondi e la
    melodia entra nel primo pezzo cantato. Come quick_song, piu' "idea": {track, key, chords}."""
    from core import quicksong
    from core import harmonize as hz
    from core.i18n import tr
    from core.project_io import parse_project_text
    project = parse_project_text(text, "Brano")
    source = project.find_track(track)
    if source is None or source.is_audio or source.instrument.is_percussion:
        raise ValueError(tr("La traccia '{name}' non c'è.", name=track))
    if source.clips:
        raise ValueError(tr("La melodia sta in box: scegli una traccia scritta senza box."))
    notes = hz.melody_notes(source.text, project.patterns)
    if not notes:
        raise ValueError(tr("La melodia non ha note da armonizzare."))
    bar_beats = _bar_beats(project)
    key = hz.melody_key(notes)
    chords_text = hz.harmonize(notes, key, "diatonic", bar_beats, bar_beats, (options or {}).get("seed"))
    grid, _colon, body = chords_text.partition(":")
    unit = 4.0 / int(re.match(r"\d+", grid.strip()).group(0))              # battiti di una unita' della griglia
    chords = []
    for token in body.split():
        m = re.match(r"(\d*)(.+)", token)
        if not m or m.group(2) == "r":
            continue
        bars = max(1, int(round(int(m.group(1) or 1) * unit / bar_beats)))
        chords += [m.group(2)] * bars
    if not chords:
        raise ValueError(tr("La melodia non ha note da armonizzare."))
    opts = dict(options or {})
    opts.update({"key": key, "chords": " ".join(chords), "melody": "nessuna", "bpm": opts.get("bpm") or int(project.tempo_bpm)})
    made = quicksong.quick_song(opts)
    # la melodia entra nel primo pezzo che non e' l'intro
    first = next((s for s in made["sections"] if s["role"] not in ("intro",)), made["sections"][0])
    start_beat = first["start_bar"] * bar_beats
    taken = {t.name for t in parse_project_text(made["text"], "Brano").tracks}
    name = source.instrument_name if source.instrument_name not in taken else next(
        (n for n in ("Flute", "Violin", "Oboe", "Trumpet", "Clarinet") if n not in taken), None)
    if name is None:
        raise ValueError(tr("Non c'è uno strumento libero per la melodia."))
    header = (f"{name}:" if _has_short_header(name) else f"Traccia {name} [{name}]:") + "\n\n"
    box = _box_header(name, tr("Idea"), start_beat) + "\n" + _indent(source.text.strip("\n"))
    made["text"] = made["text"].rstrip("\n") + "\n\n" + header + box + "\n"
    made["idea"] = {"track": track, "key": key, "chords": " ".join(chords), "melody_track": name}
    return _with_volumes(made)


def quick_read(text: str) -> Optional[dict]:
    from core import quicksong
    return quicksong.quick_read(text)


# ------------------------------------------------------------ pad (fase 3)
#
# Due schermate a pad per creare toccando: gli accordi della tonalita' del brano e otto suoni di batteria.
# Il motore da' gli accordi (con le note da suonare e le varianti: settima, sospeso, rivolto) e trasforma
# quello che si e' toccato, con i tempi in battiti, nel testo ST di una traccia o di un pattern.

_PAD_NAMES_SHARP = ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")
_PAD_NAMES_FLAT = ("C", "Db", "D", "Eb", "E", "F", "Gb", "G", "Ab", "A", "Bb", "B")
_PAD_NOTE_NAMES = ("c", "c#", "d", "d#", "e", "f", "f#", "g", "g#", "a", "a#", "b")
_PAD_MAJOR = (0, 2, 4, 5, 7, 9, 11)
_PAD_MINOR = (0, 2, 3, 5, 7, 8, 10)
_PAD_TRIADS = {"": (0, 4, 7), "m": (0, 3, 7), "dim": (0, 3, 6)}
_PAD_SEVENTHS = {"maj7": (0, 4, 7, 11), "m7": (0, 3, 7, 10), "7": (0, 4, 7, 10), "m7b5": (0, 3, 6, 10)}
# (etichetta, scostamento dalla tonica, qualita', settima)
_PAD_MAJOR_CHORDS = (("I", 0, "", "maj7"), ("ii", 2, "m", "m7"), ("iii", 4, "m", "m7"), ("IV", 5, "", "maj7"),
                     ("V", 7, "", "7"), ("vi", 9, "m", "m7"), ("vii°", 11, "dim", "m7b5"),
                     ("V/V", 2, "", "7"), ("iv", 5, "m", "m7"))
_PAD_MINOR_CHORDS = (("i", 0, "m", "m7"), ("ii°", 2, "dim", "m7b5"), ("III", 3, "", "maj7"), ("iv", 5, "m", "m7"),
                     ("V", 7, "", "7"), ("VI", 8, "", "maj7"), ("VII", 10, "", "7"),
                     ("v", 7, "m", "m7"), ("♭II", 1, "", "maj7"))
PAD_DRUMS = (("kick", 36), ("snare", 38), ("hihat", 42), ("hihat_open", 46), ("tom_hi", 50), ("tom2", 45),
             ("crash", 49), ("ride", 51))


def _pad_midi_name(midi: int) -> str:
    """Una nota MIDI come la scrive ST: c*4 e' il do centrale (60)."""
    return f"{_PAD_NOTE_NAMES[midi % 12]}*{midi // 12 - 1}"


def pad_info(key: str = "C") -> dict:
    """I pad degli accordi per la tonalita' 'key': nove accordi (gradi della scala piu' due colori) con le note
    da suonare e le varianti, e gli otto suoni di batteria con il loro numero MIDI.

    {key, mode, chords: [{label, symbol, notes, seventh: {symbol, notes}, sus: {symbol, notes},
    inversion: {text, notes}}], drums: [{name, midi}]}. 'text' e' il blocco di note ST di un accordo
    rivoltato (i simboli degli accordi in ST non hanno il basso diverso: Sol/Si non si scrive)."""
    from core.rhythm_generate import parse_key
    tonic, mode, flats = parse_key(key)
    names = _PAD_NAMES_FLAT if flats else _PAD_NAMES_SHARP
    chords = []
    for label, offset, quality, seventh in (_PAD_MAJOR_CHORDS if mode == "major" else _PAD_MINOR_CHORDS):
        root = (tonic + offset) % 12
        spell = _PAD_NAMES_FLAT if (flats or label.startswith("♭")) else names      # ♭II si scrive con il bemolle
        base = 48 + root
        triad = [base + i for i in _PAD_TRIADS[quality]]
        notes = [base - 12] + triad                                  # il basso un'ottava sotto
        sev = [base + i for i in _PAD_SEVENTHS[seventh]]
        sus = [base + i for i in (0, 5, 7)]
        first = sorted([triad[1], triad[2], triad[0] + 12])           # primo rivolto: la fondamentale sopra
        while first[-1] > 71:
            first = [n - 12 for n in first]
        chords.append({
            "label": label, "symbol": spell[root] + quality, "notes": notes,
            "seventh": {"symbol": spell[root] + seventh, "notes": [base - 12] + sev},
            "sus": {"symbol": spell[root] + "sus4", "notes": [base - 12] + sus},
            "inversion": {"text": "[" + " ".join(_pad_midi_name(n) for n in first) + "]", "notes": [base - 12] + first},
        })
    return {"key": key, "mode": mode, "chords": chords, "drums": [{"name": n, "midi": m} for n, m in PAD_DRUMS]}


def pad_chords_text(events: list, options: Optional[dict] = None) -> dict:
    """Il testo di una traccia di accordi da quello che si e' toccato.

    events: [{beat, text}] con 'beat' dall'inizio della registrazione e 'text' l'accordo come si scrive in
    ST (Am, G7, Gsus4, oppure un blocco [b*3 d*4 g*4]). options: bar_beats (4), total_beats (la fine della
    registrazione: l'ultimo accordo dura fin li', portata a una battuta intera; un evento con 'end', il battito
    in cui si e' lasciato il pad, dura quanto e' stato tenuto, almeno un passo, e poi viene la pausa), grid ("bar", "half" o
    "beat": a che passo si quantizza l'attacco; il passo si riduce al battito se la meta' battuta non e' intera).
    Restituisce {text: "4: 4Am 4F ...", bars, chords}. ValueError se non c'e' nessun accordo."""
    options = dict(options or {})
    bar = float(options.get("bar_beats", 4))
    grid = options.get("grid", "bar")
    unit = {"bar": bar, "half": bar / 2, "beat": 1.0}.get(grid)
    if unit is None:
        raise ValueError(f"griglia sconosciuta: {grid}")
    if unit != int(unit):
        unit = 1.0                                                    # durate intere: il token ST e' «4Am»
    placed, held = {}, {}
    for ev in sorted(events, key=lambda e: float(e["beat"])):
        step = max(0, round(float(ev["beat"]) / unit))
        placed[step] = str(ev["text"])
        held.pop(step, None)
        if ev.get("end") is not None:                                 # tenuto fino a «end»: dura quanto e' tenuto
            held[step] = max(step + 1, round(float(ev["end"]) / unit))
    if not placed:
        raise ValueError("Nessun accordo: tocca almeno un pad.")
    steps = sorted(placed)
    total = float(options.get("total_beats") or 0)
    # la fine: quella della registrazione, alla battuta piu' vicina, ma non prima dell'ultimo accordo
    last_step = max(steps[-1] + 1, held.get(steps[-1], 0))
    last_bar = math.ceil(last_step * unit / bar - 1e-9) * bar
    end = max(round(total / bar) * bar, last_bar)
    end_step = round(end / unit)
    tokens = []
    if steps[0] > 0:
        tokens.append(f"{steps[0] * unit:g}r")
    for i, step in enumerate(steps):
        nxt = steps[i + 1] if i + 1 < len(steps) else end_step
        stop = min(nxt, held[step]) if step in held else nxt          # un accordo tenuto non va oltre il successivo
        tokens.append(f"{(stop - step) * unit:g}{placed[step]}")
        if stop < nxt:
            tokens.append(f"{(nxt - stop) * unit:g}r")                # poi, fino al successivo, silenzio
    return {"text": "4: " + " ".join(tokens), "bars": round(end / bar), "chords": len(steps)}


def pad_drums_text(hits: list, options: Optional[dict] = None) -> dict:
    """Il testo di un giro di batteria da quello che si e' toccato: i colpi si quantizzano a sedicesimi.

    hits: [{beat, name}] nel giro (battiti da 0 alla fine del giro); options: bars (1), bar_beats (4).
    Restituisce {text: "16: [kick hihat] 3r snare ... |", bars, hits}: una riga di sedicesimi per battuta, i
    colpi insieme in un blocco, le pause di fila contate («3r»). ValueError senza colpi."""
    options = dict(options or {})
    bars = max(1, int(options.get("bars", 1)))
    bar_beats = float(options.get("bar_beats", 4))
    per_bar = max(1, round(bar_beats * 4))
    total = bars * per_bar
    names = {n for n, _m in PAD_DRUMS}
    steps: Dict[int, List[str]] = {}
    for hit in hits:
        name = str(hit["name"])
        if name not in names:
            raise ValueError(f"suono di batteria sconosciuto: {name}")
        step = round(float(hit["beat"]) * 4) % total
        if name not in steps.setdefault(step, []):
            steps[step].append(name)
    if not steps:
        raise ValueError("Nessun colpo: tocca almeno un pad.")
    order = [n for n, _m in PAD_DRUMS]
    lines = []
    for b in range(bars):
        tokens, rest = [], 0
        for i in range(per_bar):
            here = sorted(steps.get(b * per_bar + i, []), key=order.index)
            if not here:
                rest += 1
                continue
            if rest:
                tokens.append("r" if rest == 1 else f"{rest}r")
                rest = 0
            tokens.append(here[0] if len(here) == 1 else "[" + " ".join(here) + "]")
        if rest:
            tokens.append("r" if rest == 1 else f"{rest}r")
        lines.append(" ".join(tokens) + " |")
    return {"text": "16: " + "\n".join(lines), "bars": bars, "hits": sum(len(v) for v in steps.values())}


def add_pattern(text: str, name: str, body: str) -> dict:
    """Il brano con un pattern «%Nome» nuovo, prima della prima traccia (dopo l'intestazione e gli strumenti):
    {text, name}. Il nome ha un numero in piu' se c'e' gia'."""
    from core.project_io import parse_project_text
    try:
        taken = set(parse_project_text(text, "Brano").patterns)
    except Exception:
        taken = set()
    base = re.sub(r"\W", "", name) or "Pattern"
    candidate, n = base, 2
    while candidate in taken or "%" + candidate in taken:
        candidate, n = f"{base}{n}", n + 1
    lines = "\n".join("  " + line if line.strip() else "" for line in body.strip().split("\n"))
    block = f"Pattern %{candidate}:\n{lines}\n\n"
    # prima del primo blocco che e' una traccia: l'intestazione di una traccia non comincia con Pattern/Strumento/Mixer/Box
    at = len(text)
    for b in file_blocks(text):
        header = b["header"]
        if not re.match(r"^(Pattern|Strumento|Instrument|Mixer|Box|Master|Effetti|Effects)\b", header):
            at = b["hstart"]
            break
    head = text[:at]
    if head and not head.endswith("\n\n"):
        head = head.rstrip("\n") + "\n\n"
    return {"text": head + block + text[at:], "name": candidate}


# ------------------------------------------------------------ esercizi (fase 3)
#
# Si generano e si correggono in exercises.py (a parte: e' solo Python standard).

def exercise_kinds() -> list:
    import exercises
    return exercises.exercise_kinds()


def exercise(kind: str, level: int, seed: int) -> dict:
    import exercises
    return exercises.exercise(kind, level, seed)


def exercise_hint(kind: str, level: int, seed: int) -> dict:
    import exercises
    return exercises.exercise_hint(kind, level, seed)


def exercise_check(kind: str, level: int, seed: int, answer) -> dict:
    import exercises
    return exercises.exercise_check(kind, level, seed, answer)


# ------------------------------------------------------------ canta (fase 2)
#
# Una melodia canticchiata (o un ritmo fatto con la bocca, in una traccia di
# percussioni) diventa testo ST con la stessa conversione di «Importa audio»
# di SoundText (core.audio_import): altezze con YIN, attacchi, griglia.

HUM_GRIDS = {"8": (8, False), "16": (16, False), "8T": (8, True), "4": (4, False)}
HUM_MAX_SECONDS = 60.0


def hum_to_text(text: str, pcm: bytes, rate: int, options: Optional[dict] = None) -> dict:
    """La registrazione (campioni float32 mono, little endian) come riga di
    notazione per la traccia options["track"]: {text, preview, notes, seconds}
    o {error}. preview e' un brano di sola quella parte, per ascoltarla.

    options: track (nome della traccia: decide ottava e percussioni), grid
    ("8", "16", "8T", "4"). La melodia parte dalla prima nota e va
    nell'ottava dello strumento."""
    import os
    import tempfile
    import wave
    import numpy as np
    from core import audio_import as ai
    from core.i18n import tr
    from core.project_io import parse_project_text
    opts = options or {}
    grid, ternary = HUM_GRIDS.get(str(opts.get("grid", "8")), (8, False))
    try:
        project = parse_project_text(text, "Brano")
    except Exception:
        project = None
    track = next((t for t in project.tracks if t.name == opts.get("track")), None) if project else None
    percussion = bool(track and track.instrument.is_percussion)
    instrument = track.instrument_name if track else "Piano"
    octave = track.instrument.default_octave if track else 4
    tempo = float(project.tempo_bpm) if project else 120.0
    samples = np.frombuffer(pcm, dtype="<f4")
    if len(samples) < rate // 4:
        return {"error": tr("La registrazione è troppo corta.")}
    samples = samples[: int(HUM_MAX_SECONDS * rate)]
    fd, path = tempfile.mkstemp(suffix=".wav")
    os.close(fd)
    try:
        with wave.open(path, "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(int(rate))
            w.writeframes((np.clip(samples, -1.0, 1.0) * 32767.0).astype("<i2").tobytes())
        try:
            body = ai.convert_audio_to_track_text(
                path, percussion, tempo, grid, ternary, project.patterns if project else {}, octave,
                already_wav=True, voice_source=True, align_to_first_note=True,
                beats_per_bar=_bar_beats(project) if project else 4.0,
                fit_octave=None if percussion else octave)
        except ai.SilentAudio as e:
            return {"error": str(e)}
    finally:
        if os.path.exists(path):
            os.remove(path)
    body = body.strip()
    notes = len([tok for tok in re.sub(r"\b\d+T?:", " ", body).split() if tok not in ("|", "r") and not tok.endswith("@")])
    if not body or not notes:
        return {"error": tr("Non ho riconosciuto note: canta più vicino al microfono, una sillaba per nota.")}
    head = f"ST: 2.6\nTempo: {tempo:g} BPM\nMetrica: {project.time_sig if project else '4/4'}\n"
    preview = add_track(head, instrument, body)["text"]
    return {"text": body, "preview": preview, "notes": notes, "seconds": round(len(samples) / float(rate), 2),
            "percussion": percussion}


# ------------------------------------------------------------ struttura (fase 2)
#
# La schermata Struttura: le sezioni del brano (core.arrangement.song_sections,
# come il righello della vista Struttura di SoundText) e i box di ogni
# traccia, con la loro posizione nel testo. Le modifiche (sposta, rinomina,
# duplica, elimina un box o una sezione, dividi in box) cambiano solo le
# intestazioni «Box Traccia "Nome" |battito:» e i blocchi dei box: il resto
# del file resta com'e', come per ogni modifica dell'app.

RE_BOX_LINE = re.compile(r'^Box\s+(.+?)\s+"(.*)"\s*\|\s*([0-9.]+)\s*:\s*$')


def _box_blocks(text: str) -> List[dict]:
    """I blocchi dei box del file: track, name, beat, hstart, end (fine
    dell'ultima riga del corpo), header."""
    out = []
    for b in file_blocks(text):
        m = RE_BOX_LINE.match(b["header"])
        if m:
            out.append({"track": m.group(1), "name": m.group(2), "beat": float(m.group(3)),
                        "hstart": b["hstart"], "hend": b["hstart"] + len(b["header"]),
                        "start": b["start"], "end": max(b["end"], b["hstart"] + len(b["header"]))})
    return out


def _bars_until(project, end_beat: float) -> List[float]:
    from st_language.notation import bar_starts
    bars = []
    for start in bar_starts(project.time_sig, project.metrica_changes, project.pickup):
        start = float(start)
        bars.append(start)
        if start > end_beat + 1e-9 or len(bars) > 100000:
            break
    return bars


def _bar_number(bars: List[float], beat: float) -> int:
    import bisect
    return max(1, bisect.bisect_right(bars, beat + 1e-9))


def structure(text: str) -> dict:
    """Sezioni e box del brano, per la schermata Struttura.

    {tracks: [{name, instrument, plain, boxes: [{name, beat, length, bar,
    bars, hstart, start}]}], sections: [{beat, bar, name}], bars: inizio
    di ogni battuta, end}. Una traccia senza box ('plain') ha un solo box
    finto, il suo testo, con hstart -1."""
    from core.arrangement import song_sections
    from core.project_io import parse_project_text
    from st_language.song import clip_duration_beats
    project = parse_project_text(text, "Brano")
    meter = project.meter()
    blocks = _box_blocks(text)
    used = set()
    tracks, end = [], 0.0
    for track in project.tracks:
        if track.is_audio:
            continue
        octave = track.instrument.default_octave
        boxes = []
        for clip in sorted(track.clips, key=lambda c: c.start_beat):
            length = clip_duration_beats(clip.text, project.patterns, octave, clip.start_beat, meter)
            block = next((b for i, b in enumerate(blocks) if i not in used and b["track"] == track.name
                          and abs(b["beat"] - clip.start_beat) < 1e-6), None)
            if block is not None:
                used.add(blocks.index(block))
            boxes.append({"name": clip.name, "beat": clip.start_beat, "length": length,
                          "hstart": block["hstart"] if block else -1, "start": block["start"] if block else -1})
            end = max(end, clip.start_beat + length)
        plain = not track.clips
        if plain and track.text.strip():
            try:
                events = track.parsed_events(project.patterns, midi_dir=None, meter=meter)
                length = max((e.start + e.duration for e in events), default=0.0)
            except Exception:
                length = 0.0
            boxes.append({"name": "", "beat": 0.0, "length": length, "hstart": -1, "start": -1})
            end = max(end, length)
        tracks.append({"name": track.name, "instrument": track.instrument_name, "plain": plain, "boxes": boxes})
    bars = _bars_until(project, end)
    for t in tracks:
        for b in t["boxes"]:
            b["bar"] = _bar_number(bars, b["beat"])
            b["bars"] = max(1, _bar_number(bars, b["beat"] + max(b["length"], 1e-6) - 1e-6) - b["bar"] + 1)
    sections = [{"beat": beat, "name": name} for beat, name in song_sections(project)]
    if not sections or sections[0]["beat"] > 1e-9:
        # l'inizio del brano e' sempre una sezione: col nome di un box che
        # comincia li', se c'e'
        first = next((b["name"] for t in tracks if not t["plain"] for b in t["boxes"] if b["beat"] < 1e-9), "")
        sections.insert(0, {"beat": 0.0, "name": first})
    for sec in sections:
        sec["bar"] = _bar_number(bars, sec["beat"])
    return {"tracks": tracks, "sections": sections, "bars": bars, "end": end}


def _check_overlaps(text: str) -> None:
    """ValueError se due box della stessa traccia si sovrappongono."""
    from core.i18n import tr
    info = structure(text)
    for track in info["tracks"]:
        boxes = sorted((b for b in track["boxes"] if b["hstart"] >= 0), key=lambda b: b["beat"])
        for a, b in zip(boxes, boxes[1:]):
            if a["beat"] + a["length"] > b["beat"] + 1e-6:
                raise ValueError(tr("Nella traccia «{track}» il box «{a}» si sovrappone a «{b}».",
                                    track=track["name"], a=a["name"], b=b["name"]))


def _insert_after_track_boxes(text: str, track: str, block: str) -> Tuple[str, int]:
    """Il testo con 'block' dopo l'ultimo box della traccia (o in fondo)."""
    boxes = [b for b in _box_blocks(text) if b["track"] == track]
    at = max(b["end"] for b in boxes) if boxes else len(text.rstrip("\n"))
    insert = "\n\n" + block
    return text[:at] + insert + text[at:], at + 2


def _song_end_bar_beat(text: str) -> float:
    """L'inizio della battuta dopo la fine del brano (dove si accoda una
    sezione duplicata)."""
    info = structure(text)
    bars = info["bars"]
    end = info["end"]
    return next((b for b in bars if b >= end - 1e-6), bars[-1] if bars else 0.0)


def box_edit(text: str, op: str, args: dict) -> dict:
    """Una modifica della struttura: {text, focus} (focus: dove portare il
    cursore, o -1). op e args:
    - "move" {hstart, bar}: il box comincia alla battuta 'bar';
    - "rename" {hstart, name};
    - "duplicate" {hstart}: una copia subito dopo l'ultimo box della sua
      traccia, alla fine del brano;
    - "delete" {hstart};
    - "section_duplicate" {beat}: tutti i box che cominciano nella sezione,
      copiati in fondo al brano con le stesse distanze;
    - "section_rename" {beat, name}: i box che cominciano nella sezione;
    - "section_delete" {beat};
    - "make_boxes" {name}: il testo di ogni traccia senza box diventa un box
      'name' che comincia alla battuta 1;
    - "track_delete" {track}: l'intestazione della traccia, il suo testo e tutti i suoi box, e solo quelli
      (l'ultima traccia rimasta no). Il risultato ha anche "boxes" (quanti box c'erano) e "unused" (i
      pattern che non servono piu' a nessuno: si segnalano, non si cancellano).
    ValueError con un messaggio leggibile (box che si sovrappongono...)."""
    from core.i18n import tr
    blocks = _box_blocks(text)
    by_start = {b["hstart"]: b for b in blocks}

    def box(hstart):
        b = by_start.get(int(hstart))
        if b is None:
            raise ValueError(tr("Il box non c'è più: il testo è cambiato."))
        return b

    def section_boxes(beat):
        info = structure(text)
        starts = [s["beat"] for s in info["sections"]]
        beat = float(beat)
        later = [s for s in starts if s > beat + 1e-9]
        until = min(later) if later else float("inf")
        return [b for b in blocks if beat - 1e-9 <= b["beat"] < until - 1e-9], beat, until

    focus = -1
    if op == "move":
        b = box(args["hstart"])
        bars = structure(text)["bars"]
        n = max(1, int(args["bar"]))
        while len(bars) < n:
            bars.append(bars[-1] + (bars[-1] - bars[-2] if len(bars) > 1 else 4.0))
        header = _box_header(b["track"], b["name"], bars[n - 1])
        new = text[:b["hstart"]] + header + text[b["hend"]:]
        focus = b["hstart"]
    elif op == "rename":
        b = box(args["hstart"])
        name = str(args["name"]).strip()
        if not name:
            raise ValueError(tr("Il nome non può essere vuoto."))
        new = text[:b["hstart"]] + _box_header(b["track"], name, b["beat"]) + text[b["hend"]:]
        focus = b["hstart"]
    elif op == "duplicate":
        b = box(args["hstart"])
        beat = _song_end_bar_beat(text)
        body = text[b["hend"]:b["end"]]
        new, focus = _insert_after_track_boxes(text, b["track"], _box_header(b["track"], b["name"], beat) + body)
    elif op == "delete":
        b = box(args["hstart"])
        end = b["end"]
        while end < len(text) and text[end] == "\n" and end + 1 <= len(text):
            end += 1
            if end < len(text) and text[end] != "\n":
                break
        new = text[:b["hstart"]] + text[end:]
        new = new if new.endswith("\n") or not text.endswith("\n") else new
    elif op in ("section_duplicate", "section_rename", "section_delete"):
        chosen, beat, _until = section_boxes(args["beat"])
        if not chosen:
            raise ValueError(tr("Nella sezione non ci sono box."))
        new = text
        if op == "section_duplicate":
            base = _song_end_bar_beat(text)
            copies = [(b["track"], _box_header(b["track"], b["name"], base + b["beat"] - beat)
                       + text[b["hend"]:b["end"]]) for b in chosen]
            for track, block in copies:
                new, at = _insert_after_track_boxes(new, track, block)
                focus = at if focus < 0 else focus
        elif op == "section_rename":
            name = str(args["name"]).strip()
            if not name:
                raise ValueError(tr("Il nome non può essere vuoto."))
            for b in sorted(chosen, key=lambda b: -b["hstart"]):
                new = new[:b["hstart"]] + _box_header(b["track"], name, b["beat"]) + new[b["hend"]:]
        else:
            for b in sorted(chosen, key=lambda b: -b["hstart"]):
                new = box_edit(new, "delete", {"hstart": b["hstart"]})["text"]
    elif op == "track_delete":
        return _track_delete(text, str(args["track"]))
    elif op == "make_boxes":
        name = str(args.get("name") or "A").strip()
        from core.project_io import parse_project_text
        project = parse_project_text(text, "Brano")
        index = {t.name: i for i, t in enumerate(project.tracks)}
        boxed = {b["track"] for b in blocks}
        new = text
        changed = False
        for b in reversed(file_blocks(text)):
            track = Engine._track_of_header(b["header"], index)
            if track is None or track in boxed or b["end"] <= b["start"]:
                continue
            if project.tracks[index[track]].is_audio or not text[b["start"]:b["end"]].strip():
                continue
            body = text[b["start"]:b["end"]]
            block = _box_header(track, name, 0) + "\n" + body
            new = new[:b["start"]] + "\n" + block + new[b["end"]:]
            changed = True
        if not changed:
            raise ValueError(tr("Tutte le tracce sono già divise in box."))
    else:
        raise ValueError(f"modifica sconosciuta: {op}")
    _check_overlaps(new)
    return {"text": new, "focus": focus}


def _cut_block(text: str, hstart: int, end: int) -> str:
    """Il testo senza il blocco [hstart, end) e senza le righe vuote che lo seguivano (come l'azione "delete")."""
    while end < len(text) and text[end] == "\n":
        end += 1
        if end < len(text) and text[end] != "\n":
            break
    return text[:hstart] + text[end:]


def _unused_patterns(text: str) -> List[str]:
    """I pattern definiti (Pattern %Nome:) che nessun altro testo richiama."""
    names = []
    for b in file_blocks(text):
        m = RE_PATTERN_HDR.match(b["header"])
        if m:
            names.append(m.group(1))
    unused = []
    for name in names:
        calls = re.findall(r"%" + re.escape(name) + r"(?![\w.\-])", _blank_comments(text))
        if len(calls) <= 1:            # una sola occorrenza: la sua intestazione
            unused.append(name)
    return unused


def _track_ranges(text: str, project, track: str) -> tuple:
    """([(inizio, fine) dei blocchi della traccia: intestazione, testo e box], quanti box)."""
    index = {t.name: i for i, t in enumerate(project.tracks)}
    ranges, boxes = [], 0
    for b in file_blocks(text):
        m = RE_BOX_LINE.match(b["header"])
        if m:
            if m.group(1) == track:
                ranges.append((b["hstart"], max(b["end"], b["hstart"] + len(b["header"]))))
                boxes += 1
        elif not RE_PATTERN_HDR.match(b["header"]) and Engine._track_of_header(b["header"], index) == track:
            ranges.append((b["hstart"], max(b["end"], b["hstart"] + len(b["header"]))))
    return ranges, boxes


def _track_delete(text: str, track: str) -> dict:
    """box_edit "track_delete": vedi sopra."""
    from core.i18n import tr
    from core.project_io import parse_project_text
    project = parse_project_text(text, "Brano")
    names = [t.name for t in project.tracks if not t.is_audio]
    if track not in names:
        raise ValueError(tr("La traccia non c'è più: il testo è cambiato."))
    if len(names) <= 1:
        raise ValueError(tr("È l'ultima traccia: per toglierla si cancella il brano."))
    ranges, boxes = _track_ranges(text, project, track)
    if not ranges:
        raise ValueError(tr("La traccia non ha un testo da togliere."))
    new = text
    for hstart, end in sorted(ranges, reverse=True):
        new = _cut_block(new, hstart, end)
    before = set(_unused_patterns(text))
    return {"text": new, "focus": -1, "boxes": boxes, "unused": [p for p in _unused_patterns(new) if p not in before]}


# ------------------------------------------------------------ Crea: le parti seguono la struttura del brano

INTENSITIES = ("intro", "light", "normal", "build", "full", "outro", "stop", "break")


def _chord_track(project):
    """La traccia con i box che hanno degli accordi (le sue sezioni sono quelle del brano), o None."""
    from core.rhythm_generate import extract_chords_from_track
    for track in project.tracks:
        if track.is_audio or not track.clips:
            continue
        for clip in track.clips:
            try:
                if extract_chords_from_track(clip.text, project.patterns, midi_dir=None):
                    return track
            except Exception:
                continue
    return None


def structure_sections(text: str) -> dict:
    """Le sezioni del brano per la schermata Crea: {"track": traccia degli accordi o None, "sections": [{index, name, beat, bars,
    intensity}]}. Vuoto se il brano non ha box con accordi: allora Crea scrive una traccia unica, come sempre."""
    from core.arrange import all_sections as ar_all_sections
    from core.project_io import parse_project_text
    project = parse_project_text(text, "Brano")
    track = _chord_track(project)
    names = [t.name for t in project.tracks if not t.is_audio]
    if track is None:
        return {"track": None, "sections": [], "tracks": names}
    bar_beats = _bar_beats(project)
    sections = ar_all_sections(project, track)
    return {"track": track.name, "tracks": names,
            "sections": [{"index": i, "name": s.name, "beat": s.start_beat, "bars": max(1, round(s.length_beats / bar_beats)),
                          "intensity": s.intensity} for i, s in enumerate(sections)]}


def arrange_song(text: str, options: Optional[dict] = None) -> dict:
    """Le parti generate come un box per sezione, allineati alle sezioni del brano (core.arrange, come «Arrangia il brano» del
    computer): {text, sections, tracks, seed}. options: parts (["drums", "bass", "comping"]), drum_style, bass_style,
    comping_style, bass_instrument ("Bass"), comping_instrument ("Piano"), variability (0.3), seed, intensities {indice:
    livello} per cambiare l'intensita' proposta, swing (50 dritto - 80, per basso e accompagnamento), ending, rallentando, phrase_dynamics, melody (traccia della melodia),
    replace (le tracce che ci sono gia' si sostituiscono; senza, ValueError). Le sezioni con lo stesso nome e gli stessi
    accordi ricevono la stessa parte quando la variabilita' e' bassa."""
    from dataclasses import replace as _replace
    from core import arrange as ar
    from core import rhythm_generate as rg
    from core.i18n import tr
    from core.project_io import parse_project_text
    options = dict(options or {})
    project = parse_project_text(text, "Brano")
    track = _chord_track(project)
    if track is None:
        raise ValueError(tr("Il brano non ha sezioni con degli accordi: Crea scrive una traccia unica."))
    sections = ar.all_sections(project, track)
    for key, level in (options.get("intensities") or {}).items():
        k = int(key)
        if 0 <= k < len(sections) and level in INTENSITIES:
            sections[k] = _replace(sections[k], intensity=level)
    parts = [p for p in options.get("parts", ["drums", "bass", "comping"]) if p in ("drums", "bass", "comping")]
    if not parts:
        raise ValueError(tr("Niente da generare."))
    bar_beats = _bar_beats(project)
    styles = rg.drum_styles_for_meter(project.time_sig)
    seed = options.get("seed")
    seed = int(seed) if seed is not None else random.randrange(2 ** 31)
    variability = float(options.get("variability", 0.3))
    opts = ar.ArrangeOptions(
        drum_style=(options.get("drum_style") or (styles[0] if styles else "rock")) if "drums" in parts else None,
        bass_style=(options.get("bass_style") or rg.BASS_STYLES[0]) if "bass" in parts else None,
        comping_style=(options.get("comping_style") or rg.COMPING_STYLES[0]) if "comping" in parts else None,
        comping_instrument=options.get("comping_instrument") or ("Guitar" if track.name == "Piano" else "Piano"),
        bass_instrument=options.get("bass_instrument", "Bass"),
        variability=variability, seed=seed, ending=bool(options.get("ending", True)),
        rallentando=bool(options.get("rallentando", False)), phrase_dynamics=bool(options.get("phrase_dynamics", True)),
        melody_track=options.get("melody"), swing=int(options.get("swing") or 50))
    made = ar.arrange(project, sections, opts, bar_beats, chord_octave=track.instrument.default_octave, chord_track=track.name)
    names = {"drums": "Drums", "bass": opts.bass_instrument, "comping": opts.comping_instrument}
    new = text
    existing = {t.name for t in project.tracks if not t.is_audio}
    placed = []
    made_patterns = {}
    compact_on = options.get("compact", True) not in (False, 0, "0", "no")
    for kind in parts:
        clips = made.get(kind) or []
        if not clips:
            continue
        name = names[kind]
        if name == track.name:                       # la traccia degli accordi e' la sorgente: non si sostituisce mai
            raise ValueError(tr("«{name}» è la traccia degli accordi: scegli un altro strumento.", name=name))
        if name in existing:
            if not options.get("replace"):
                raise ValueError(tr("La traccia «{name}» c'è già: scegli di sostituirla.", name=name))
            ranges, _n = _track_ranges(new, parse_project_text(new, "Brano"), name)
            for hstart, end in sorted(ranges, reverse=True):
                new = _cut_block(new, hstart, end)
        # le sezioni uguali (stesso nome e stessi accordi) ricevono la stessa parte, se la variabilita' e' bassa
        if variability <= 0.5:
            seen = {}
            for clip in clips:
                section = next((s for s in sections if abs(s.start_beat - clip.start_beat) < 1e-6), None)
                key = (section.name, section.text, section.intensity, section.length_beats) if section else None
                if key in seen and section is not sections[-1]:
                    clip.text = seen[key]
                elif key is not None:
                    seen[key] = clip.text
        pattern_blocks = ""
        if compact_on:                               # battute e pattern per quelle che si ripetono (core.compact_text)
            from core.compact_text import compact
            label = {"drums": opts.drum_style, "bass": opts.bass_style, "comping": opts.comping_style}[kind] or kind
            known = {n: " ".join(p.tokens) for n, p in parse_project_text(new, "Brano").patterns.items()}
            known.update(made_patterns)
            for clip in clips:
                one = compact(clip.text, bar_beats, label, existing=known)
                clip.text = one["text"]
                for pname, pbody in one["patterns"].items():
                    known[pname] = made_patterns[pname] = pbody
                    pattern_blocks += f"Pattern %{pname}:\n  {pbody}\n\n"
        blocks = [_box_header(name, clip.name, clip.start_beat) + "\n" + _indent(clip.text.strip("\n")) for clip in clips]
        body = "\n\n".join(blocks)
        # una traccia nuova ha la sua intestazione (vuota, come nei brani a box): senza, il motore non la vede
        header = ""
        if name not in {t.name for t in parse_project_text(new, "Brano").tracks}:
            header = (f"{name}:" if re.match(r"^[A-Za-z]\w*$", name) and _has_short_header(name)
                      else f"Traccia {name} [{name}]:") + "\n\n"
        new = new.rstrip("\n") + "\n\n" + pattern_blocks + header + body + "\n"
        placed.append(name)
    _check_overlaps(new)
    return {"text": new, "tracks": placed, "seed": seed,
            "sections": [{"index": i, "name": s.name, "beat": s.start_beat, "intensity": s.intensity} for i, s in enumerate(sections)]}


def flat_spans(spans) -> list:
    """Gli span in una lista piatta di numeri, per un Float64Array in JS."""
    flat = []
    for s in spans:
        flat.extend(s)
    return flat


def analyze(text: str, name: str = "Brano", transpose: int = 0) -> dict:
    """Lettura, MIDI ed evidenziazione con i tempi di ciascuna fase."""
    engine = Engine()
    info = engine.load(text, name)
    midi = engine.midi_bytes(transpose)
    spans = engine.highlight_spans()
    return {"engine": engine, "info": info, "midi": midi, "spans": spans, "timings": dict(engine.timings)}


if __name__ == "__main__":
    import os
    import sys
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    for path in sys.argv[1:]:
        with open(path, encoding="utf-8") as f:
            source = f.read()
        t0 = time.perf_counter()
        result = analyze(source, os.path.basename(path))
        total = time.perf_counter() - t0
        timings = ", ".join(f"{k} {v:.3f}" for k, v in result["timings"].items())
        print(f"{os.path.basename(path)}: totale {total:.3f} s ({timings}); "
              f"{len(result['info']['tracks'])} tracce, MIDI {len(result['midi'])} byte, "
              f"{len(result['spans'])} span")

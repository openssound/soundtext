"""
La ripresa al sicuro mentre si registra. Fino a "Tieni la ripresa" l'audio
sta in memoria (core.audio_recording.DuplexRecorder): se SoundText si blocca
o il computer si spegne, andrebbe perso. TakeSaver ne scrive intanto una
copia su disco, nella cartella 'riprese/' accanto alle copie di recupero
(core.autosave), da un suo thread: il callback dell'audio non tocca mai il
disco e non cambia.

Per ogni ripresa ci sono un WAV a 24 bit (alla frequenza della scheda, con
l'intestazione aggiornata a ogni scrittura: si legge anche se il programma
muore a meta'), un .json con cio' che serve a rimetterla al suo posto (traccia,
punto di partenza, conteggio, latenza) e un file di blocco tenuto finche' la
ripresa e' viva. Tenuta o scartata la ripresa, la copia si toglie. Una copia
il cui blocco e' libero si propone al prossimo avvio (find_lost_takes,
gui.project_autosave).
"""

import glob
import json
import logging
import os
import threading
import time
import uuid
import wave
from dataclasses import dataclass
from typing import List, Optional

import numpy as np

log = logging.getLogger(__name__)

FLUSH_INTERVAL_S = 1.0       # ogni quanto si scrive: al massimo si perde questo
MIN_SECONDS = 0.5            # sotto questa durata, tolto il conteggio, non c'e' niente da recuperare


def _folder() -> str:
    from .autosave import RECOVERY_DIR
    return os.path.join(RECOVERY_DIR, "riprese")


def _paths(take_id: str):
    base = os.path.join(_folder(), f"ripresa_{take_id}")
    return base + ".wav", base + ".json", base + ".lock"


def _remove_files(take_id: str) -> None:
    wav_path, meta_path, lock_path = _paths(take_id)
    halfway = glob.glob(glob.escape(meta_path) + ".*.tmp")       # un .json interrotto a meta' (_write_atomic)
    for path in (wav_path, meta_path, lock_path, *halfway):
        try:
            os.remove(path)
        except OSError:
            pass


def _pcm24(samples: np.ndarray) -> bytes:
    ints = np.round(np.clip(samples, -1.0, 1.0) * 8388607.0).astype("<i4")
    return ints.view(np.uint8).reshape(-1, 4)[:, :3].tobytes()


class TakeSaver:
    """La copia su disco della ripresa di 'recorder' (un DuplexRecorder gia'
    avviato). info: i dati della ripresa per il .json (vedi LostTake). Se il
    disco non si puo' scrivere la registrazione continua, senza copia."""

    def __init__(self, recorder, info: dict, interval: float = FLUSH_INTERVAL_S):
        self.take_id = uuid.uuid4().hex[:12]
        self.active = False
        self._recorder = recorder
        self._info = dict(info)
        self._interval = interval
        self._next = 0                     # il primo blocco non ancora scritto
        self._alignment: Optional[float] = None
        self._file = None
        self._wav = None
        self._lock = None
        self._stop = threading.Event()
        self._thread: Optional[threading.Thread] = None

    def start(self) -> bool:
        from .autosave import _lock_file
        wav_path, _meta, lock_path = _paths(self.take_id)
        try:
            os.makedirs(_folder(), exist_ok=True)
            lock = _lock_file(lock_path)
            if not lock.tryLock(0):
                return False
            self._lock = lock
            self._write_info()
            self._file = open(wav_path, "wb")
            self._wav = wave.open(self._file, "wb")
            self._wav.setnchannels(len(self._recorder.channels))
            self._wav.setsampwidth(3)
            self._wav.setframerate(self._recorder.rate)
        except (OSError, ValueError):
            log.warning("la ripresa non si puo' copiare su disco mentre si registra", exc_info=True)
            self.discard()
            return False
        self.active = True
        self._thread = threading.Thread(target=self._run, name="copia-ripresa", daemon=True)
        self._thread.start()
        return True

    def _write_info(self) -> None:
        from .autosave import _write_atomic
        self._alignment = self._recorder.alignment_seconds
        info = {**self._info, "alignment_seconds": self._alignment, "saved_at": time.time()}
        _write_atomic(_paths(self.take_id)[1], json.dumps(info, ensure_ascii=False))

    def flush(self) -> None:
        """Scrive i blocchi arrivati dall'ultima volta."""
        chunks = self._recorder.chunks_from(self._next)
        if not chunks:
            return
        if self._alignment != self._recorder.alignment_seconds:            # nota dal primo blocco in poi
            self._write_info()                                             # prima dell'audio: chi lo trova ha gia' i dati
        self._wav.writeframes(_pcm24(np.concatenate(chunks, axis=0)))      # aggiorna anche l'intestazione
        self._file.flush()
        os.fsync(self._file.fileno())
        self._next += len(chunks)

    def _run(self) -> None:
        try:
            while not self._stop.wait(self._interval):
                self.flush()
            self.flush()
        except Exception:                  # disco pieno, tolto...: si continua a registrare in memoria
            log.warning("copia della ripresa interrotta", exc_info=True)

    def finish(self) -> None:
        """Fine della registrazione, da chiamare prima di recorder.stop()
        (che svuota i blocchi): scrive cio' che manca. La copia resta finche'
        la ripresa non si tiene o si scarta (discard)."""
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=5.0)
            if self._thread.is_alive():
                return                     # disco lentissimo: il file lo chiude il thread quando finisce il processo
            self._thread = None
        for f in (self._wav, self._file):
            try:
                if f is not None:
                    f.close()
            except Exception:
                log.debug("finish: errore ignorato", exc_info=True)
        self._wav = self._file = None

    def discard(self) -> None:
        """Ripresa tenuta o scartata: la copia non serve piu'."""
        self.finish()
        self.active = False
        if self._lock is not None:
            self._lock.unlock()
            self._lock = None
            _remove_files(self.take_id)


@dataclass
class LostTake:
    """Una ripresa rimasta su disco da una registrazione interrotta."""
    take_id: str
    path: str
    seconds: float             # senza il conteggio
    track_name: str
    project_name: str
    original_path: Optional[str]
    start_beat: float
    count_in_seconds: float
    alignment_seconds: float
    latency_ms: float
    input_profile: str
    input_channels: str
    saved_at: float

    def save(self, dest_dir: str):
        """La clip della ripresa, con il file convertito in dest_dir come una
        ripresa tenuta (core.audio_recording.save_take)."""
        from .audio_recording import Take, recorded_clip, save_take
        from .audio_tracks import read_wav
        from .i18n import tr
        samples, rate = read_wav(self.path)
        peak = float(np.max(np.abs(samples))) if len(samples) else 0.0
        take = Take(samples, rate, self.alignment_seconds, peak)
        path = save_take(take, dest_dir, f"{self.track_name} ripresa recuperata")
        return recorded_clip(tr("Ripresa recuperata"), path, self.start_beat, self.count_in_seconds,
                             self.alignment_seconds, self.latency_ms)

    def discard(self) -> None:
        _remove_files(self.take_id)


def find_lost_takes() -> List[LostTake]:
    """Le riprese interrotte, dalla piu' recente. Quelle in corso in un'altra
    finestra non compaiono; quelle vuote o illeggibili si tolgono."""
    from .audio_tracks import read_wav_info
    from .autosave import _lock_file
    folder = _folder()
    if not os.path.isdir(folder):
        return []
    found = []
    for name in os.listdir(folder):
        if not (name.startswith("ripresa_") and name.endswith(".json")):
            continue
        take_id = name[len("ripresa_"):-len(".json")]
        wav_path, meta_path, lock_path = _paths(take_id)
        lock = _lock_file(lock_path)
        if not lock.tryLock(0):
            continue                       # si sta registrando in un'altra finestra
        lock.unlock()
        try:
            with open(meta_path, encoding="utf-8") as f:
                meta = json.load(f)
            count_in = float(meta["count_in_seconds"])
            seconds = read_wav_info(wav_path).seconds - count_in
            if seconds < MIN_SECONDS:
                raise ValueError("ripresa vuota")
            found.append(LostTake(
                take_id=take_id, path=wav_path, seconds=seconds, track_name=str(meta["track_name"]),
                project_name=str(meta.get("project_name") or ""), original_path=meta.get("original_path") or None,
                start_beat=float(meta["start_beat"]), count_in_seconds=count_in,
                alignment_seconds=float(meta.get("alignment_seconds") or 0.0),
                latency_ms=float(meta.get("latency_ms") or 0.0),
                input_profile=str(meta.get("input_profile") or ""),
                input_channels=str(meta.get("input_channels") or ""),
                saved_at=float(meta.get("saved_at") or os.path.getmtime(wav_path))))
        except (OSError, ValueError, TypeError, KeyError, AttributeError):
            _remove_files(take_id)
    found.sort(key=lambda t: t.saved_at, reverse=True)
    return found

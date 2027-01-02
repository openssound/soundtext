"""
L'ascolto di «Da audio a brano»: la registrazione, la trascrizione (core.audio_song) o tutte e due, sullo stesso tempo.

Tutto sta sui secondi della registrazione: la trascrizione comincia dove comincia la prima battuta. Cosi' passando dall'una all'altra
il punto resta quello.
"""

import copy
from typing import Callable, Dict, Optional, Sequence, Tuple

import numpy as np

from .audio_song import STEPS, piece_text

RECORDING, SONG, BOTH = "recording", "song", "both"
LISTEN_RATE = 48000
CLICK_SECONDS = 0.04
PIECE_BARS = 4
LOUDEST = 0.89                    # il picco piu' alto che si lascia uscire


def click_track(frames: int, rate: int, tempo: float, start: float) -> np.ndarray:
    """Un clic a ogni quarto, piu' acuto e piu' forte sul primo della battuta."""
    out = np.zeros(frames, np.float32)
    t = np.arange(int(CLICK_SECONDS * rate)) / rate
    strong, weak = (level * np.sin(2 * np.pi * hz * t) * np.exp(-t / 0.008) for level, hz in ((0.8, 1760), (0.45, 1175)))
    beat = 60 / tempo
    first = int(np.ceil(-start / beat))
    for k in range(first, int((frames / rate - start) / beat) + 1):
        a = int(round((start + k * beat) * rate))
        sound = (strong if k % 4 == 0 else weak)[:max(0, frames - a)]
        if a >= 0:
            out[a:a + len(sound)] += sound
    return out


def stereo_at(samples: np.ndarray, rate: int, new_rate: int = LISTEN_RATE) -> np.ndarray:
    """La registrazione in stereo, alla frequenza dell'ascolto."""
    from .audio_tracks import resample_hq
    samples = np.asarray(samples, np.float32)
    samples = samples.reshape(len(samples), -1)[:, :2]
    if rate != new_rate:
        samples = np.asarray(resample_hq(samples, rate, new_rate), np.float32)
    return np.repeat(samples, 2, axis=1) if samples.shape[1] == 1 else samples


class SongListener:
    """L'audio da ascoltare. Si usa da un thread alla volta.

    La trascrizione si suona a pezzi di PIECE_BARS battute, una parte alla volta, e i pezzi si tengono: una nota cambiata ne rifa' uno
    solo. Si comincia da quello che si ascolta; gli altri arrivano mentre suona ('deliver')."""

    def __init__(self, samples: np.ndarray, rate: int, render: Optional[Callable] = None):
        """'render'(progetto, traccia, stop_check) -> (campioni float, frequenza) della traccia da sola; serve ai test."""
        self.recording = stereo_at(samples, rate)
        peak = float(np.abs(self.recording).max()) if len(self.recording) else 0.0
        self.recording = self.recording * np.float32(LOUDEST / peak) if peak > 0 else self.recording
        self._render = render or _render_track
        self._pieces: Dict[tuple, Tuple[int, np.ndarray]] = {}
        self._gain: Optional[float] = None

    @property
    def frames(self) -> int:
        return len(self.recording)

    def _piece(self, key: tuple, project, track, text: str, tempo: float, at: float, stop_check) -> Tuple[int, np.ndarray]:
        """(primo campione, campioni int16) di un pezzo che comincia a 'at' secondi della registrazione."""
        found = self._pieces.pop(key, None)
        if found is None:
            part = copy.copy(track)
            part.text = text
            samples, rate = self._render(project, part, stop_check)
            samples = np.asarray(samples, np.float32)
            rate = rate * tempo / float(project.tempo_bpm)  # il tempo del brano e' arrotondato: in un brano lungo scapperebbe
            first = max(0, int(np.ceil(at * LISTEN_RATE)))
            last = max(first, min(self.frames, int((at + max(0, len(samples) - 1) / rate) * LISTEN_RATE) + 1))
            out = np.zeros((last - first, 2), np.int16)
            if len(samples) and last > first:
                where = (np.arange(first, last, dtype=float) / LISTEN_RATE - at) * rate
                places = np.arange(len(samples), dtype=float)
                for side in range(2):
                    out[:, side] = np.clip(np.rint(np.interp(where, places, samples[:, side]) * 32767), -32768, 32767)
            found = first, out
        self._pieces[key] = found                           # in fondo: quello usato da meno tempo esce per primo
        return found

    def _forget(self):
        """Per cinque parti lunghe quanto la registrazione, con le code, e qualche versione di prima."""
        room = 9 * self.frames + 60 * LISTEN_RATE
        used = sum(len(x) for _first, x in self._pieces.values())
        while used > room and len(self._pieces) > 1:
            used -= len(self._pieces.pop(next(iter(self._pieces)))[1])

    def listen(self, what: str, project=None, notes: Optional[Dict[str, list]] = None, tempo: float = 0.0, start: float = 0.0,
               solo: Sequence[str] = (), click: bool = False, position: float = 0.0, deliver: Optional[Callable] = None,
               stop_check: Optional[Callable] = None) -> Tuple[np.ndarray, int]:
        """(campioni int16 stereo, frequenza), lunghi quanto la registrazione. 'notes': le note di ogni traccia, per nome. 'solo': le
        tracce da sentire, tutte se vuoto; il livello non cambia ascoltandone una sola. 'deliver'(campioni, frequenza) riceve intanto
        quello che c'e', cominciando da 'position' (secondi). Si ferma con RuntimeError se 'stop_check' risponde True."""
        stopped = stop_check or (lambda: False)
        song = None
        if what != RECORDING and project is not None:
            song = np.zeros_like(self.recording)
            self._play_song(song, project, notes or {}, tempo, start, set(solo), position, stopped,
                            (lambda: deliver(*self._mixed(what, song, tempo, start, click))) if deliver else None)
        return self._mixed(what, song, tempo, start, click)

    def _play_song(self, song, project, notes, tempo, start, solo, position, stopped, deliver):
        step = 15 / tempo
        size = PIECE_BARS * STEPS
        tracks = [t for t in project.tracks if notes.get(t.name)]
        count = max((n.step for t in tracks for n in notes[t.name]), default=0) // size + 1
        here = min(count - 1, max(0, int((position - start) / step // size)))
        pending, done = [], 0
        for offset in range(count):                         # da dove si ascolta in poi, poi dall'inizio
            i = (here + offset) % count
            pending.append([(t, i, piece_text(notes[t.name], i * size, (i + 1) * size)) for t in tracks])
        ready, next_delivery = 0, 1
        for block in pending:
            i, missing, together = block[0][1] if block else 0, False, np.zeros((0, 2), np.float32)
            for track, i, text in block:
                if not text or (solo and track.name not in solo and self._gain is not None):
                    continue
                if stopped():
                    raise RuntimeError("")
                at = start + i * size * step
                key = (i, text, track.instrument_name, track.volume, float(project.tempo_bpm), tempo, start)
                missing = missing or key not in self._pieces
                first, samples = self._piece(key, project, track, text, tempo, at, stopped)
                sound = samples.astype(np.float32) / 32767
                if self._gain is None:                      # quanto suona tutto insieme, per pareggiare la registrazione
                    if len(sound) > len(together):
                        together = np.concatenate([together, np.zeros((len(sound) - len(together), 2), np.float32)])
                    together[:len(sound)] += sound
                if not solo or track.name in solo:
                    song[first:first + len(sound)] += sound
            if self._gain is None and len(together):
                a = max(0, int((start + i * size * step) * LISTEN_RATE))
                length = min(len(together), int(size * step * LISTEN_RATE))
                mine, its = (float(np.sqrt((x ** 2).mean())) if x.size else 0.0 for x in (together[:length], self.recording[a:a + length]))
                if mine > 1e-4 and its > 1e-4:
                    self._gain = its / mine
            done += 1
            ready += missing
            if deliver is not None and ready >= next_delivery and missing and done < len(pending):
                deliver()
                next_delivery = 2 * ready                   # ogni volta il doppio: mescolare tutto costa anche lui
        self._forget()

    def _mixed(self, what: str, song, tempo: float, start: float, click: bool) -> Tuple[np.ndarray, int]:
        out = np.zeros_like(self.recording) if what == SONG and song is not None else self.recording.copy()
        if song is not None:
            out += np.float32(self._gain or 1.0) * song     # forti uguale: il confronto e' sulle note
            if what == BOTH:
                out *= np.float32(0.7)
        if click and tempo:
            out += click_track(self.frames, LISTEN_RATE, tempo, start)[:, None]
        peak = float(np.abs(out).max()) if len(out) else 0.0
        if peak > LOUDEST:
            out *= np.float32(LOUDEST / peak)
        return np.rint(out * 32767).astype(np.int16), LISTEN_RATE

    def forget_level(self):
        """Dopo un'analisi nuova il livello si pareggia da capo."""
        self._gain = None


def _render_track(project, track, stop_check):
    from .playback import render_project_mix
    return render_project_mix(project, tracks=[track], master=False, allow_empty=True, stop_check=stop_check)

"""
«Da audio a brano»: da una registrazione con piu' strumenti a cinque parti (melodia, accompagnamento, accordi, basso, batteria), solo
numpy.

Tre passi, separati perche' il primo e' lento e gli altri no:
- analyze_song: l'analisi. Trova le note possibili di ogni parte con la loro sicurezza, gli accordi e l'estensione della melodia;
- select_notes: le note scelte (cursore dell'accompagnamento, accordi corretti, estensione, note tolte o rimesse a mano);
- build_project: il brano.

La parte degli accordi non e' una trascrizione: tiene gli accordi riconosciuti, perche' quelli tenuti piano sotto altri strumenti
nell'accompagnamento si perdono.

Come funziona l'analisi (tutte le posizioni sono in sedicesimi, la griglia viene dal tempo e dall'inizio della prima battuta):
 1. la registrazione si porta al La 440, leggendola un po' piu' piano o piu' in fretta;
 2. lo spettro ha tre punti per semitono, con finestre lunghe per i bassi e corte per gli acuti. Un filtro mediano nel tempo tiene
    cio' che resta fermo e toglie i colpi;
 3. ogni istante si scompone in note con armoniche ideali, due volte: il suono tenuto ('held') e solo cio' che cresce ('rise'),
    cioe' le note che partono;
 4. le battute che si somigliano si mediano fra loro, e gli errori isolati si riducono;
 5. basso e melodia sono linee a una voce: il percorso piu' credibile fra le note possibili (programmazione dinamica);
 6. gli accordi, uno per mezza battuta; l'accompagnamento sono le note che partono, tolte quelle della melodia;
 7. cassa e rullante: dai colpi piu' chiari si impara come suonano in quel brano, poi ogni sedicesimo si scompone. Il charleston
    viene dalla crescita del suono negli acuti.

Nessuna scelta casuale: la stessa registrazione da' sempre le stesse note.
"""

from dataclasses import dataclass, field, replace
from functools import lru_cache
from typing import Callable, Dict, List, Optional, Sequence, Tuple

import numpy as np

from .i18n import tr

RATE = 44100
STEPS = 16                        # sedicesimi per battuta: per ora solo 4/4
HALF = 8                          # un accordo per mezza battuta
MIN_BARS = 2
MELODY, COMP, HARMONY, BASS, DRUMS = "melody", "comp", "harmony", "bass", "drums"
PARTS = (MELODY, COMP, HARMONY, BASS, DRUMS)
DEFAULT_AMOUNT = 35               # il cursore dell'accompagnamento all'inizio
LEAST_SHARE = 0.35                # la quota di note che resta col cursore a 0
DEFAULT_INSTRUMENTS = {MELODY: "Tenor_Sax", COMP: "Electric_Piano_1", HARMONY: "Clean_Guitar", BASS: "Bass", DRUMS: "Drums"}
# Il ruolo per i volumi (core/auto_balance.py). Gli accordi non sono "pad": starebbero 10 dB sotto la melodia, e non si sentirebbero
ROLES = {MELODY: "melody", COMP: "comp", HARMONY: "comp", BASS: "bass", DRUMS: "drums"}

# I tipi di accordo: semitoni sopra la fondamentale
QUALITIES = {"": (0, 4, 7), "m": (0, 3, 7), "7": (0, 4, 7, 10), "maj7": (0, 4, 7, 11), "m7": (0, 3, 7, 10), "m7b5": (0, 3, 6, 10)}
CHORDS = [(root, quality) for root in range(12) for quality in QUALITIES]
CHORD_PCS = [frozenset((root + i) % 12 for i in QUALITIES[quality]) for root, quality in CHORDS]
MAJOR = (0, 2, 4, 5, 7, 9, 11)

LOW, HIGH = 26, 96                # le note MIDI in cui si scompone il suono
BASS_LOW, BASS_HIGH = 28, 52      # Mi 1 - Mi 3
LINE_LOW, LINE_HIGH = 50, 96      # dove si cerca la melodia
COMP_LOW, COMP_HIGH = 48, 74      # Do 3 - Re 5
MELODY_SPAN = 21                  # semitoni dell'estensione della melodia
HOP = 1024
BANDS = np.arange(25, 115, 1 / 3)            # l'altezza (MIDI) di ogni punto dello spettro
LONG_WINDOWS = ((16384, 0, 57), (8192, 57, 76), (4096, 76, 200))         # campioni, e fra quali altezze valgono
SHORT_WINDOWS = ((8192, 0, 57), (4096, 57, 200))
PARTIALS = 14
SILENCE = 1e-3                    # sotto questo massimo una registrazione e' muta
FIRST_SOUND = 0.1                 # quanto conta, per trovare l'inizio della battuta, il punto in cui comincia la musica
UNSURE_TEMPO = 0.4               # sotto questa regolarita' il tempo va controllato

Progress = Callable[[float], Optional[bool]]


class AudioSongError(ValueError):
    """La registrazione non si puo' usare: il messaggio e' per chi compone."""


class AnalysisCancelled(Exception):
    """L'analisi e' stata annullata ('progress' ha risposto False)."""


@dataclass(frozen=True)
class SongOptions:
    tempo: float = 0.0            # al minuto, anche con decimali; 0: si stima
    start: Optional[float] = None            # a quanti secondi comincia la prima battuta; None: si stima


@dataclass(frozen=True)
class SongNote:
    """Una nota, o un colpo di batteria (pitch 0 e il suo nome). Posizione e durata in sedicesimi."""
    step: int
    length: int
    pitch: int
    velocity: int = 90
    name: str = ""
    certainty: float = 1.0        # 1 la piu' sicura, 0 la meno: l'ordine in cui il cursore le toglie

    @property
    def key(self) -> Tuple[int, object]:
        """Come si indica la nota quando la si sceglie a mano."""
        return self.step, self.name or self.pitch


@dataclass(frozen=True)
class SongChord:
    """L'accordo di una mezza battuta."""
    root: int
    quality: str
    certain: bool = True

    @property
    def pcs(self) -> frozenset:
        return frozenset((self.root + i) % 12 for i in QUALITIES[self.quality])


@dataclass
class SongAnalysis:
    tempo: float
    start: float
    tempo_certain: bool
    tuning: float                 # scarto dal La 440, in semitoni
    steps: int                    # battute intere, in sedicesimi
    chords: List[SongChord]
    notes: Dict[str, List[SongNote]]         # le note possibili di ogni parte, in ordine di tempo
    melody_range: Tuple[int, int]

    @property
    def warning(self) -> str:
        """L'avviso per chi compone, "" se non serve."""
        return "" if self.tempo_certain else tr("Non sono sicuro del tempo. Controllalo con il clic prima di proseguire.")


@dataclass
class SongChoices:
    amount: float = DEFAULT_AMOUNT           # il cursore: 0 solo le note piu' sicure, 100 tutte
    chords: Dict[int, Tuple[int, str]] = field(default_factory=dict)       # accordi corretti: mezza battuta -> (fondamentale, tipo)
    melody_range: Optional[Tuple[int, int]] = None                         # None: quella dell'analisi
    by_hand: Dict[Tuple[str, int, object], bool] = field(default_factory=dict)        # (parte, *nota.key) -> tenuta o no
    high_sound: str = "hihat"     # il suono degli acuti della batteria


# ---------------------------------------------------------------- lo spettro

def _spectra(x: np.ndarray, centers: np.ndarray, size: int) -> np.ndarray:
    """I moduli dello spettro nelle finestre centrate su questi campioni (fuori dalla registrazione c'e' silenzio)."""
    window = np.hanning(size).astype(np.float32)
    padded = np.pad(x, size)
    first = np.clip(np.asarray(centers, int) + size // 2, 0, len(x) + size - 1)
    out = np.empty((len(first), size // 2 + 1), np.float32)
    block = max(16, (1 << 21) // size)
    for i in range(0, len(first), block):
        frames = padded[first[i:i + block, None] + np.arange(size)]
        out[i:i + block] = np.abs(np.fft.rfft(frames * window, axis=1)) * (4 / size)
    return out


@lru_cache(maxsize=None)
def _band_matrix(size: int) -> np.ndarray:
    """Dai punti della trasformata alle altezze di BANDS."""
    freqs = np.fft.rfftfreq(size, 1 / RATE)
    pitch = np.where(freqs > 0, 69 + 12 * np.log2(np.maximum(freqs, 1) / 440), -99)
    width = np.maximum(0.3, 12 / np.log(2) * 1.2 * RATE / size / _hz(BANDS))           # la risoluzione della finestra, in semitoni
    away = np.abs(pitch[:, None] - BANDS) / width
    matrix = np.exp(-0.5 * away ** 2) * (away < 3)
    return (matrix / np.maximum(np.linalg.norm(matrix, axis=0), 1e-9)).astype(np.float32)


def _hz(pitch):
    return 440 * 2 ** ((np.asarray(pitch, float) - 69) / 12)


def _pitch_spectrum(x: np.ndarray, centers: np.ndarray, windows) -> np.ndarray:
    out = np.zeros((len(centers), len(BANDS)), np.float32)
    for size, low, high in windows:
        part = (BANDS >= low) & (BANDS < high)
        matrix = _band_matrix(size)[:, part]
        for i in range(0, len(centers), 512):
            out[i:i + 512, part] = _spectra(x, centers[i:i + 512], size) @ matrix
    return out


def _tone_spectra(tones: np.ndarray) -> np.ndarray:
    """Lo spettro di suoni fermi (uno per riga, lunghi come la finestra piu' lunga), come lo vede _pitch_spectrum."""
    out = np.zeros((len(tones), len(BANDS)), np.float32)
    for size, low, high in LONG_WINDOWS:
        part = (BANDS >= low) & (BANDS < high)
        first = (tones.shape[1] - size) // 2
        window = np.hanning(size).astype(np.float32)
        out[:, part] = (np.abs(np.fft.rfft(tones[:, first:first + size] * window, axis=1)) * (4 / size)).astype(np.float32) @ (
            _band_matrix(size)[:, part])
    return out


def _sine(hz: float, phase: float = 0.0) -> np.ndarray:
    return np.sin((2 * np.pi * hz / RATE) * np.arange(LONG_WINDOWS[0][0]) + phase).astype(np.float32)


@lru_cache(maxsize=None)
def _note_shapes() -> np.ndarray:
    """Lo spettro di ogni nota ideale, con armoniche che calano piano e poi in fretta, e di un rumore a bande."""
    falls = (0.6, 1.4)
    count = HIGH - LOW + 1
    tones = np.zeros((2 * count, LONG_WINDOWS[0][0]), np.float32)
    for i, hz in enumerate(_hz(np.arange(LOW, HIGH + 1))):
        for k in range(1, 16):
            if hz * k < 9000:
                partial = _sine(hz * k, k * k)
                for j, fall in enumerate(falls):
                    tones[j * count + i] += partial / k ** fall
    shapes = np.concatenate([_tone_spectra(tones), _noise_shapes()])
    shapes = (shapes / np.linalg.norm(shapes, axis=1, keepdims=True)) ** 0.7
    return shapes / np.linalg.norm(shapes, axis=1, keepdims=True)


def _noise_shapes() -> np.ndarray:
    return np.exp(-0.5 * ((BANDS - np.arange(28, 116, 12)[:, None]) / 7) ** 2).astype(np.float32)


@lru_cache(maxsize=None)
def _partial_shapes() -> np.ndarray:
    """(nota, armonica, banda): dove cade ogni armonica di ogni nota."""
    thirds = np.rint((np.arange(LOW, HIGH + 1)[:, None] + 12 * np.log2(np.arange(1, PARTIALS + 1))) * 3).astype(int)
    known = [third for third in np.unique(thirds) if _hz(third / 3) < 12000]
    spectra = _tone_spectra(np.stack([_sine(float(_hz(third / 3))) for third in known]))
    spectra = np.concatenate([spectra, np.zeros((1, len(BANDS)), np.float32)])          # l'ultima: le armoniche troppo acute
    return spectra[np.where(thirds <= known[-1], np.searchsorted(known, thirds), len(known))]


def _fit(spectrum: np.ndarray, shapes: np.ndarray, rounds: int, sparse: float = 1e-6, start: Optional[np.ndarray] = None) -> np.ndarray:
    """Quanto di ogni forma serve per rifare lo spettro (sempre >= 0), coi passi moltiplicativi."""
    wanted = spectrum @ shapes.T
    gram = shapes @ shapes.T
    out = np.maximum(wanted, 1e-6) if start is None else start
    for _ in range(rounds):
        out = out * (wanted / (out @ gram + sparse))
    return out


def _notes_in(spectrum: np.ndarray, rounds: int) -> np.ndarray:
    """(istante, nota): la forza di ogni nota."""
    spectrum = spectrum ** 0.7
    shapes = _note_shapes()
    found = _fit(spectrum, shapes, rounds, 1e-3 * float((spectrum @ shapes.T).max()) + 1e-6)
    count = HIGH - LOW + 1
    return found[:, :count] + found[:, count:2 * count]


def _steady(spectrum: np.ndarray, frames: int) -> np.ndarray:
    """Cio' che resta fermo nel tempo: i colpi durano poco e spariscono."""
    padded = np.pad(spectrum, ((frames // 2, frames // 2), (0, 0)), mode="edge")
    middle = np.empty_like(spectrum)
    for i in range(0, len(spectrum), 1024):
        part = padded[i:i + 1024 + frames - 1]
        middle[i:i + 1024] = np.median(np.lib.stride_tricks.sliding_window_view(part, frames, axis=0), axis=-1)
    return spectrum * middle ** 2 / (middle ** 2 + np.maximum(spectrum - middle, 0) ** 2 + 1e-12)


# ---------------------------------------------------------------- gli indizi di ogni sedicesimo

@dataclass
class _Clues:
    """Una riga per sedicesimo."""
    held: Dict[int, np.ndarray]   # la forza delle note tenute, col filtro di 5, 9 e 15 istanti
    rise: np.ndarray              # la forza delle note che partono
    steady: np.ndarray            # lo spettro tenuto, e quello che cresce
    growing: np.ndarray
    bass_attack: np.ndarray       # quanto crescono le armoniche di ogni nota del basso
    bass_level: np.ndarray        # e quanto sono forti in mezzo al sedicesimo
    bass_start: np.ndarray        # quanto crescono INSIEME le armoniche: un altro strumento ne alza solo alcune
    line_start: np.ndarray
    drums: Dict[str, np.ndarray]  # la crescita nelle fasce di cassa, rullante (corpo e rumore) e charleston
    prints: np.ndarray            # (sedicesimo, prima/colpo/dopo, fascia): l'impronta dei colpi


def _read_clues(x: np.ndarray, at: np.ndarray, step: float, tick: Callable[[float], None]) -> _Clues:
    """'at': il campione in cui comincia ogni sedicesimo, 'step' la sua durata in campioni."""
    def around(size: int, seconds: Sequence[float], read: Callable[[np.ndarray], np.ndarray]) -> np.ndarray:
        """read(spettri), con gli spettri (sedicesimo, istante, frequenza) attorno all'inizio di ogni sedicesimo; a pezzi, perche' di un
        brano lungo non starebbero in memoria."""
        return np.concatenate([read(_spectra(x, (some[:, None] + np.array(seconds) * RATE).ravel(), size).reshape(len(some), len(seconds), -1))
                               for some in np.array_split(at, max(1, len(at) // 256))])

    frames = np.arange(0, len(x) + HOP, HOP)
    spectrum = _pitch_spectrum(x, frames, LONG_WINDOWS)
    tick(0.25)

    def each_step(values: np.ndarray, a: float, b: float) -> np.ndarray:
        first = np.ceil((at + a * RATE) / HOP).astype(int)
        last = np.maximum(((at + step + b * RATE) / HOP).astype(int) + 1, first + 1)
        total = np.concatenate([np.zeros((1, values.shape[1])), np.cumsum(values, axis=0, dtype=np.float64)])
        first, last = np.clip(first, 0, len(values) - 1), np.clip(last, 1, len(values))
        return ((total[last] - total[first]) / np.maximum(last - first, 1)[:, None]).astype(np.float32)

    held = {}
    for frames_ in (5, 9, 15):
        held[frames_] = each_step(_notes_in(_steady(spectrum, frames_), 40), 0.02, 0.02)
        tick(0.25 + frames_ / 15 * 0.15)
    steady = each_step(_steady(spectrum, 7), 0.03, 0.0)

    before, after = (-0.085, -0.065, -0.045), (0.055, 0.075, 0.095, 0.115)
    near = _pitch_spectrum(x, (at[:, None] + np.array(before + after) * RATE).ravel(), SHORT_WINDOWS).reshape(len(at), 7, -1)
    growing = np.maximum(near[:, 3:].mean(1) - near[:, :3].mean(1), 0)
    rise = _notes_in(growing, 100)
    tick(0.5)

    bass_notes, line_notes = np.arange(BASS_LOW, BASS_HIGH + 1), np.arange(LINE_LOW, LINE_HIGH + 1)
    bass_attack = around(8192, (-0.061, -0.055, -0.049, 0.049, 0.055, 0.061), lambda spectra: _harmonics(
        np.log1p(200 * spectra[:, 3:]).mean(1) - np.log1p(200 * spectra[:, :3]).mean(1), bass_notes, 8192, (2, 3, 4, 5)).mean(-1))
    bass_level = around(4096, np.array((0.35, 0.5, 0.65, 0.85)) * step / RATE, lambda spectra: _harmonics(
        np.log1p(200 * spectra).mean(1), bass_notes, 4096, (2, 3, 4, 5, 6)).mean(-1))
    tick(0.6)
    edges = (-0.07, -0.05, -0.03, 0.03, 0.05, 0.07)
    bass_start = around(4096, edges, lambda spectra: np.sort(_together(spectra, bass_notes, 4096, 5), 2)[:, :, 2])
    line_start = around(2048, edges, lambda spectra: np.sort(_together(spectra, line_notes, 2048, 4), 2)[:, :, 1])
    tick(0.7)
    return _Clues(held, rise, steady, growing, bass_attack, bass_level, bass_start, line_start, _drum_growth(x, at), _prints(around))


def _harmonics(spectra: np.ndarray, pitches: np.ndarray, size: int, numbers: Sequence[int]) -> np.ndarray:
    """(istante, nota, armonica): il massimo attorno a ogni armonica."""
    bins = np.rint(_hz(pitches)[:, None] * np.array(numbers) * size / RATE).astype(int)
    return np.max([spectra[:, bins + d] for d in (-1, 0, 1)], axis=0)


def _together(spectra: np.ndarray, pitches: np.ndarray, size: int, count: int) -> np.ndarray:
    """(sedicesimo, nota, armonica): di quanto cresce ogni armonica fra i primi tre istanti e gli altri tre."""
    bins = _hz(pitches)[:, None] * np.arange(1, count + 1) * size / RATE
    whole = bins.astype(int)
    part = (bins - whole).astype(np.float32)
    top = spectra.shape[2] - 1
    level = np.log((1 - part) * spectra[:, :, np.minimum(whole, top)] + part * spectra[:, :, np.minimum(whole + 1, top)] + 1e-4)
    return level[:, 3:].max(1) - level[:, :3].mean(1)


def _drum_growth(x: np.ndarray, at: np.ndarray, rate: int = RATE) -> Dict[str, np.ndarray]:
    hop, lag = 256, 3
    centers = np.arange(0, len(x) + hop, hop)
    bands = {"kick": (2048, 35, 110), "snare": (1024, 1500, 5000), "body": (1024, 160, 400), "hihat": (1024, 7500, 16000)}
    growth = {name: np.zeros(len(centers)) for name in bands}
    for size in (1024, 2048):
        freqs = np.fft.rfftfreq(size, 1 / rate)
        for i in range(0, len(centers), 2048):
            a = max(0, i - lag)
            level = _spectra(x, centers[a:i + 2048], size)
            for name, (wanted, low, high) in bands.items():
                if wanted == size:
                    log = np.log1p(300 * level[:, (freqs >= low) & (freqs < high)])
                    growth[name][a + lag:a + len(log)] = np.maximum(log[lag:] - log[:-lag], 0).mean(1)
    first, last = ((at - 0.03 * rate) / hop).astype(int), ((at + 0.035 * rate) / hop).astype(int)
    places = np.clip(first[:, None] + np.arange(int((last - first).max()) + 1), 0, len(centers) - 1)
    return {name: values[places].max(1) for name, values in growth.items()}


_PRINT_EDGES = np.array([30, 55, 80, 110, 150, 200, 270, 360, 480, 640, 850, 1100, 1450, 1900, 2500, 3200, 4100, 5200, 6500, 8000,
                         9800, 12000, 16000])


def _prints(around) -> np.ndarray:
    """In scala lineare: in scala logaritmica una cassa sopra una nota di basso sembra debole e si perde."""
    bands = list(zip(_PRINT_EDGES[:-1], _PRINT_EDGES[1:]))
    hit, after = np.arange(-0.012, 0.046, 0.0058), np.arange(0.09, 0.131, 0.01)
    parts = []
    for size, before, low in ((4096, (-0.064, -0.055, -0.046), True), (1024, (-0.034, -0.026, -0.019), False)):
        freqs = np.fft.rfftfreq(size, 1 / RATE)
        masks = np.array([(freqs >= a) & (freqs < b) for a, b in bands if (b <= 270) == low], np.float32).T

        def read(spectra):
            level = spectra ** 2 @ masks / (4 if low else 1)
            return np.stack([level[:, :3].mean(1), level[:, 3:3 + len(hit)].max(1), level[:, 3 + len(hit):].mean(1)], 1)
        parts.append(around(size, np.concatenate([before, hit, after]), read))
    return np.sqrt(np.concatenate(parts, 2))              # le fasce basse sono le prime


# ---------------------------------------------------------------- le battute simili

def _alike(rows: np.ndarray, most: int, least: float) -> np.ndarray:
    """(battuta, battuta): il peso di ogni battuta simile, sopra la somiglianza 'least'."""
    bars = len(rows) // STEPS
    flat = rows[:bars * STEPS].reshape(bars, -1)
    flat = flat / np.maximum(np.linalg.norm(flat, axis=1, keepdims=True), 1e-9)
    near = flat @ flat.T
    np.fill_diagonal(near, 0)
    weights = np.zeros_like(near)
    for i in range(bars):
        best = np.argsort(-near[i], kind="stable")[:most]
        best = best[near[i, best] > least]
        weights[i, best] = (near[i, best] - least) / (1 - least)
    return weights


def _blend(rows: np.ndarray, weights: np.ndarray, share: float) -> np.ndarray:
    """Ogni battuta mescolata con la media di quelle simili."""
    bars = len(weights)
    flat = rows[:bars * STEPS].reshape(bars, -1)
    total = weights.sum(1)
    mean = np.where(total[:, None] > 0, weights @ flat / np.maximum(total, 1e-9)[:, None], flat)
    amount = (share * np.minimum(total, 1))[:, None]
    out = rows.copy()
    out[:bars * STEPS] = ((1 - amount) * flat + amount * mean).reshape(-1, *rows.shape[1:])
    return out


def _blend_chords(rows: np.ndarray, chords: List[int], share: float, moved: bool) -> np.ndarray:
    """Ogni mezza battuta con le altre nello stesso posto e con lo stesso accordo; con 'moved', con ogni accordo dello stesso
    genere, spostato sulla fondamentale."""
    count = min(len(rows) // HALF, len(chords))
    parts = rows[:count * HALF].reshape(count, HALF, -1)
    flat = parts.reshape(count, -1)
    size = np.maximum(np.linalg.norm(flat, axis=1), 1e-9)
    out = rows.copy()
    for i in range(count):
        total, weight = 0.0, 0.0
        for k in range(i % 2, count, 2):
            if k == i or (_triad(chords[k])[1] != _triad(chords[i])[1] if moved else chords[k] != chords[i]):
                continue
            other = parts[k]
            shift = (CHORDS[chords[i]][0] - CHORDS[chords[k]][0] + 5) % 12 - 5 if moved else 0
            if shift:
                other = np.zeros_like(parts[k])
                other[:, max(shift, 0):other.shape[1] + min(shift, 0)] = parts[k][:, max(-shift, 0):other.shape[1] - max(shift, 0)]
            length = np.linalg.norm(other) if shift else size[k]
            alike = max(float((other * parts[i]).sum() / (length * size[i] + 1e-9)) - 0.5, 0) ** 2
            total, weight = total + alike * other, weight + alike
        if weight > 0:
            amount = share * min(1, weight / 0.3)
            out[i * HALF:(i + 1) * HALF] = (1 - amount) * parts[i] + amount * total / weight
    return out


def _triad(chord: int) -> Tuple[int, str]:
    root, quality = CHORDS[chord]
    return root, {"": "", "7": "", "maj7": "", "m": "m", "m7": "m", "m7b5": "dim"}[quality]


# ---------------------------------------------------------------- accordi

def _find_chords(clues: _Clues, alike: np.ndarray, only_triads: bool = False) -> List[int]:
    """Il percorso piu' credibile, un accordo (indice in CHORDS) per mezza battuta."""
    held, rise = (_blend(rows, alike, 0.8) ** 1.4 for rows in (clues.held[15], clues.rise))
    count = len(held) // HALF

    def classes(rows, low, high):
        out = np.zeros((len(rows), 12))
        for pitch in range(low, high):
            out[:, pitch % 12] += rows[:, pitch - LOW]
        out = out[:count * HALF].reshape(count, HALF, 12).sum(1)
        return out / np.maximum(out.sum(1, keepdims=True), 1e-9)

    sound = classes(held, 43, 80)
    bass = (classes(held, 28, 50) + classes(rise, 28, 50)) / 2
    bass[1::2] = bass[0:count - count % 2:2]                # il basso conta a inizio battuta
    allowed = [j for j, (_root, quality) in enumerate(CHORDS) if not only_triads or quality in ("", "m")]
    score = np.zeros((count, len(allowed)))
    for column, j in enumerate(allowed):
        root, quality = CHORDS[j]
        tones = QUALITIES[quality]
        weight = np.full(12, -0.2)
        for interval, value in zip(tones, (1.15, 1.0, 0.9, 1.15)):
            weight[(root + interval) % 12] = value
        score[:, column] = sound @ weight + 0.8 * bass[:, root] - 0.15 * (len(tones) > 3) - 0.06 * (quality == "m7b5")
    scale = _scale([allowed[j] for j in score.argmax(1)])
    score -= 0.04 * np.array([sum(pc not in scale for pc in CHORD_PCS[j]) for j in allowed])
    change = 0.12 * (1 - np.eye(len(allowed)))
    return [allowed[j] for j in _best_path(score, lambda _i: -change)[0]]


def _scale(chords: Sequence[int]) -> set:
    """Le note della tonalita' (maggiore, o la sua relativa minore) che contiene piu' note di questi accordi."""
    weight = np.zeros(12)
    for j in chords:
        root, kind = _triad(j)
        for interval in (0, 4 if kind == "" else 3, 7):
            weight[(root + interval) % 12] += 1
    tonic = max(range(12), key=lambda t: sum(weight[(t + i) % 12] for i in MAJOR))
    return {(tonic + i) % 12 for i in MAJOR}


def _best_path(score: np.ndarray, gain: Callable[[int], np.ndarray]) -> Tuple[List[int], float]:
    """Una scelta per riga: la somma dei punteggi piu' gain(riga)[da, a]. Ritorna anche il punteggio medio."""
    total, back = score[0].astype(float), []
    for i in range(1, len(score)):
        ways = total[:, None] + gain(i)
        best = ways.argmax(0)
        back.append(best)
        total = ways[best, np.arange(score.shape[1])] + score[i]
    path = [int(total.argmax())]
    for best in reversed(back):
        path.append(int(best[path[-1]]))
    return path[::-1], float(total.max()) / len(score)


# ---------------------------------------------------------------- le linee: basso e melodia

def _line(score: np.ndarray, attack: np.ndarray, silence: float, change: float, entering: float) -> Tuple[List[int], float]:
    """La linea a una voce piu' credibile (l'ultima colonna e' il silenzio). Cambiare nota costa, di piu' se il salto e' ampio e di
    meno se in quel punto la nota nuova si sente partire."""
    count = score.shape[1]
    places = np.arange(count)
    cost = np.full((count + 1, count + 1), change)
    cost[:count, :count] += 0.01 * np.minimum(np.abs(places[:, None] - places), 14)
    np.fill_diagonal(cost, 0)
    other = 1 - np.eye(count + 1)
    start = np.pad(entering * (np.clip(attack, 0, 1.5) - 0.5), ((0, 0), (0, 1)))
    return _best_path(np.pad(score, ((0, 0), (0, 1)), constant_values=silence), lambda i: other * start[i] - cost)


def _line_notes(path: List[int], attack: np.ndarray, again: float, strength: np.ndarray, low: int) -> List[list]:
    """[sedicesimo, durata, altezza, forza]: una nota nuova quando cambia l'altezza, o quando la stessa si sente ripartire."""
    notes: List[list] = []
    for i, place in enumerate(path):
        if place == strength.shape[1]:
            continue
        if notes and path[i - 1] == place and attack[i, place] < again:
            notes[-1][1] += 1
        else:
            notes.append([i, 1, place + low, 0.0])
    for note in notes:
        note[3] = float(strength[note[0]:note[0] + note[1], note[2] - low].max())
    return notes


def _normal(rows: np.ndarray, percent: float = 90) -> np.ndarray:
    """Rispetto ai sedicesimi forti del brano, in scala compressa."""
    return np.minimum(rows / (np.percentile(rows.max(1), percent) + 1e-9), 1.5) ** 0.5


def _strong(values: np.ndarray, percent: float = 97) -> np.ndarray:
    return values / max(float(np.percentile(values, percent)), 1e-9)


def _find_bass(clues: _Clues, alike: np.ndarray, chords: List[int]) -> List[list]:
    part = slice(BASS_LOW - LOW, BASS_HIGH - LOW + 1)
    held = _blend_chords(_blend(clues.held[15], alike, 0.4)[:, part], chords, 0.3, moved=True)
    attack = _blend_chords(np.maximum(_blend(clues.bass_attack, alike, 0.4), 0), chords, 0.3, moved=True)
    top = np.percentile(held.max(1), 90) + 1e-9
    pcs = np.arange(BASS_LOW, BASS_HIGH + 1) % 12
    at_home = np.array([np.isin(pcs, list(_triad_pcs(j))) for j in _each_step(chords, len(held))])
    score = np.minimum(held / top, 1) ** 0.5 + 0.05 * at_home * (held > 0.1 * top) + 0.6 * _still_sounding(clues.bass_level)
    place = np.arange(len(held))
    help_ = (0.8 * (np.minimum(_strong(clues.drums["kick"]), 1.2) - 0.4) - 0.2 * (place % 2))[:, None]
    path, _value = _line(score, attack + 0.5 * help_, silence=0.7, change=0.1, entering=0.7)
    return _line_notes(path, attack + help_, 0.5, held, BASS_LOW)


def _triad_pcs(chord: int) -> frozenset:
    root, kind = _triad(chord)
    return frozenset(((root + i) % 12 for i in (0, 4 if kind == "" else 3, 7)))


def _each_step(chords: List[int], steps: int) -> List[int]:
    return [chords[min(i // HALF, len(chords) - 1)] for i in range(steps)]


def _still_sounding(level: np.ndarray) -> np.ndarray:
    """Sotto zero dove la nota tace, rispetto al suo massimo nella mezza battuta prima e dopo."""
    padded = np.pad(level, ((8, 8), (0, 0)), mode="edge")
    top = np.lib.stride_tricks.sliding_window_view(padded, 17, axis=0).max(-1)
    return np.clip(level / np.maximum(top, 1e-6) - 0.75, -0.5, 0.25)


def _find_melody(clues: _Clues, scale: set, timbre: Optional[np.ndarray] = None) -> Tuple[List[list], Tuple[int, int]]:
    """La linea, e l'estensione in cui sta. 'timbre': la forza delle note della melodia col timbro imparato dal brano."""
    part = slice(LINE_LOW - LOW, LINE_HIGH - LOW + 1)
    held = clues.held[5][:, part]
    bars = np.full((4, *held.shape), np.nan, np.float32)    # le due battute prima e le due dopo
    for rows, d in zip(bars, (-2 * STEPS, -STEPS, STEPS, 2 * STEPS)):
        if d > 0:
            rows[:-d] = held[d:]
        else:
            rows[-d:] = held[:d]
    with np.errstate(all="ignore"):
        usual = np.nan_to_num(np.nanmedian(bars, axis=0))   # quello che torna uguale a ogni battuta e' accompagnamento
    score = _normal(np.maximum(held - 0.6 * np.minimum(usual, held), 0))
    if timbre is not None:
        score = 0.7 * score + 0.3 * _normal(timbre[:, part])
    rise = _normal(clues.rise)
    loud = np.percentile(rise[:, part].max(1), 80)
    attack = rise[:, part] + loud * (0.4 * np.clip(clues.line_start, 0, 2) - 0.35 * (np.arange(len(held)) % 2)[:, None])
    attack = np.maximum(attack, 0)
    attack = attack / (np.percentile(attack.max(1), 80) + 1e-9)
    score = score + 0.1 * np.clip(attack, 0, 1.5)

    def folded(rows, low):
        """L'estensione da 'low' in su, con l'ottava sopra riportata sotto: spesso e' solo un'armonica."""
        out = rows[:, low - LINE_LOW:low - LINE_LOW + MELODY_SPAN].copy()
        above = rows[:, low - LINE_LOW + 12:low - LINE_LOW + 12 + MELODY_SPAN]
        out[:, :above.shape[1]] = np.maximum(out[:, :above.shape[1]], 0.85 * above)
        return out

    best = None
    for low in range(LINE_LOW, LINE_HIGH - MELODY_SPAN + 2, 2):
        foreign = np.array([pitch % 12 not in scale for pitch in range(low, low + MELODY_SPAN)])
        here, starts = folded(score, low) - 0.05 * foreign, folded(attack, low)
        path, value = _line(here, starts, silence=0.6, change=0.3, entering=0.3)
        value -= 0.004 * abs(low - 60)
        if best is None or value > best[0]:
            best = value, low, path, here, starts
    _value, low, path, here, starts = best
    return _line_notes(path, starts, 0.9, np.maximum(here, 1e-3), low), (low, low + MELODY_SPAN - 1)


def _melody_timbre(clues: _Clues, bass: List[list], melody: List[list], chords: List[int]) -> np.ndarray:
    """La forza delle note della melodia, separate da basso e accordi imparando quanto pesa ogni armonica nelle tre parti."""
    steps, count = len(clues.steady), HIGH - LOW + 1
    pitches = np.arange(LOW, HIGH + 1)
    masks = np.zeros((3, steps, count), np.float32)
    for a, length, pitch, _v in bass:
        masks[0, a:a + length, pitch - LOW] = 1
    for i, j in enumerate(_each_step(chords, steps)):
        masks[1, i] = np.isin(pitches % 12, list(CHORD_PCS[j])) & (pitches >= 45) & (pitches <= 84)
    masks[2, :, 55 - LOW:88 - LOW + 1] = 0.3
    for a, length, pitch, _v in melody:
        masks[2, a:a + length, pitch - LOW] = 1
    sound = np.concatenate([rows / (np.percentile(rows.max(1), 90) + 1e-9) for rows in (clues.steady, clues.growing)]) ** 0.8
    partials = _partial_shapes() ** 0.8
    weights = np.array([1 / np.arange(1, PARTIALS + 1) ** fall for fall in (1, 1, 0.8)], np.float32)
    noise = _noise_shapes()
    found = np.concatenate([np.concatenate([m, m]) * 0.1 for m in masks] + [np.full((2 * steps, len(noise)), 0.02)], 1).astype(np.float32)
    for turn in range(3):
        shapes, sizes = [], []
        for k in range(3):
            shape = np.tensordot(weights[k], partials, (0, 1))
            sizes.append(np.maximum(np.linalg.norm(shape, axis=1), 1e-6))
            shapes.append(shape / sizes[k][:, None])
        shapes = np.concatenate(shapes + [noise])
        found = _fit(sound, shapes, 40, 0.015, found)
        if turn == 2:
            break
        for _ in range(6):
            built = found @ shapes
            for k in range(3):
                own = (found[:, k * count:(k + 1) * count] / sizes[k]).T
                wanted, had = (np.einsum("nf,nhf->h", own @ rows, partials, optimize=True) for rows in (sound, built))
                weights[k] *= np.sqrt(wanted / np.maximum(had, 1e-9))
                weights[k] /= max(weights[k].max(), 1e-9)
            shapes = np.concatenate([np.tensordot(weights[k], partials, (0, 1)) / sizes[k][:, None] for k in range(3)] + [noise])
    return found[:steps, 2 * count:3 * count]


# ---------------------------------------------------------------- accompagnamento

def _find_comp(clues: _Clues, alike: np.ndarray, chords: List[int], melody: List[list]) -> List[list]:
    """[sedicesimo, durata, altezza, forza] di tutte le note possibili, anche le meno sicure."""
    part = slice(COMP_LOW - LOW, COMP_HIGH - LOW + 1)
    rise, held = (_normal(_blend(_blend_chords(rows, chords, 0.4, moved=False), alike, 0.4)[:, part])
                  for rows in (clues.rise, clues.held[5]))
    score = 0.7 * rise + 0.3 * held * (rise > 0.05)
    for a, length, pitch, _v in melody:                     # la melodia e le sue prime armoniche
        for interval, weight in ((0, 1), (12, 0.5), (19, 0.3)):
            if COMP_LOW <= pitch + interval <= COMP_HIGH:
                score[a:a + length, pitch + interval - COMP_LOW] -= 0.3 * weight
    pcs = np.arange(COMP_LOW, COMP_HIGH + 1) % 12
    foreign = np.array([~np.isin(pcs, list(CHORD_PCS[j])) for j in _each_step(chords, len(score))])
    score -= 0.8 * foreign                                  # una nota estranea all'accordo deve essere piu' forte
    starts = {}
    for i, row in enumerate(score):
        chosen = [int(j) for j in np.argsort(-row, kind="stable")[:5] if row[j] > COMP_LEAST]
        if chosen:
            starts[i] = chosen
    notes = []
    times = sorted(starts)
    for i, following in zip(times, times[1:] + [len(score)]):
        end = i + 1
        while end < min(following, i + STEPS) and held[end, starts[i]].mean() > 0.25:
            end += 1
        notes += [[i, end - i, j + COMP_LOW, float(score[i, j])] for j in sorted(starts[i])]
    return notes


COMP_LEAST = 0.3                  # sotto questa forza una nota non e' nemmeno fra quelle possibili


# ---------------------------------------------------------------- batteria

def _find_drums(clues: _Clues) -> List[Tuple[int, str, float]]:
    """(sedicesimo, nome, forza)"""
    growth = {name: _strong(values) for name, values in clues.drums.items()}
    place = np.arange(len(clues.prints))
    odd = place % 2
    kick, snare = _kick_and_snare(clues, growth)
    found = []
    for name, strength, usual in (("kick", kick, 0.1 * (place % 8 == 0)), ("snare", snare, 0.15 * (place % 8 == 4))):
        least = {"kick": 0.45, "snare": 0.6}[name]
        found += [(int(i), name, float(strength[i])) for i in np.flatnonzero(strength + usual - 0.05 * odd > least)]
    rows = np.stack([growth[name] for name in ("kick", "snare", "body", "hihat")], 1)
    high = _blend(rows, _alike(rows, 6, 0.8), 0.9)[:, 3]
    found += [(int(i), "hihat", float(high[i])) for i in np.flatnonzero(high - 0.025 * odd > 0.15)]
    return sorted(found)


def _kick_and_snare(clues: _Clues, growth: Dict[str, np.ndarray]) -> Tuple[np.ndarray, np.ndarray]:
    """La forza di cassa e rullante: il loro suono si impara dai colpi piu' chiari, e ogni sedicesimo si scompone in cassa, rullante,
    charleston e basso. Contano quanto il suono cresce e quanto cala dopo un decimo di secondo."""
    before, hit, after = clues.prints.transpose(1, 0, 2)
    rise = np.maximum(hit - before, 0)
    fall = np.minimum(rise, np.maximum(hit - after, 0))
    sound = np.concatenate([rise, fall], 1)
    sound = np.minimum(sound / np.maximum(np.percentile(sound, 98, axis=0), 1e-9), 2)
    bands = rise.shape[1]
    beat = np.arange(len(sound)) % STEPS
    kicks = _strong(fall[:, 1:5].mean(1)) > 0.3
    snares = (growth["snare"] > 0.65) & np.isin(beat, (4, 12)) | (growth["snare"] > 0.9) & (beat % 2 == 0)
    high = growth["hihat"] > 0.15

    def typical(where, otherwise):
        return np.median(sound[where], axis=0) if where.sum() > 3 else otherwise

    both = np.tile(np.arange(bands), 2)
    quiet = typical(~kicks & ~snares & ~high & (beat % 2 == 1), np.zeros(2 * bands))
    hihat = np.maximum(typical(high & ~kicks & ~snares, 0.5 * (both >= 15)) - quiet, 0) + 1e-3
    hihat[both < 5] *= 0.1
    kick = np.maximum(typical(kicks & ~snares, 1.0 * (both < 6)) - quiet - 0.9 * hihat, 0) + 1e-3
    snare = np.maximum(typical(snares & ~kicks, typical(snares, 1.0 * (both >= 5))) - quiet - 0.9 * hihat, 0) + 1e-3
    if (snares & kicks).sum() > 3 >= (snares & ~kicks).sum():
        snare = np.maximum(snare - 0.9 * kick, 1e-3)
    bass = np.concatenate([[0.8, 1, 0.8, 0.6, 0.5, 0.4, 0.3, 0.2], np.zeros(2 * bands - 8)]) + 1e-3
    shapes = np.stack([kick, snare, hihat, bass])
    for turn in range(2):                                   # imparando di piu', il rullante leggero finisce nel charleston
        shapes = shapes / np.maximum(np.linalg.norm(shapes, axis=1, keepdims=True), 1e-9)
        found = _fit(sound, shapes, 80, 1e-9)
        if turn == 0:
            shapes = 0.5 * shapes + 0.5 * shapes * ((found.T @ sound) / (found.T @ found @ shapes + 1e-9))
    flat = {"kick": growth["kick"], "snare": _strong(0.8 * growth["snare"] + 0.2 * growth["body"])}
    kick, snare = _strong(found[:, 0]), _strong(found[:, 1])
    rows = np.stack([0.3 * kick + 0.7 * np.sqrt(np.maximum(flat["kick"] * kick, 0)), 0.5 * snare + 0.5 * flat["snare"],
                     0.5 * _strong(found[:, 2]) + 0.5 * growth["hihat"]], 1)
    alike = _alike(np.minimum(rows, 1.3), 6, 0.8)
    return _blend(rows, alike, 0.9)[:, 0], _blend(rows, alike, 0.8)[:, 1]


# ---------------------------------------------------------------- tempo e inizio della battuta

def estimate_tempo(samples: np.ndarray, rate: int) -> Tuple[float, float, float]:
    """(tempo, secondi a cui comincia la prima battuta, quanto e' regolare il battito: 0-1). E' una proposta: chi compone la controlla
    col clic."""
    from .beat_track import FRAME, estimate_period, onset_envelope
    from .beat_track import HOP as FLUX_HOP
    envelope, fps = onset_envelope(samples, rate)
    if not envelope.any():
        return 0.0, 0.0, 0.0
    size = 1 << int(np.ceil(np.log2(2 * len(envelope))))
    repeats = np.fft.irfft(np.abs(np.fft.rfft(envelope - envelope.mean(), size)) ** 2)[:len(envelope)]
    repeats = repeats / max(repeats[0], 1e-9)

    def again(seconds):
        return np.interp(seconds * fps, np.arange(len(repeats)), repeats)

    first = 60 * fps / estimate_period(envelope, fps)
    tempos = np.concatenate([first * ratio * np.linspace(0.97, 1.03, 61) for ratio in (1 / 3, 1 / 2, 2 / 3, 3 / 4, 1, 4 / 3, 3 / 2, 2, 3)])
    tempos = tempos[(tempos >= 50) & (tempos <= 180)]
    beat = 60 / tempos
    value = (0.5 * again(beat / 2) + again(beat) + again(2 * beat) + 1.5 * again(4 * beat) + again(8 * beat) + 0.5 * again(16 * beat)
             - 0.35 * np.abs(np.log2(tempos / 105)))
    tempo = float(tempos[int(value.argmax())])
    # la meta' e il doppio si somigliano: decide la cassa, che di solito cade sul primo e sul terzo battito
    x = _mono(samples)
    hits = np.arange(0, len(x), 256)
    growth = _drum_growth(x, hits, rate)
    kick, snare = (growth[name] - growth[name].mean() for name in ("kick", "snare"))

    def on_one_and_three(t):
        return abs(kick @ np.exp(-2j * np.pi * hits / rate * t / 120)) / max(float(np.abs(kick).sum()), 1e-9)

    now = on_one_and_three(tempo)
    other = max((t for t in (tempo / 2, 2 * tempo) if 50 <= t <= 180), key=on_one_and_three, default=tempo)
    if on_one_and_three(other) > max(0.1, now + 0.03):
        tempo = other
    # il valore preciso: quello con cui gli attacchi restano sulla griglia dall'inizio alla fine
    times = (np.arange(len(envelope)) * FLUX_HOP + FRAME / 2) / rate
    step = 0.1 / max(times[-1], 1) * 15                     # un ventesimo di giro dell'ottavo alla fine
    near = tempo + np.arange(-0.02 * tempo, 0.02 * tempo, step / 2)
    turns = np.array([np.abs(envelope @ np.exp(-2j * np.pi * times * t / 60)) + np.abs(envelope @ np.exp(-4j * np.pi * times * t / 60))
                      for t in near])
    tempo = float(near[int(turns.argmax())])
    return tempo, *_first_bar(x, rate, envelope, times, tempo, [np.interp(times, hits / rate, values) for values in (kick, snare)])


def _first_bar(x, rate, envelope, times, tempo, drums) -> Tuple[float, float]:
    """(inizio della prima battuta, regolarita')"""
    beat = 60 / tempo
    phases = np.arange(0, beat, beat / 64)
    total = envelope.sum()
    width = 0.03

    def on_beat(values, p):
        return float(values[np.abs((times - p + beat / 2) % beat - beat / 2) < width].sum())

    phase = float(max(phases, key=lambda p: on_beat(envelope, p)))
    drums = [values / max(float(np.percentile(values, 99)), 1e-9) for values in drums]
    phase = max((phase, (phase + beat / 2) % beat), key=lambda p: sum(on_beat(values, p) for values in drums))    # in levare suonano gli accordi
    halves = np.array([envelope[np.abs((times - p + beat / 4) % (beat / 2) - beat / 4) < width].sum() for p in phases]) / max(total, 1e-9)
    chance = min(1.0, 4 * width / beat)
    regular = float(np.clip((halves.max() - chance) / max(1 - chance, 1e-9), 0, 1))
    # quale dei quattro: dove cambiano le note gravi; a parita', dove comincia la musica
    count = max(1, int((times[-1] - phase) / beat))
    starts = phase + np.arange(count) * beat
    low = _spectra(x, ((starts + beat / 2) * rate).astype(int), 8192)
    freqs = np.fft.rfftfreq(8192, 1 / rate)
    low = np.sqrt(low[:, (freqs > 35) & (freqs < 500)])
    low = low / np.maximum(np.linalg.norm(low, axis=1, keepdims=True), 1e-9)
    change = np.concatenate([[1.0], 1 - (low[1:] * low[:-1]).sum(1)])
    scores = [change[k::4].mean() if k < count else 0.0 for k in range(4)]
    began = times[int(np.argmax(envelope > 0.15 * envelope.max()))]
    scores[int(round((began - phase) / beat)) % 4] += FIRST_SOUND
    k = int(np.argmax(scores))
    start = phase + k * beat
    return float(start - 4 * beat if start > 4 * beat - width else start), regular


# ---------------------------------------------------------------- l'analisi

def _mono(samples: np.ndarray) -> np.ndarray:
    x = np.asarray(samples, dtype=np.float32)
    return x.mean(axis=1) if x.ndim == 2 else x


def _tuning(x: np.ndarray) -> float:
    from .audio_chords import tuning_and_strength
    centers = np.linspace(0, len(x), min(200, max(1, len(x) // 8192)) + 2).astype(int)[1:-1]
    tuning, agreed = tuning_and_strength(_spectra(x, centers, 16384), np.fft.rfftfreq(16384, 1 / RATE))
    return tuning if agreed > 0.1 else 0.0


def analyze_song(samples: np.ndarray, rate: int, options: Optional[SongOptions] = None, progress: Optional[Progress] = None) -> SongAnalysis:
    """L'analisi della registrazione. 'progress' riceve la parte fatta (0-1) e, se risponde False, l'analisi si ferma
    (AnalysisCancelled)."""
    options = options or SongOptions()

    def tick(part: float):
        if progress is not None and progress(part) is False:
            raise AnalysisCancelled

    tick(0.0)
    x = _mono(samples)
    loud = float(np.abs(x).max()) if len(x) else 0.0
    if loud < SILENCE:
        raise AudioSongError(tr("Non sento musica in questo file."))
    x = x / loud
    tempo, start, regular = options.tempo, options.start, 1.0
    if not tempo or start is None:
        found = estimate_tempo(x, rate)
        if not tempo:
            tempo, regular = found[0], found[2]
            start = found[1] if start is None else start
        else:
            start = 0.0
    seconds = len(x) / rate - start
    if not tempo or seconds * tempo / 240 < MIN_BARS - 0.1:
        raise AudioSongError(tr("La registrazione è troppo corta: servono almeno due battute."))
    tick(0.05)
    if rate != RATE:
        x = np.interp(np.arange(int(len(x) * RATE / rate), dtype=float) * rate / RATE, np.arange(len(x)), x).astype(np.float32)
    tuning = _tuning(x)
    pace = 2 ** (-tuning / 12)                              # letta cosi', la registrazione e' accordata al La 440
    x = np.interp(np.arange(0, len(x) - 1, pace), np.arange(len(x)), x).astype(np.float32)
    step = 15 / tempo * RATE / pace
    bars = max(MIN_BARS, int(np.ceil((len(x) - start * RATE / pace) / step / STEPS - 0.1)))
    at = start * RATE / pace + np.arange(bars * STEPS) * step
    clues = _read_clues(x, at, step, tick)

    alike = _alike(np.sqrt(clues.held[9]), 4, 0.8)
    chords = _find_chords(clues, alike)
    triads = _find_chords(clues, alike, only_triads=True)
    scale = _scale(chords)
    bass = _find_bass(clues, alike, chords)
    tick(0.8)
    melody, _span = _find_melody(clues, scale)
    melody, span = _find_melody(clues, scale, _melody_timbre(clues, bass, melody, chords))
    tick(0.95)
    comp = _find_comp(clues, alike, chords, melody)
    drums = _find_drums(clues)
    tick(1.0)
    covered = ((len(x) - at[0]) / step) % STEPS             # una battuta in fondo col solo riverbero non conta
    starts = [n[0] for part in (bass, melody, comp, drums) for n in part]
    if bars > MIN_BARS and 0 < covered < 0.75 * STEPS and max(starts, default=0) < (bars - 1) * STEPS:
        bars -= 1
    return SongAnalysis(
        tempo=tempo, start=start, tempo_certain=regular >= UNSURE_TEMPO, tuning=tuning, steps=bars * STEPS,
        chords=[SongChord(*CHORDS[a], certain=CHORDS[a][0] == CHORDS[b][0]) for a, b in zip(chords[:2 * bars], triads)],
        notes={MELODY: _line_velocities(melody, 100), BASS: _line_velocities(bass, 90), COMP: _comp_velocities(comp),
               DRUMS: _drum_velocities(drums)}, melody_range=span)


def _velocity(value: float, low: int, high: int) -> int:
    return int(min(high, max(low, 5 * round(value / 5))))


def _line_velocities(notes: List[list], middle: int) -> List[SongNote]:
    usual = float(np.median([n[3] for n in notes])) if notes else 1.0
    return [SongNote(a, length, pitch, _velocity(middle + 12 * np.log2(max(force, 1e-6) / max(usual, 1e-6)), 55, 115))
            for a, length, pitch, force in notes]


def _comp_velocities(notes: List[list]) -> List[SongNote]:
    """Le note che partono insieme hanno la stessa forza. 'certainty' e' il posto in graduatoria, dalla piu' alla meno sicura."""
    together: Dict[int, float] = {}
    for a, _length, _pitch, force in notes:
        together[a] = together.get(a, 0.0) + force
    usual = float(np.median(list(together.values()))) if together else 1.0
    order = sorted(range(len(notes)), key=lambda i: (-notes[i][3], i))
    rank = {i: 1 - place / len(notes) for place, i in enumerate(order)}
    return [SongNote(a, length, pitch, _velocity(68 + 10 * np.log2(together[a] / usual), 50, 90), certainty=rank[i])
            for i, (a, length, pitch, _force) in enumerate(notes)]


def _drum_velocities(hits: List[Tuple[int, str, float]]) -> List[SongNote]:
    """Meta' dei colpi di charleston sta a 85 o piu', cosi' non spariscono sotto il rullante."""
    highs = [force for _a, name, force in hits if name == "hihat"]
    usual = float(np.median(highs)) if highs else 1.0
    return [SongNote(a, 1, 0, _velocity(85 + 12 * np.log2(max(force, 1e-6) / usual) if name == "hihat" else 60 + 35 * min(force, 1.1),
                                        70, 100), name) for a, name, force in hits]


# ---------------------------------------------------------------- le scelte

HIGH_SOUNDS = {"hihat": ("hihat",), "hihat_open": ("hihat_open",), "tambourine": ("hihat", "tambourine"), "ride": ("ride",)}


@dataclass(frozen=True)
class Candidate:
    """Una nota possibile com'e' con le scelte di adesso. 'key' la indica quando la si sceglie a mano (SongChoices.by_hand)."""
    key: Tuple[str, int, object]
    note: SongNote
    kept: bool


def candidate_notes(analysis: SongAnalysis, choices: Optional[SongChoices] = None) -> Dict[str, List[Candidate]]:
    """Tutte le note possibili di ogni parte, tenute e scartate: quelle da disegnare. Una nota scelta a mano vale piu' del cursore."""
    choices = choices or SongChoices()
    amount = min(100.0, max(0.0, choices.amount)) / 100
    comp = analysis.notes[COMP]
    wanted = round(len(comp) * (LEAST_SHARE + (1 - LEAST_SHARE) * amount))
    least = 1 - (wanted - 0.5) / max(1, len(comp))
    out: Dict[str, List[Candidate]] = {}
    for part in PARTS:
        seen = set()
        out[part] = []
        for n in _held_chords(analysis, choices.chords) if part == HARMONY else analysis.notes[part]:
            key = (part, *n.key)
            kept = choices.by_hand.get(key, part != COMP or n.certainty >= least)
            if part == COMP:
                n = _on_chord(n, choices.chords)
                if kept and (n.step, n.pitch) in seen:      # due note portate sulla stessa
                    continue
                if kept:
                    seen.add((n.step, n.pitch))
            elif part == MELODY and choices.melody_range is not None:
                moved = _in_range(n, *choices.melody_range)
                n, kept = moved or n, kept and moved is not None
            out[part].append(Candidate(key, n, kept))
    return out


def select_notes(analysis: SongAnalysis, choices: Optional[SongChoices] = None) -> Dict[str, List[SongNote]]:
    """Le note di ogni parte con queste scelte. Immediata: non rifa' l'analisi."""
    choices = choices or SongChoices()
    out = {part: [c.note for c in found if c.kept] for part, found in candidate_notes(analysis, choices).items()}
    sounds = HIGH_SOUNDS[choices.high_sound]
    out[DRUMS] = [replace(n, name=name) for n in out[DRUMS] for name in (sounds if n.name == "hihat" else (n.name,))]
    return out


def _held_chords(analysis: SongAnalysis, corrected: Dict[int, Tuple[int, str]]) -> List[SongNote]:
    """Gli accordi riconosciuti (o corretti), tenuti: uno per battuta, o due se cambia a meta'. Dove non suona altro, niente."""
    halves = analysis.steps // HALF
    chords = [SongChord(*corrected[i]) if i in corrected else analysis.chords[i] for i in range(halves)]
    sounding = {i for part in (MELODY, COMP, BASS) for n in analysis.notes[part]
                for i in range(n.step // HALF, (n.step + n.length - 1) // HALF + 1)}
    out = []
    for i, chord in enumerate(chords):
        same = [j for j in (i - i % 2, i - i % 2 + 1) if j < halves and j in sounding and chords[j].pcs == chord.pcs]
        if same and same[0] == i:
            out += [SongNote(i * HALF, len(same) * HALF, pitch, 75) for pitch in _close_voicing(chord.pcs)]
    return out


def _close_voicing(pcs: frozenset) -> List[int]:
    """Le note dell'accordo entro un'ottava, attorno al Do centrale, se si puo' senza due note a un semitono."""
    def voicing(low: int) -> List[int]:
        return [p for p in range(low, low + 12) if p % 12 in pcs]
    return voicing(min(range(46, 58), key=lambda low: (1 in np.diff(voicing(low)), abs(low - 51), low)))


def _on_chord(n: SongNote, chords: Dict[int, Tuple[int, str]]) -> SongNote:
    """Dove l'accordo e' corretto, una nota estranea va alla nota dell'accordo piu' vicina, entro tre semitoni."""
    if n.step // HALF not in chords:
        return n
    pcs = SongChord(*chords[n.step // HALF]).pcs
    return replace(n, pitch=n.pitch + next((d for d in (0, -1, 1, -2, 2, -3, 3) if (n.pitch + d) % 12 in pcs), 0))


def _in_range(n: SongNote, low: int, high: int) -> Optional[SongNote]:
    """La nota portata nell'estensione spostandola d'ottava, o None se non ci sta."""
    pitch = n.pitch + 12 * max(0, -((n.pitch - low) // 12)) - 12 * max(0, -((high - n.pitch) // 12))
    return replace(n, pitch=pitch) if low <= pitch <= high else None


# ---------------------------------------------------------------- il brano

def part_names() -> Dict[str, str]:
    """I nomi delle parti, e delle tracce che ne vengono."""
    return {MELODY: tr("Melodia"), COMP: tr("Accompagnamento"), HARMONY: tr("Accordi"), BASS: tr("Basso"), DRUMS: tr("Batteria")}


def build_project(analysis: SongAnalysis, notes: Dict[str, List[SongNote]], instruments: Optional[Dict[str, str]] = None, name: str = "",
                  volumes: Optional[Dict[str, int]] = None):
    """Il brano nuovo, con una traccia per ogni parte di 'instruments' (parte -> nome dello strumento). 'volumes': quelli di ogni parte;
    senza, si calcolano dalle note."""
    from .instruments import all_instruments, resolve_instrument_type
    from .key_detect import detect_key
    from .model import Project
    instruments = DEFAULT_INSTRUMENTS if instruments is None else instruments
    tempo = round(analysis.tempo, 1)
    project = Project(name=name, tempo_bpm=int(tempo) if float(tempo).is_integer() else tempo, time_sig="4/4")
    titles = part_names()
    for part in PARTS:
        if part in instruments:
            instrument = instruments[part]
            if instrument not in all_instruments():         # uno strumento General MIDI, non fra quelli di chi compone
                project.instruments[instrument] = resolve_instrument_type(instrument, instrument)
            project.add_track(titles[part], instrument, _part_text(notes.get(part, []), analysis.steps))
    project.key = detect_key(project) or ""
    if volumes is None:
        _balance(project, {titles[part]: role for part, role in ROLES.items() if part in instruments})
    else:
        for part, volume in volumes.items():
            project.find_track(titles[part]).volume = volume
    return project


def _balance(project, roles: Dict[str, str]):
    """Ogni parte al livello del suo ruolo: con tutti i volumi a 100 il basso e l'accompagnamento coprono la batteria."""
    from .auto_balance import target_volumes
    from .stima_volumi import estimate_levels
    for name, volume in target_volumes(project, estimate_levels(project, list(roles)), roles).items():
        project.find_track(name).volume = volume


def piece_text(notes: Sequence[SongNote], first: int, last: int) -> str:
    """Il testo delle note che cominciano fra i sedicesimi 'first' e 'last', "" se non ce ne sono. L'ultima dura come nel brano intero."""
    mine = [n for n in notes if first <= n.step < last]
    if not mine:
        return ""
    following = min((n.step for n in notes if n.step >= last), default=None)
    if following is not None:
        mine = [replace(n, length=min(n.length, following - n.step)) for n in mine]
    end = max([last] + [n.step + n.length for n in mine]) - first
    return _part_text([replace(n, step=n.step - first) for n in mine], -(-end // STEPS) * STEPS)


def _part_text(notes: Sequence[SongNote], steps: int) -> str:
    """Il testo ST in sedicesimi, due battute per riga. Una nota finisce dove comincia la successiva; se passa la stanghetta continua con
    la legatura."""
    from .chords import midi_to_pitch
    together: Dict[int, List[SongNote]] = {}
    for n in notes:
        if 0 <= n.step < steps:
            together.setdefault(n.step, []).append(n)
    bars: List[List[str]] = [[] for _ in range(steps // STEPS)]

    def write(a: int, length: int, symbol: str, mark: str = ""):
        while length > 0:
            part = min(length, STEPS - a % STEPS)
            tie = "~" if length > part and symbol != "r" else ""
            bars[a // STEPS].append(f"{mark}{part if part > 1 else ''}{symbol}{tie}")
            a, length, mark = a + part, length - part, ""

    times, at, velocity = sorted(together), 0, None
    for a, following in zip(times, times[1:] + [steps]):
        group = together[a]
        write(at, a - at, "r")
        names = list(dict.fromkeys(n.name for n in group)) if group[0].name else \
            ["{}*{}".format(*midi_to_pitch(p)) for p in sorted({n.pitch for n in group})]
        force = max(n.velocity for n in group)
        length = min(max(n.length for n in group), following - a)
        write(a, length, names[0] if len(names) == 1 else f"[{' '.join(names)}]", f"{force}@ " if force != velocity else "")
        at, velocity = a + length, force
    write(at, steps - at, "r")
    lines = [" | ".join(" ".join(bar) for bar in bars[i:i + 2]) for i in range(0, len(bars), 2)]
    return "16: " + " |\n".join(lines) + " |"

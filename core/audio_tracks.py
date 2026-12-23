"""
Tracce audio (fase 1): file audio registrati altrove (voce, chitarra o
tastiera collegate alla scheda audio) posizionati nel brano come clip
(core.model.AudioClip) e mixati sopra al rendering MIDI in riproduzione ed
esportazione.

I file non vengono mai modificati: spostare, rinominare o cambiare il gain
di una clip cambia solo i suoi parametri nel progetto. All'importazione ogni
file viene convertito una volta sola in WAV a AUDIO_SAMPLE_RATE (la stessa
frequenza dei rendering di fluidsynth, vedi core.playback), cosi' il mix non
deve ricampionare niente a ogni ascolto.

Dove stanno i file:
- progetto gia' salvato: nella cartella '<NomeProgetto>_audio/' accanto al
  file .st (vedi audio_dir_for_project);
- progetto mai salvato: in una cartella accanto alle copie di recupero
  (staging_audio_dir), da cui il primo salvataggio li copia nella cartella
  del progetto (consolidate_project_audio, chiamata da
  core.project_io.save_project_file). Non in quella temporanea del sistema:
  un riavvio la svuota, e il progetto recuperato resterebbe senza audio.
In memoria AudioClip.file e' sempre un percorso assoluto; nel file .st e'
relativo alla cartella del progetto (vedi core.project_io).

Il tempo del brano non stira l'audio: una clip e' ancorata al beat in cui
inizia (convertito in secondi con la mappa del tempo) e dura quanto il file.
"""

import contextlib
import dataclasses
import math
from collections import OrderedDict
import os
import shutil
import struct
import threading
import time
import wave
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

import numpy as np

from .memory import cache_budget
from .model import AudioClip, Project, Track
from .i18n import tr

AUDIO_SAMPLE_RATE = 48000
AUDIO_DIR_SUFFIX = "_audio"
# Estensioni proposte dal dialogo di importazione: .wav lo legge SoundText,
# le altre il decodificatore di Qt Multimedia (o ffmpeg, vedi
# core.audio_decode).
AUDIO_FILE_EXTENSIONS = (".wav", ".mp3", ".flac", ".ogg", ".m4a", ".aif", ".aiff")

_WAVE_FORMAT_PCM = 1
_WAVE_FORMAT_IEEE_FLOAT = 3
_WAVE_FORMAT_EXTENSIBLE = 0xFFFE


# ---------------------------------------------------------------------------
# Lettura/scrittura WAV
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class WavInfo:
    format_tag: int      # _WAVE_FORMAT_PCM o _WAVE_FORMAT_IEEE_FLOAT
    channels: int
    samplerate: int
    bits: int
    data_offset: int
    data_size: int

    @property
    def frames(self) -> int:
        block = self.channels * (self.bits // 8)
        return self.data_size // block if block else 0

    @property
    def seconds(self) -> float:
        return self.frames / float(self.samplerate) if self.samplerate else 0.0


def read_wav_info(path: str) -> WavInfo:
    """Legge solo l'intestazione di un WAV (PCM intero 8/16/24/32 bit o
    float 32/64 bit, anche WAVE_FORMAT_EXTENSIBLE): il modulo 'wave' della
    stdlib non legge i WAV in virgola mobile, che molti programmi di
    registrazione producono di default. Solleva ValueError se il file non e'
    un WAV supportato."""
    with open(path, "rb") as f:
        header = f.read(12)
        if len(header) < 12 or header[:4] != b"RIFF" or header[8:12] != b"WAVE":
            raise ValueError(tr("'{0}' non e' un file WAV", os.path.basename(path)))
        fmt = None
        while True:
            chunk = f.read(8)
            if len(chunk) < 8:
                break
            chunk_id, size = chunk[:4], struct.unpack("<I", chunk[4:])[0]
            if chunk_id == b"fmt ":
                body = f.read(size)
                format_tag, channels, samplerate = struct.unpack("<HHI", body[:8])
                bits = struct.unpack("<H", body[14:16])[0]
                if format_tag == _WAVE_FORMAT_EXTENSIBLE and len(body) >= 26:
                    format_tag = struct.unpack("<H", body[24:26])[0]
                fmt = (format_tag, channels, samplerate, bits)
                if size % 2:
                    f.read(1)
            elif chunk_id == b"data":
                if fmt is None:
                    break
                offset = f.tell()
                # Alcuni registratori lasciano 0 o 0xFFFFFFFF se interrotti:
                # si usa allora la dimensione reale del file.
                real = os.path.getsize(path) - offset
                data_size = real if size in (0, 0xFFFFFFFF) or size > real else size
                format_tag, channels, samplerate, bits = fmt
                supported = ((format_tag == _WAVE_FORMAT_PCM and bits in (8, 16, 24, 32))
                             or (format_tag == _WAVE_FORMAT_IEEE_FLOAT and bits in (32, 64)))
                if not supported or channels < 1 or samplerate < 1:
                    raise ValueError(
                        tr("Formato WAV non supportato in '{0}' (codifica {format_tag}, {bits} bit)", os.path.basename(path), format_tag=format_tag, bits=bits))
                return WavInfo(format_tag, channels, samplerate, bits, offset, data_size)
            else:
                f.seek(size + (size % 2), os.SEEK_CUR)
    raise ValueError(tr("'{0}': WAV senza dati audio leggibili", os.path.basename(path)))


def read_wav(path: str) -> Tuple[np.ndarray, int]:
    """Campioni float32 in [-1, 1] di forma (frame, canali) e frequenza."""
    info = read_wav_info(path)
    with open(path, "rb") as f:
        f.seek(info.data_offset)
        raw = f.read(info.frames * info.channels * (info.bits // 8))
    if info.format_tag == _WAVE_FORMAT_IEEE_FLOAT:
        data = np.frombuffer(raw, dtype="<f4" if info.bits == 32 else "<f8").astype(np.float32)
    elif info.bits == 8:
        data = (np.frombuffer(raw, dtype=np.uint8).astype(np.float32) - 128.0) / 128.0
    elif info.bits == 16:
        data = np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768.0
    elif info.bits == 24:
        b = np.frombuffer(raw, dtype=np.uint8).reshape(-1, 3).astype(np.int32)
        ints = b[:, 0] | (b[:, 1] << 8) | (b[:, 2] << 16)
        ints = np.where(ints & 0x800000, ints - 0x1000000, ints)
        data = ints.astype(np.float32) / 8388608.0
    else:
        data = np.frombuffer(raw, dtype="<i4").astype(np.float32) / 2147483648.0
    return data.reshape(-1, info.channels), info.samplerate


# File gia' decodificati, per il mix: una clip divisa in tanti pezzi
# (Quantizza l'audio, comping, tempo fisso) suona centinaia di volte lo
# stesso file, che va letto una volta sola. Si tengono i piu' usati di
# recente fino a _DECODED_MAX_BYTES.
_decoded: "OrderedDict[tuple, Tuple[np.ndarray, int]]" = OrderedDict()
_decoded_lock = threading.Lock()
_DECODED_MAX_BYTES = cache_budget("decoded")      # vedi core.memory


def decoded_wav(path: str) -> Tuple[np.ndarray, int]:
    """read_wav con cache (per percorso, dimensione e data di modifica). Il
    risultato non va modificato: e' condiviso."""
    key = _file_key(path)
    if key is None:
        return read_wav(path)                          # file mancante: l'errore di read_wav
    with _decoded_lock:
        hit = _decoded.get(key)
        if hit is not None:
            _decoded.move_to_end(key)
            return hit
    samples, rate = read_wav(path)
    samples.setflags(write=False)
    with _decoded_lock:
        _decoded[key] = (samples, rate)
        total = sum(s.nbytes for s, _r in _decoded.values())
        while total > _DECODED_MAX_BYTES and len(_decoded) > 1:
            _old, (old, _r) = _decoded.popitem(last=False)
            total -= old.nbytes
    return samples, rate


def write_wav(path: str, samples: np.ndarray, samplerate: int, bits: int = 24,
              tempo: Optional[float] = None, meter: Tuple[int, int] = (4, 4)) -> None:
    """Scrive samples (float, forma (frame, canali), [-1, 1]; oltre viene
    limitato) come WAV PCM a 16 o 24 bit. Con 'tempo' (BPM) il file porta
    anche il blocco "acid" (vedi write_acid_tempo): un loop che le DAW, e
    SoundText all'importazione, fanno andare a tempo con il brano."""
    if samples.ndim == 1:
        samples = samples.reshape(-1, 1)
    clipped = np.clip(samples, -1.0, 1.0)
    if bits == 16:
        raw = np.round(clipped * 32767.0).astype("<i2").tobytes()
    elif bits == 24:
        ints = np.round(clipped * 8388607.0).astype("<i4")
        raw = ints.view(np.uint8).reshape(-1, 4)[:, :3].tobytes()
    else:
        raise ValueError(tr("bits deve essere 16 o 24"))
    with contextlib.closing(wave.open(path, "wb")) as w:
        w.setnchannels(samples.shape[1])
        w.setsampwidth(bits // 8)
        w.setframerate(samplerate)
        w.writeframes(raw)
    if tempo:
        write_acid_tempo(path, tempo, len(samples) / float(samplerate) * tempo / 60.0, meter)


# Il blocco "acid" (Sony ACID, letto da Ableton, Logic, Cubase, FL Studio,
# Reaper...): flags, nota base, due campi riservati, numero di beat, metrica
# (denominatore, numeratore) e tempo in BPM.
_ACID = struct.Struct("<IHHfIHHf")
_ACID_STRETCH = 0x04       # il loop si adatta al tempo (non e' un "one-shot")


def write_acid_tempo(path: str, tempo: float, beats: float, meter: Tuple[int, int] = (4, 4)) -> None:
    """Aggiunge in fondo al WAV 'path' il blocco "acid" con il suo tempo."""
    body = _ACID.pack(_ACID_STRETCH, 60, 0x8000, 0.0, max(0, int(round(beats))),
                      int(meter[1]), int(meter[0]), float(tempo))
    with open(path, "r+b") as f:
        f.seek(0, os.SEEK_END)
        if f.tell() % 2:
            f.write(b"\0")                 # i blocchi RIFF cominciano su un byte pari
        f.write(b"acid" + struct.pack("<I", len(body)) + body)
        size = f.tell() - 8
        f.seek(4)
        f.write(struct.pack("<I", size))


def read_wav_tempo(path: str) -> Optional[float]:
    """Il tempo (BPM) del blocco "acid" di un WAV, se c'e' (un loop
    esportato da SoundText o da un'altra DAW); None se non c'e' o se il file
    non e' un WAV leggibile."""
    try:
        with open(path, "rb") as f:
            header = f.read(12)
            if len(header) < 12 or header[:4] != b"RIFF" or header[8:12] != b"WAVE":
                return None
            while True:
                chunk = f.read(8)
                if len(chunk) < 8:
                    return None
                chunk_id, size = chunk[:4], struct.unpack("<I", chunk[4:])[0]
                if chunk_id == b"acid" and size >= _ACID.size:
                    fields = _ACID.unpack(f.read(_ACID.size))
                    tempo = fields[7]
                    one_shot = fields[0] & 0x01
                    return round(float(tempo), 3) if not one_shot and 20.0 <= tempo <= 400.0 else None
                f.seek(size + (size % 2), os.SEEK_CUR)
    except (OSError, struct.error):
        return None


def resample(samples: np.ndarray, src_rate: int, dst_rate: int) -> np.ndarray:
    """Ricampionamento per interpolazione lineare (quando serve al volo,
    es. la base di una registrazione): veloce ma perde qualcosa sugli
    acuti; per l'importazione dei file c'e' resample_hq."""
    if src_rate == dst_rate or len(samples) == 0:
        return samples
    n_out = int(round(len(samples) * dst_rate / float(src_rate)))
    src_t = np.arange(len(samples), dtype=np.float64)
    dst_t = np.arange(n_out, dtype=np.float64) * (src_rate / float(dst_rate))
    return np.stack([np.interp(dst_t, src_t, samples[:, c]) for c in range(samples.shape[1])],
                    axis=1).astype(np.float32)


# Ricampionamento di qualita' per l'importazione dei file: nel dominio della
# frequenza, a blocchi sovrapposti. Banda passante fino a _HQ_PASS della
# Nyquist piu' bassa, poi discesa a coseno fino alla Nyquist (niente
# aliasing, niente "squillo" di un taglio netto).
_HQ_PASS = 0.90
_HQ_BLOCK = 1 << 16          # campioni d'ingresso per blocco (circa)
_HQ_MARGIN = 2048            # sovrapposizione per lato, scartata


def resample_hq(samples: np.ndarray, src_rate: int, dst_rate: int) -> np.ndarray:
    """Ricampiona samples (forma (frame, canali) o (frame,)) senza le
    perdite sugli acuti dell'interpolazione lineare di resample(): per
    l'importazione, che avviene una volta sola."""
    src_rate, dst_rate = int(src_rate), int(dst_rate)
    if src_rate == dst_rate or len(samples) == 0:
        return samples
    x = np.asarray(samples, dtype=np.float32)
    flat = x.ndim == 1
    if flat:
        x = x[:, None]
    g = math.gcd(src_rate, dst_rate)
    up, down = dst_rate // g, src_rate // g
    # blocchi e margini multipli di down: ogni blocco da' un numero intero di uscite
    block = down * max(1, -(-_HQ_BLOCK // down))
    margin = down * max(1, -(-_HQ_MARGIN // down))
    n_in = block + 2 * margin
    n_out_block = n_in // down * up
    keep_from, keep = margin // down * up, block // down * up
    bins_in, bins_out = n_in // 2 + 1, n_out_block // 2 + 1
    shared = min(bins_in, bins_out)
    nyq_bin = shared - 1
    f = np.arange(shared) / max(nyq_bin, 1)
    taper = np.where(f <= _HQ_PASS, 1.0, 0.5 * (1 + np.cos(np.pi * (f - _HQ_PASS) / (1 - _HQ_PASS))))
    taper *= n_out_block / n_in
    n_out = int(round(len(x) * dst_rate / src_rate))
    padded = np.concatenate([np.zeros((margin, x.shape[1]), np.float32), x,
                             np.zeros((block + margin, x.shape[1]), np.float32)])
    out = np.empty((n_out, x.shape[1]), dtype=np.float32)
    spec = np.zeros((bins_out, x.shape[1]), dtype=np.complex128)
    pos = 0
    for start in range(0, len(x), block):
        seg = padded[start:start + n_in]
        spec[:shared] = np.fft.rfft(seg, axis=0)[:shared] * taper[:, None]
        y = np.fft.irfft(spec, n_out_block, axis=0)[keep_from:keep_from + keep]
        take = min(len(y), n_out - pos)
        out[pos:pos + take] = y[:take]
        pos += take
        if pos >= n_out:
            break
    return out[:, 0] if flat else out


# ---------------------------------------------------------------------------
# Cartelle e importazione dei file
# ---------------------------------------------------------------------------

def audio_dir_for_project(project_path: str) -> str:
    """'<cartella>/<NomeProgetto>_audio' per il progetto salvato in project_path."""
    stem = os.path.splitext(os.path.basename(project_path))[0]
    return os.path.join(os.path.dirname(os.path.abspath(project_path)), stem + AUDIO_DIR_SUFFIX)


def staging_audio_dir() -> str:
    """Dove finiscono le registrazioni e i file importati in un progetto non
    ancora salvato."""
    from .autosave import RECOVERY_DIR
    path = os.path.join(RECOVERY_DIR, "audio_non_salvato")
    os.makedirs(path, exist_ok=True)
    return path


# Per quanti giorni restano i file di progetti mai salvati che nessuna copia
# di recupero nomina (progetto scartato, o salvato: li' ce n'e' una copia).
STAGING_KEEP_DAYS = 30


def prune_staging_audio(now: Optional[float] = None) -> int:
    """Toglie da staging_audio_dir i WAV piu' vecchi di STAGING_KEEP_DAYS che
    nessuna copia di recupero nomina; ritorna quanti. Se una copia non si
    legge non toglie niente."""
    from .autosave import RECOVERY_DIR
    limit = (time.time() if now is None else now) - STAGING_KEEP_DAYS * 86400
    removed = 0
    try:
        folder = staging_audio_dir()
        old = [e.path for e in os.scandir(folder)
               if e.name.lower().endswith(".wav") and e.is_file(follow_symlinks=False) and e.stat().st_mtime < limit]
        if not old:
            return 0
        copies = []
        for name in os.listdir(RECOVERY_DIR):
            if name.endswith(".st"):
                with open(os.path.join(RECOVERY_DIR, name), encoding="utf-8") as f:
                    copies.append(f.read())
    except (OSError, ValueError):
        return 0
    for path in old:
        if any(os.path.basename(path) in text for text in copies):
            continue
        try:
            os.remove(path)
            removed += 1
        except OSError:
            pass                    # in uso (Windows): al prossimo avvio
    return removed


def target_audio_dir(project_path: Optional[str]) -> str:
    """Cartella in cui importare un nuovo file audio per il progetto
    salvato in project_path (None = mai salvato), creata se serve."""
    path = audio_dir_for_project(project_path) if project_path else staging_audio_dir()
    os.makedirs(path, exist_ok=True)
    return path


def _safe_stem(name: str) -> str:
    stem = "".join(ch if ch.isalnum() or ch in " _-." else "_" for ch in name).strip(" .")
    return stem or "audio"


def unique_audio_path(directory: str, base_name: str, ext: str = ".wav") -> str:
    """Percorso libero in directory: base_name.wav, poi base_name_2.wav, ..."""
    stem = _safe_stem(base_name)
    candidate = os.path.join(directory, stem + ext)
    n = 2
    while os.path.exists(candidate):
        candidate = os.path.join(directory, f"{stem}_{n}{ext}")
        n += 1
    return candidate


def import_audio_file(src_path: str, dest_dir: str) -> str:
    """Copia/converte src_path in un WAV a AUDIO_SAMPLE_RATE dentro
    dest_dir e ritorna il nuovo percorso (assoluto). Un WAV PCM gia' a
    48 kHz viene copiato cosi' com'e'; gli altri file (WAV a un'altra
    frequenza, mp3/m4a/flac/ogg/aiff, vedi core.audio_decode) vengono
    ricampionati (resample_hq) e salvati a 24 bit. Solleva RuntimeError con
    un messaggio leggibile se il file non si puo' importare."""
    from .audio_decode import read_audio

    if not os.path.isfile(src_path):
        raise RuntimeError(tr("File audio non trovato: '{src_path}'", src_path=src_path))
    os.makedirs(dest_dir, exist_ok=True)
    stem = os.path.splitext(os.path.basename(src_path))[0]
    out_path = unique_audio_path(dest_dir, stem)
    if os.path.splitext(src_path)[1].lower() == ".wav":
        try:
            info = read_wav_info(src_path)
        except ValueError:
            info = None   # WAV insolito (es. compresso): ci pensa read_audio
        if info is not None and info.samplerate == AUDIO_SAMPLE_RATE and info.format_tag == _WAVE_FORMAT_PCM \
                and info.bits in (16, 24):
            shutil.copyfile(src_path, out_path)
            return out_path
    samples, rate = read_audio(src_path)
    write_wav(out_path, resample_hq(samples, rate, AUDIO_SAMPLE_RATE), AUDIO_SAMPLE_RATE, bits=24)
    return out_path


def consolidate_project_audio(project: Project, project_path: str) -> int:
    """Porta nella cartella audio del progetto (audio_dir_for_project) i
    file delle clip che stanno altrove (staging_audio_dir di un progetto
    mai salvato, cartella di un altro progetto dopo 'Salva con nome'),
    copiandoli e aggiornando AudioClip.file. I file mancanti restano
    com'erano. Ritorna quanti file sono stati copiati."""
    from .audio_takes import all_files, replace_file
    audio_dir = audio_dir_for_project(project_path)
    copied: Dict[str, str] = {}
    for track in project.tracks:
        for clip in track.audio_clips:
            for file in all_files(clip):          # anche le riprese non attive
                src = os.path.abspath(file)
                if os.path.dirname(src) == audio_dir or not os.path.isfile(src):
                    continue
                if src not in copied:
                    os.makedirs(audio_dir, exist_ok=True)
                    dest = os.path.join(audio_dir, os.path.basename(src))
                    if os.path.exists(dest) and not _same_file_content(src, dest):
                        stem, ext = os.path.splitext(os.path.basename(src))
                        dest = unique_audio_path(audio_dir, stem, ext)
                    if not os.path.exists(dest):
                        shutil.copyfile(src, dest)
                    copied[src] = dest
                replace_file(clip, file, copied[src])
    return len(copied)


def _same_file_content(a: str, b: str) -> bool:
    try:
        if os.path.getsize(a) != os.path.getsize(b):
            return False
        with open(a, "rb") as fa, open(b, "rb") as fb:
            while True:
                ca, cb = fa.read(1 << 20), fb.read(1 << 20)
                if ca != cb:
                    return False
                if not ca:
                    return True
    except OSError:
        return False


# ---------------------------------------------------------------------------
# Durata e posizione delle clip
# ---------------------------------------------------------------------------

_info_cache: Dict[tuple, Optional[WavInfo]] = {}
_info_lock = threading.Lock()


def _file_key(path: str) -> Optional[tuple]:
    try:
        st = os.stat(path)
    except OSError:
        return None
    return (os.path.abspath(path), st.st_size, st.st_mtime_ns)


def cached_wav_info(path: str) -> Optional[WavInfo]:
    """read_wav_info con cache (per percorso, dimensione e data di
    modifica): la vista Struttura brano la chiede a ogni ridisegno. None se
    il file manca o non e' leggibile."""
    key = _file_key(path)
    if key is None:
        return None
    with _info_lock:
        if key in _info_cache:
            return _info_cache[key]
    try:
        info = read_wav_info(path)
    except (ValueError, OSError, struct.error):
        info = None
    with _info_lock:
        _info_cache[key] = info
    return info


MISSING_CLIP_BEATS = 4.0


def clip_is_missing(clip: AudioClip) -> bool:
    return cached_wav_info(clip.file) is None


def clip_play_seconds(clip: AudioClip) -> float:
    """Secondi effettivamente riprodotti nel brano (file meno i tagli, per
    lo stretch); 0 se manca."""
    info = cached_wav_info(clip.file)
    if info is None:
        return 0.0
    return max(0.0, info.seconds - max(0.0, clip.trim_start) - max(0.0, clip.trim_end)) * _stretch(clip)


def _stretch(clip) -> float:
    s = getattr(clip, "stretch", 1.0) or 1.0
    return max(MIN_STRETCH, min(MAX_STRETCH, s))


def clip_duration_beats(clip: AudioClip, tempo_map) -> float:
    """Durata in beat della clip nella posizione in cui si trova (con cambi
    di tempo la stessa clip occupa piu' o meno beat a seconda di dove sta).
    Una clip con il file mancante vale MISSING_CLIP_BEATS, cosi' resta
    visibile (e cliccabile per ritrovare il file) nella vista Struttura brano."""
    from .tempo_map import beat_at_elapsed_seconds, seconds_for_beats
    seconds = clip_play_seconds(clip)
    if seconds <= 0:
        return MISSING_CLIP_BEATS
    start_s = seconds_for_beats(tempo_map, clip.start_beat)
    return beat_at_elapsed_seconds(tempo_map, 0.0, start_s + seconds) - clip.start_beat


def clip_loops(clip: AudioClip, tempo_map) -> bool:
    return clip.loop_length > clip_duration_beats(clip, tempo_map) + 1e-6 and clip_play_seconds(clip) > 0


def clip_span_beats(clip: AudioClip, tempo_map) -> float:
    """Quanti beat occupa la clip nel brano: la parte suonata, o tutta la
    ripetizione in loop."""
    return clip.loop_length if clip_loops(clip, tempo_map) else clip_duration_beats(clip, tempo_map)


def loop_repeats(clip: AudioClip, tempo_map) -> List[AudioClip]:
    """La clip come la si sente: se si ripete in loop, una copia per giro
    (l'ultimo tagliato dove finisce la ripetizione), con la dissolvenza in
    entrata solo sul primo e quella in uscita solo sull'ultimo. Altrimenti
    [clip]."""
    if not clip_loops(clip, tempo_map):
        return [clip]
    period = clip_duration_beats(clip, tempo_map)
    end = clip.start_beat + clip.loop_length
    copies = []
    k = 0
    while clip.start_beat + k * period < end - 1e-6 and k < 4096:
        copy = dataclasses.replace(clip, start_beat=round(clip.start_beat + k * period, 6), loop_length=0.0,
                                   fade_in=clip.fade_in if k == 0 else 0.0, fade_out=0.0)
        if copy.start_beat + clip_duration_beats(copy, tempo_map) > end + 1e-6:
            trim_clip_end_to_beat(copy, end, tempo_map)
        copies.append(copy)
        k += 1
    copies[-1].fade_out = min(clip.fade_out, clip_play_seconds(copies[-1]))
    return copies


def audio_tracks_end_beat(project: Project, tracks: List[Track], tempo_map=None) -> float:
    """Beat in cui finisce l'ultima clip audio (con il file presente: una
    mancante non suona) delle tracce indicate."""
    clips = [c for t in tracks if t.is_audio for c in t.audio_clips if clip_play_seconds(c) > 0]
    if not clips:
        return 0.0
    if tempo_map is None:
        from .tempo_map import build_tempo_beat_map
        tempo_map = build_tempo_beat_map(project, tracks=tracks)
    return max(c.start_beat + clip_span_beats(c, tempo_map) for c in clips)


# ---------------------------------------------------------------------------
# Taglio e divisione delle clip (vista Struttura brano)
# ---------------------------------------------------------------------------

MIN_CLIP_SECONDS = 0.05


def clip_file_seconds(clip: AudioClip) -> float:
    info = cached_wav_info(clip.file)
    return info.seconds if info else 0.0


@contextlib.contextmanager
def _play_order_trims(*clips: AudioClip):
    """Dentro il blocco i tagli delle clip al contrario sono nell'ordine in
    cui si sentono (trim_start = quello che si salta all'inizio della clip,
    cioe' la fine del file), come quelli di una clip normale."""
    def swap():
        for clip in clips:
            if clip.reverse:
                clip.trim_start, clip.trim_end = clip.trim_end, clip.trim_start
    swap()
    try:
        yield
    finally:
        swap()


def trim_clip_start_to_beat(clip: AudioClip, new_start_beat: float, tempo_map) -> None:
    with _play_order_trims(clip):
        _trim_clip_start_to_beat(clip, new_start_beat, tempo_map)


def _trim_clip_start_to_beat(clip: AudioClip, new_start_beat: float, tempo_map) -> None:
    """Sposta l'inizio della clip a new_start_beat lasciando l'audio dov'e'
    nel tempo (si scopre o si nasconde l'inizio del file, come trascinando
    il bordo sinistro in un DAW). Trascinando a sinistra si puo' tornare
    fino all'inizio del file: per una ripresa, anche dentro il conteggio
    (note d'attacco suonate in anticipo)."""
    from .tempo_map import beat_at_elapsed_seconds, seconds_for_beats
    total = clip_file_seconds(clip)
    if total <= 0:
        return
    stretch = _stretch(clip)
    old_s = seconds_for_beats(tempo_map, clip.start_beat)
    new_s = seconds_for_beats(tempo_map, max(0.0, new_start_beat))
    trim = clip.trim_start + (new_s - old_s) / stretch
    trim = max(0.0, min(trim, total - max(0.0, clip.trim_end) - MIN_CLIP_SECONDS))
    clip.start_beat = round(beat_at_elapsed_seconds(tempo_map, 0.0, old_s + (trim - clip.trim_start) * stretch), 6)
    # la curva del volume resta sull'audio a cui si riferiva
    clip.gain_points = shift_gain_points(clip.gain_points, -(trim - clip.trim_start) * stretch)
    clip.trim_start = round(trim, 6)


def shift_gain_points(points, delta: float, length: Optional[float] = None) -> list:
    """I punti della curva del volume spostati di 'delta' secondi; quelli
    che escono dall'inizio (o, con 'length', dalla fine) della parte suonata
    lasciano al bordo un punto con il valore che la curva aveva li', cosi'
    il volume dentro non cambia."""
    if not points:
        return []
    moved = [(t + delta, db) for t, db in points]
    lo, hi = 0.0, length if length is not None else float("inf")
    inside = [(round(t, 6), db) for t, db in moved if lo - 1e-9 <= t <= hi + 1e-9]
    xs = np.array([t for t, _ in moved])
    edge_db = lambda x: round(float(gain_curve_db(np.array([x]), moved)[0]), 3)   # noqa: E731
    if xs.min() < lo - 1e-9 and (not inside or inside[0][0] > lo + 1e-9):
        inside.insert(0, (lo, edge_db(lo)))
    if length is not None and xs.max() > hi + 1e-9 and (not inside or inside[-1][0] < hi - 1e-9):
        inside.append((round(hi, 6), edge_db(hi)))
    if not inside:                    # tutti fuori da un lato: resta il valore al bordo
        inside = [(lo, edge_db(lo))]
    return inside


def trim_clip_end_to_beat(clip: AudioClip, new_end_beat: float, tempo_map) -> None:
    """Fa finire la clip a new_end_beat (al massimo alla fine del file)."""
    with _play_order_trims(clip):
        _trim_clip_end_to_beat(clip, new_end_beat, tempo_map)


def _trim_clip_end_to_beat(clip: AudioClip, new_end_beat: float, tempo_map) -> None:
    from .tempo_map import seconds_for_beats
    total = clip_file_seconds(clip)
    if total <= 0:
        return
    play = (seconds_for_beats(tempo_map, new_end_beat) - seconds_for_beats(tempo_map, clip.start_beat)) / _stretch(clip)
    play = max(MIN_CLIP_SECONDS, min(play, total - clip.trim_start))
    clip.trim_end = round(max(0.0, total - clip.trim_start - play), 6)


def split_clip(clip: AudioClip, at_beat: float, tempo_map) -> Optional[AudioClip]:
    """Divide la clip a at_beat: clip diventa la prima parte e viene
    ritornata la seconda (stesso file, tagli diversi). None se at_beat non
    cade dentro la clip."""
    with _play_order_trims(clip):
        second = _split_clip(clip, at_beat, tempo_map)
    if second is not None:
        clip.loop_length = second.loop_length = 0.0      # divisa, non si ripete piu' (la parte resta)
    if second is not None and second.reverse:
        second.trim_start, second.trim_end = second.trim_end, second.trim_start
    return second


def _split_clip(clip: AudioClip, at_beat: float, tempo_map) -> Optional[AudioClip]:
    from .tempo_map import seconds_for_beats
    total = clip_file_seconds(clip)
    offset = seconds_for_beats(tempo_map, at_beat) - seconds_for_beats(tempo_map, clip.start_beat)
    if total <= 0 or offset < MIN_CLIP_SECONDS or offset > clip_play_seconds(clip) - MIN_CLIP_SECONDS:
        return None
    fade_offset = offset                       # le dissolvenze sono in secondi del brano
    offset /= _stretch(clip)                   # i tagli in secondi del file
    # La dissolvenza in entrata resta alla prima parte, quella in uscita
    # passa alla seconda; al punto di divisione basta la microdissolvenza.
    second = dataclasses.replace(clip, name=f"{clip.name} (2)", start_beat=round(at_beat, 6),
                                 trim_start=round(clip.trim_start + offset, 6), fade_in=0.0)
    clip.trim_end = round(max(0.0, total - clip.trim_start - offset), 6)
    clip.fade_out = 0.0
    clip.fade_in = min(clip.fade_in, fade_offset)
    second.fade_out = min(second.fade_out, clip_play_seconds(second))
    if clip.gain_points:
        second.gain_points = shift_gain_points(clip.gain_points, -fade_offset)
        clip.gain_points = shift_gain_points(clip.gain_points, 0.0, length=fade_offset)
    return second


def clip_peak(clip: AudioClip) -> float:
    """Picco (valore assoluto, tutti i canali) della parte riprodotta della
    clip, senza il suo guadagno; 0 se il file manca o e' muto."""
    try:
        samples, rate = read_wav(clip.file)
    except (ValueError, OSError):
        return 0.0
    first = int(round(max(0.0, clip.trim_start) * rate))
    last = len(samples) - int(round(max(0.0, clip.trim_end) * rate))
    part = select_channel(samples[first:max(first, last)], clip.channel)
    return float(np.abs(part).max()) if part.size else 0.0


NORMALIZE_PEAK_DB = -1.0


def normalize_clip(clip: AudioClip, target_db: float = NORMALIZE_PEAK_DB) -> bool:
    """Imposta gain_db perche' il picco della clip arrivi a target_db (il file
    non cambia). False se la clip e' muta o il file manca."""
    peak = clip_peak(clip)
    if peak <= 1e-6:
        return False
    clip.gain_db = round(target_db - 20.0 * math.log10(peak), 2)
    return True


def slip_clip_content(clip: AudioClip, delta_seconds: float) -> None:
    """Sposta il contenuto dentro la clip lasciandone fermi inizio e
    lunghezza (slip edit): delta (secondi del brano) positivo mostra audio
    piu' avanti nel file. Si ferma ai bordi del file."""
    total = clip_file_seconds(clip)
    if total <= 0:
        return
    with _play_order_trims(clip):
        _slip(clip, delta_seconds)


def _slip(clip: AudioClip, delta_seconds: float) -> None:
    delta = max(-clip.trim_start, min(delta_seconds / _stretch(clip), clip.trim_end))
    clip.trim_start = round(clip.trim_start + delta, 6)
    clip.trim_end = round(max(0.0, clip.trim_end - delta), 6)


def extract_clip_audio(clip: AudioClip, out_path: str) -> None:
    """Scrive in out_path solo la parte riprodotta della clip, con le sue
    dissolvenze ed elaborazioni (per convertirla in notazione, vedi
    gui.audio_import_dialog)."""
    part, rate = clip_audio(clip)
    write_wav(out_path, part, rate, bits=16)


def clip_audio(clip: AudioClip, with_gain_curve: bool = False) -> Tuple[np.ndarray, int]:
    """La parte riprodotta della clip in memoria (frame, canali), con
    dissolvenze ed elaborazioni, in secondi del brano; con with_gain_curve
    anche la curva del volume (l'editor della clip la mostra a parte)."""
    samples, rate = read_wav(clip.file)
    trims = (clip.trim_end, clip.trim_start) if clip.reverse else (clip.trim_start, clip.trim_end)
    layer = AudioLayer(path=clip.file, start_seconds=0.0, trim_start=max(0.0, trims[0]),
                       trim_end=max(0.0, trims[1]), gain=1.0, pan=64, stretch=_stretch(clip),
                       transpose=clip.transpose, reverse=clip.reverse, channel=clip.channel,
                       pitch_correct=clip.pitch_correct)
    part = _layer_part(layer, samples, rate)
    if _layer_needs_stretch(layer):
        part = stretched(part, rate, layer.stretch, semitones=_layer_semitones(layer, part, rate))
    part = apply_fades(part, rate, clip.fade_in, clip.fade_out, clip.fade_shape)
    if clip.invert:
        part = -part
    if with_gain_curve and clip.gain_points:
        part = apply_gain_curve(part, rate, clip.gain_points)
    return part, rate


# ---------------------------------------------------------------------------
# Forma d'onda (per la vista Struttura brano)
# ---------------------------------------------------------------------------

_PEAK_BLOCK_FRAMES = 256
_peaks_cache: Dict[tuple, np.ndarray] = {}
_PEAKS_CACHE_MAX = 32


def waveform_peaks(clip: AudioClip, buckets: int) -> Optional[np.ndarray]:
    """buckets valori in [0, 1] (picco del valore assoluto, tutti i canali)
    della parte riprodotta della clip, per disegnarne la forma d'onda, con
    le dissolvenze gia' applicate (si vede quello che si sente). I picchi
    dell'intero file sono calcolati una volta per file e tenuti in memoria.
    None se il file manca."""
    key = _file_key(clip.file)
    if key is None or buckets < 1:
        return None
    peaks = _peaks_cache.get(key)
    if peaks is None:
        try:
            samples, _rate = read_wav(clip.file)
        except (ValueError, OSError):
            return None
        mono = np.abs(samples).max(axis=1) if len(samples) else np.zeros(0, dtype=np.float32)
        pad = (-len(mono)) % _PEAK_BLOCK_FRAMES
        if pad:
            mono = np.concatenate([mono, np.zeros(pad, dtype=np.float32)])
        peaks = mono.reshape(-1, _PEAK_BLOCK_FRAMES).max(axis=1) if len(mono) else mono
        while len(_peaks_cache) >= _PEAKS_CACHE_MAX:
            _peaks_cache.pop(next(iter(_peaks_cache)))
        _peaks_cache[key] = peaks
    info = cached_wav_info(clip.file)
    if info is None or len(peaks) == 0:
        return np.zeros(buckets, dtype=np.float32)
    first = int(max(0.0, clip.trim_start) * info.samplerate) // _PEAK_BLOCK_FRAMES
    last = max(first + 1, int(math.ceil((info.seconds - max(0.0, clip.trim_end)) * info.samplerate
                                        / _PEAK_BLOCK_FRAMES)))
    part = peaks[first:last]
    if len(part) == 0:
        return np.zeros(buckets, dtype=np.float32)
    edges = np.linspace(0, len(part), buckets + 1).astype(int)
    out = np.zeros(buckets, dtype=np.float32)
    for i in range(buckets):
        a, b = edges[i], max(edges[i + 1], edges[i] + 1)
        out[i] = part[a:min(b, len(part))].max() if a < len(part) else 0.0
    if clip.reverse:
        out = out[::-1].copy()
    play = clip_play_seconds(clip)
    if play > 0 and (clip.fade_in > 0 or clip.fade_out > 0):
        # inviluppo valutato al centro di ogni colonna
        t = (np.arange(buckets) + 0.5) * (play / buckets)
        out = out * fade_envelope_at(t, play, clip.fade_in, clip.fade_out, clip.fade_shape)
    if play > 0 and clip.gain_points:
        t = (np.arange(buckets) + 0.5) * (play / buckets)
        out = out * np.power(10.0, gain_curve_db(t, clip.gain_points) / 20.0)
    return np.clip(out, 0.0, 1.0)


# ---------------------------------------------------------------------------
# Mix
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class AudioLayer:
    """Una clip pronta da mixare: dove (in secondi dall'inizio del
    rendering), quale parte del file e con che guadagno/pan."""
    path: str
    start_seconds: float
    trim_start: float
    trim_end: float
    gain: float          # lineare, gia' comprensivo di gain clip, volume traccia e master
    pan: int             # 0-127, 64 = centro
    fade_in: float = 0.0
    fade_out: float = 0.0
    fade_shape: str = "linear"
    # Secondi della clip gia' tagliati via perche' cadevano prima di 0 (vedi
    # build_audio_layers): la dissolvenza in entrata ne tiene conto.
    head_skip: float = 0.0
    stretch: float = 1.0
    # Una clip che segue un tempo che cambia al suo interno: ((da, a, stretch)
    # in secondi della parte suonata del file), ogni tratto al tempo della sua
    # battuta (vedi tempo_segments). Vuoto = 'stretch' uguale per tutta.
    segments: tuple = ()
    # Elaborazioni della clip (AudioClip.transpose, reverse, channel); la
    # fase invertita e' gia' nel segno di 'gain'. Con reverse, trim_start e
    # trim_end sono quelli del file rovesciato.
    transpose: float = 0.0
    reverse: bool = False
    channel: str = "stereo"
    # Curva del volume (AudioClip.gain_points), in secondi della parte
    # suonata: come le dissolvenze, tiene conto di head_skip.
    gain_points: tuple = ()
    # Correzione dell'intonazione (AudioClip.pitch_correct) e la tonalita'
    # del brano che da' la scala ("" = stimata dalle note).
    pitch_correct: int = 0
    pitch_key: str = ""


def db_to_gain(db: float) -> float:
    return 10.0 ** (db / 20.0)


# ---------------------------------------------------------------------------
# Time-stretch (pedalboard, Rubber Band): lento, quindi in cache
# ---------------------------------------------------------------------------

MIN_STRETCH, MAX_STRETCH = 0.25, 4.0
_stretch_cache: "OrderedDict[tuple, np.ndarray]" = OrderedDict()
_stretch_lock = threading.Lock()
# in byte, non in clip: con "tempo fisso" una ripresa e' un pezzo per battuta
_STRETCH_CACHE_MAX_BYTES = cache_budget("stretch")


def clear_caches() -> None:
    """Svuota le cache in memoria dei file decodificati e dei time-stretch."""
    with _decoded_lock:
        _decoded.clear()
    with _stretch_lock:
        _stretch_cache.clear()


def _has_shift(semitones) -> bool:
    if isinstance(semitones, np.ndarray):
        return bool(np.any(np.abs(semitones) > 1e-6))
    return abs(semitones) > 1e-6


def _stretch_lookup(key: tuple, from_disk: bool = True) -> Optional[np.ndarray]:
    """Lo stretch gia' calcolato per 'key': in memoria o, salvato a
    un'apertura precedente, nella cache su disco del progetto."""
    with _stretch_lock:
        hit = _stretch_cache.get(key)
        if hit is not None:
            _stretch_cache.move_to_end(key)
            return hit
    if not from_disk:
        return None
    from . import disk_cache
    hit = disk_cache.load("stretch:" + repr(key))
    if hit is not None:
        _stretch_store(key, hit, to_disk=False)
    return hit


def _stretch_store(key: tuple, y: np.ndarray, to_disk: bool = True) -> None:
    if to_disk:
        from . import disk_cache
        disk_cache.store("stretch:" + repr(key), y)
    with _stretch_lock:
        _stretch_cache[key] = y
        total = sum(a.nbytes for a in _stretch_cache.values())
        while total > _STRETCH_CACHE_MAX_BYTES and len(_stretch_cache) > 1:
            _old, old = _stretch_cache.popitem(last=False)
            total -= old.nbytes


def stretched(samples: np.ndarray, rate: int, stretch: float, key: Optional[tuple] = None,
              semitones: float = 0.0) -> np.ndarray:
    """samples (frame, canali) allungati di 'stretch' (1.1 = 10% piu'
    lenti) senza cambiare l'intonazione, e trasposti di 'semitones' senza
    cambiare la durata. Con 'key' il risultato resta in memoria (le stesse
    clip si riascoltano spesso). Senza pedalboard si ricampiona (cambia
    anche l'intonazione: meglio che non suonare) e non si traspone."""
    if (abs(stretch - 1.0) < 1e-6 and not _has_shift(semitones)) or len(samples) == 0:
        return samples
    if key is not None:
        hit = _stretch_lookup(key)
        if hit is not None:
            return hit
    x = np.ascontiguousarray(np.asarray(samples, dtype=np.float32).T)
    try:
        import pedalboard
        shift = (np.ascontiguousarray(semitones, dtype=np.float64) if isinstance(semitones, np.ndarray)
                 else float(semitones))
        y = pedalboard.time_stretch(x, float(rate), stretch_factor=1.0 / stretch,
                                    pitch_shift_in_semitones=shift).T
    except Exception:
        y = resample(samples, rate, int(round(rate / stretch))) if stretch > 0 else samples
    if _has_shift(semitones):
        # Rubber Band puo' sbagliare la lunghezza di qualche campione: la
        # trasposizione non deve spostare quello che segue
        exact = int(round(len(samples) * stretch))
        if len(y) > exact:
            y = y[:exact]
        elif len(y) < exact:
            y = np.concatenate([y, np.zeros((exact - len(y), y.shape[1]), dtype=np.float32)])
    y = np.ascontiguousarray(y, dtype=np.float32)
    if key is not None:
        _stretch_store(key, y)
    return y


def _layer_stretch_key(layer: "AudioLayer", samplerate: int) -> tuple:
    return (_file_key(layer.path), layer.trim_start, layer.trim_end, layer.stretch, samplerate, layer.segments,
            layer.transpose, layer.reverse, layer.channel, layer.pitch_correct, layer.pitch_key)


def select_channel(samples: np.ndarray, channel: str) -> np.ndarray:
    """Il canale di un file usato da una clip (AudioClip.channel): "left" e
    "right" uno solo, "mono" la media dei due; "stereo" com'e'. Un file
    mono resta com'e'."""
    if channel == "stereo" or samples.ndim < 2 or samples.shape[1] < 2:
        return samples
    if channel == "left":
        return samples[:, :1]
    if channel == "right":
        return samples[:, 1:2]
    return samples[:, :2].mean(axis=1, keepdims=True).astype(np.float32)


def _layer_part(layer: "AudioLayer", samples: np.ndarray, samplerate: int) -> np.ndarray:
    """La parte del file che il layer suona, prima di stretch e
    dissolvenze: al contrario (i tagli del layer valgono gia' sul file
    rovesciato, vedi build_audio_layers) e con il canale scelto."""
    if layer.reverse:
        samples = samples[::-1]
    first = int(round(layer.trim_start * samplerate))
    last = len(samples) - int(round(layer.trim_end * samplerate))
    return select_channel(samples[first:max(first, last)], layer.channel)


def _layer_needs_stretch(layer: "AudioLayer") -> bool:
    return (abs(layer.stretch - 1.0) > 1e-6 or abs(layer.transpose) > 1e-6 or bool(layer.segments)
            or layer.pitch_correct > 0)


def _layer_semitones(layer: "AudioLayer", part: np.ndarray, samplerate: int):
    """La trasposizione del layer: un numero, o con la correzione
    dell'intonazione una curva per campione (core.pitch_correct)."""
    if layer.pitch_correct <= 0:
        return layer.transpose
    from .pitch_correct import correction_curve
    mono = part.mean(axis=1) if part.ndim == 2 else part
    return layer.transpose + correction_curve(mono, samplerate, layer.pitch_correct / 100.0, layer.pitch_key)


def _stretch_layer_part(layer: "AudioLayer", part: np.ndarray, samplerate: int) -> np.ndarray:
    key = _layer_stretch_key(layer, samplerate)
    if layer.pitch_correct > 0:
        hit = _stretch_lookup(key)            # l'analisi delle note costa: prima la cache
        if hit is not None:
            return hit
    semitones = _layer_semitones(layer, part, samplerate)
    if layer.segments:
        return stretched_segments(part, samplerate, layer.segments, key=key, semitones=semitones)
    return stretched(part, samplerate, layer.stretch, key=key, semitones=semitones)


SEGMENT_CROSSFADE = 0.005    # fra un tratto e l'altro di uno stretch a tratti


def tempo_segments(clip: AudioClip, tempo_map, trim_start: float) -> tuple:
    """I tratti di una clip che segue il tempo del brano (source_bpm > 0)
    dove il tempo cambia dentro la clip: ((da, a, stretch), ...) in secondi
    della parte suonata del file (che comincia a trim_start), ciascuno allo
    stretch del tempo della sua battuta. () se il tempo non cambia (basta
    lo stretch della clip)."""
    if clip.source_bpm <= 0:
        return ()
    info = cached_wav_info(clip.file)
    if info is None:
        return ()
    from .tempo_map import value_at_beat
    per_second = clip.source_bpm / 60.0                     # beat del brano per secondo di file
    length = info.seconds - trim_start - max(0.0, clip.trim_end)
    if length <= 0:
        return ()
    first = clip.start_beat + (trim_start - max(0.0, clip.trim_start)) * per_second
    last = first + length * per_second
    cuts = [first] + [b for b, _v in tempo_map if first + 1e-6 < b < last - 1e-6] + [last]
    if len(cuts) == 2:
        return ()
    out = []
    for a, b in zip(cuts, cuts[1:]):
        bpm = value_at_beat(tempo_map, a) or clip.source_bpm
        stretch = max(MIN_STRETCH, min(MAX_STRETCH, clip.source_bpm / bpm))
        out.append((round((a - first) / per_second, 6), round((b - first) / per_second, 6), round(stretch, 6)))
    return tuple(out)


def stretched_segments(samples: np.ndarray, rate: int, segments: tuple, key: Optional[tuple] = None,
                       semitones: float = 0.0) -> np.ndarray:
    """samples stirati tratto per tratto (segments, vedi tempo_segments):
    ogni tratto alla sua lunghezza esatta, uniti con una dissolvenza
    incrociata di SEGMENT_CROSSFADE (ogni tratto sborda un poco nel
    successivo, cosi' all'unione non c'e' un clic). In cache come stretched."""
    if key is not None:
        hit = _stretch_lookup(key)
        if hit is not None:
            return hit
    pad = int(SEGMENT_CROSSFADE * rate)
    pieces = []
    for a, b, stretch in segments:
        first, last = int(round(a * rate)), min(len(samples), int(round(b * rate)))
        if last <= first:
            continue
        stop = min(len(samples), last + pad)
        shift = semitones[first:stop] if isinstance(semitones, np.ndarray) else semitones
        piece = stretched(samples[first:stop], rate, stretch, semitones=shift)
        exact = int(round((last - first) * stretch))
        need = exact + pad
        if len(piece) < need:
            piece = np.concatenate([piece, np.zeros((need - len(piece), piece.shape[1]), np.float32)])
        pieces.append((piece[:need], exact))
    if not pieces:
        return samples[:0]
    total = sum(exact for _p, exact in pieces) + pad
    out = np.zeros((total, samples.shape[1]), dtype=np.float32)
    ramp = np.linspace(0.0, 1.0, pad, dtype=np.float32)[:, None] if pad else None
    pos = 0
    for k, (piece, exact) in enumerate(pieces):
        piece = piece.astype(np.float32, copy=True)
        if pad and k > 0:
            piece[:pad] *= ramp                     # entra mentre il tratto prima esce
        if pad and k < len(pieces) - 1:
            piece[exact:exact + pad] *= ramp[::-1]
        out[pos:pos + len(piece)] += piece
        pos += exact
    out = out[:pos]
    if key is not None:
        _stretch_store(key, out)
    return out


def warm_stretched_layers(layers: List["AudioLayer"], samplerate: int = AUDIO_SAMPLE_RATE,
                          stop_check=None) -> int:
    """Calcola in anticipo (nella cache) lo stretch delle clip che ne hanno
    uno, con le stesse chiavi del mix: chiamata in sottofondo (vedi
    core.effect_render.prerender_stems), il Play le trova pronte. Ritorna
    quante ne ha calcolate."""
    done = 0
    for layer in layers:
        if not _layer_needs_stretch(layer):
            continue
        if stop_check and stop_check():
            break
        key = _layer_stretch_key(layer, samplerate)
        if _stretch_lookup(key) is not None:
            continue
        try:
            samples, rate = decoded_wav(layer.path)
        except (ValueError, OSError):
            continue
        if rate != samplerate:
            continue
        part = _layer_part(layer, samples, samplerate)
        if len(part):
            _stretch_layer_part(layer, part, samplerate)
            done += 1
    return done


def adapt_clips_to_tempo(project: Project) -> List[AudioClip]:
    """Le clip che seguono il tempo del brano (source_bpm > 0) prendono lo
    stretch che le fa durare, con la mappa del tempo di adesso, tante battute
    quante ne occupavano al loro tempo: inizio e fine cadono sui beat giusti
    anche se il tempo cambia dentro la clip (dentro, ogni tratto segue la sua
    battuta: vedi tempo_segments). Ritorna quelle cambiate."""
    following = [c for t in project.tracks if t.is_audio for c in t.audio_clips if c.source_bpm > 0]
    if not following:
        return []
    from .tempo_map import build_tempo_beat_map, seconds_for_beats, value_at_beat
    tempo_map = build_tempo_beat_map(project)
    changed = []
    for clip in following:
        info = cached_wav_info(clip.file)
        file_part = (info.seconds - max(0.0, clip.trim_start) - max(0.0, clip.trim_end)) if info else 0.0
        if file_part > 0:
            beats = file_part * clip.source_bpm / 60.0          # le battute che occupa al suo tempo
            song = seconds_for_beats(tempo_map, clip.start_beat + beats) - seconds_for_beats(tempo_map, clip.start_beat)
            ratio = song / file_part
        else:
            ratio = clip.source_bpm / (value_at_beat(tempo_map, clip.start_beat) or project.tempo_bpm)
        stretch = round(max(MIN_STRETCH, min(MAX_STRETCH, ratio)), 6)
        if abs(stretch - clip.stretch) > 1e-6:
            clip.stretch = stretch
            changed.append(clip)
    return changed


# Microdissolvenza sempre presente su ogni bordo di clip (anche al punto di
# una divisione): toglie il clic di un taglio a meta' di un suono senza
# cambiare in modo udibile l'attacco.
MICRO_FADE_SECONDS = 0.005


def _fade_curve(p: np.ndarray, shape: str) -> np.ndarray:
    """p in [0, 1] -> guadagno in [0, 1] della dissolvenza."""
    p = np.clip(p, 0.0, 1.0)
    return np.sin(p * (np.pi / 2)) if shape == "equal" else p


def fade_envelope_at(t: np.ndarray, length: float, fade_in: float, fade_out: float,
                     shape: str = "linear") -> np.ndarray:
    """Guadagno delle dissolvenze ai tempi t (secondi dall'inizio della parte
    riprodotta, lunga 'length'), senza la microdissolvenza. Serve a
    disegnarle (forma d'onda, maniglie)."""
    g = np.ones(len(t), dtype=np.float32)
    if fade_in > 0:
        g *= _fade_curve(t / fade_in, shape).astype(np.float32)
    if fade_out > 0:
        g *= _fade_curve((length - t) / fade_out, shape).astype(np.float32)
    return g


def apply_fades(part: np.ndarray, rate: int, fade_in: float, fade_out: float, shape: str = "linear",
                head_skip: float = 0.0) -> np.ndarray:
    """Applica a 'part' (forma (frame, canali), la parte riprodotta della
    clip senza i primi head_skip secondi) le dissolvenze della clip, mai piu'
    corte della microdissolvenza. Ritorna una copia (float32)."""
    n = len(part)
    if n == 0:
        return part
    out = part.astype(np.float32, copy=True)
    fade_in, fade_out = max(0.0, fade_in), max(0.0, fade_out)
    # "entrata/uscita" quando le due forme sono diverse (dissolvenza
    # incrociata automatica su un lato solo, vedi auto_crossfades)
    in_shape, _sep, out_shape = shape.partition("/")
    out_shape = out_shape or in_shape
    in_shape = in_shape if fade_in > MICRO_FADE_SECONDS else "linear"
    out_shape = out_shape if fade_out > MICRO_FADE_SECONDS else "linear"
    fade_in, fade_out = max(fade_in, MICRO_FADE_SECONDS), max(fade_out, MICRO_FADE_SECONDS)
    skip = int(round(max(0.0, head_skip) * rate))
    k_in = int(round(fade_in * rate))
    if skip < k_in:
        count = min(n, k_in - skip)
        ramp = _fade_curve((skip + np.arange(count)) / k_in, in_shape).astype(np.float32)
        out[:count] *= ramp[:, None]
    full_out = max(1, int(round(fade_out * rate)))
    k_out = min(n, full_out)
    # dall'ultimo frame (guadagno 0) indietro fino a k_out frame prima della fine
    ramp = _fade_curve(np.arange(k_out - 1, -1, -1) / full_out, out_shape)
    out[n - k_out:] *= ramp.astype(np.float32)[:, None]
    return out


# Dissolvenza incrociata automatica: dove una clip comincia prima che la
# precedente della stessa traccia finisca (e continua dopo), le due si
# incrociano per tutta la sovrapposizione, a potenza costante. Oltre questa
# durata la sovrapposizione e' voluta (due riprese che suonano insieme,
# "Tienile entrambe" della registrazione) e si lascia com'e'.
AUTO_CROSSFADE_MAX_SECONDS = 2.0


def auto_crossfades(clips: List[AudioClip], tempo_map) -> Dict[int, Tuple[float, float]]:
    """{id(clip): (entrata, uscita)} in secondi del brano: le dissolvenze
    incrociate automatiche delle clip udibili di una traccia che si
    sovrappongono in parte (vedi AUTO_CROSSFADE_MAX_SECONDS)."""
    from .tempo_map import seconds_for_beats
    spans = []
    for clip in clips:
        if clip.muted:
            continue
        play = clip_play_seconds(clip)
        if play <= 0:
            continue
        start = seconds_for_beats(tempo_map, clip.start_beat)
        spans.append((start, start + play, clip))
    spans.sort(key=lambda s: (s[0], s[1]))
    out: Dict[int, Tuple[float, float]] = {}
    for i, (a_start, a_end, a) in enumerate(spans):
        for b_start, b_end, b in spans[i + 1:]:
            if b_start >= a_end - 1e-6:
                break
            overlap = a_end - b_start
            if b_start <= a_start + 1e-6 or b_end <= a_end + 1e-6 or overlap > AUTO_CROSSFADE_MAX_SECONDS:
                continue                   # una dentro l'altra, o sovrapposizione voluta
            a_in, a_out = out.get(id(a), (0.0, 0.0))
            b_in, b_out = out.get(id(b), (0.0, 0.0))
            out[id(a)] = (a_in, max(a_out, overlap))
            out[id(b)] = (max(b_in, overlap), b_out)
    return out


def _with_crossfade(fade: float, shape: str, auto: float) -> Tuple[float, str]:
    """La dissolvenza di un lato con quella incrociata automatica: vince la
    piu' lunga, e quella automatica e' a potenza costante."""
    return (auto, "equal") if auto > fade + 1e-6 else (fade, shape)


GAIN_CURVE_MIN_DB, GAIN_CURVE_MAX_DB = -60.0, 12.0


def gain_curve_db(t: np.ndarray, points) -> np.ndarray:
    """dB della curva del volume ai tempi t (secondi della parte suonata)."""
    if not points:
        return np.zeros(len(t), dtype=np.float32)
    xs = np.array([p[0] for p in points], dtype=np.float64)
    ys = np.array([max(GAIN_CURVE_MIN_DB, min(GAIN_CURVE_MAX_DB, p[1])) for p in points], dtype=np.float64)
    return np.interp(t, xs, ys).astype(np.float32)


def apply_gain_curve(part: np.ndarray, rate: int, points, head_skip: float = 0.0) -> np.ndarray:
    """La curva del volume su 'part' (come apply_fades: senza i primi
    head_skip secondi). Al minimo (GAIN_CURVE_MIN_DB) e' silenzio. Ritorna
    una copia (float32)."""
    t = head_skip + np.arange(len(part), dtype=np.float64) / rate
    db = gain_curve_db(t, points)
    gains = np.where(db <= GAIN_CURVE_MIN_DB + 1e-6, 0.0, np.power(10.0, db / 20.0)).astype(np.float32)
    return part.astype(np.float32, copy=False) * gains[:, None]


RANGE_RAMP_SECONDS = 0.005     # rampa ai bordi di un tratto silenziato o attenuato


def adjust_gain_range(points, start: float, end: float, change_db: Optional[float]) -> list:
    """La curva del volume con il tratto [start, end] (secondi della parte
    suonata) abbassato di change_db (None = silenziato), con rampe brevi ai
    bordi: cosi' l'editor della clip silenzia o attenua un tratto senza
    toccare il file. I punti dentro il tratto si spostano insieme."""
    start, end = min(start, end), max(start, end)
    if end - start <= 0:
        return list(points)
    ramp = min(RANGE_RAMP_SECONDS, (end - start) / 4)

    def at(t):
        return round(float(gain_curve_db(np.array([t]), points)[0]), 3) if points else 0.0

    def changed(db):
        return GAIN_CURVE_MIN_DB if change_db is None else max(GAIN_CURVE_MIN_DB, round(db - change_db, 3))

    before, after = max(0.0, start - ramp), end + ramp
    out = [(t, db) for t, db in points if t < before - 1e-6 or t > after + 1e-6]
    out += [(round(before, 6), at(before)), (round(start, 6), changed(at(start)))]
    out += [(t, changed(db)) for t, db in points if start + 1e-6 < t < end - 1e-6]
    out += [(round(end, 6), changed(at(end))), (round(after, 6), at(after))]
    if start <= 1e-6:                    # dall'inizio: niente rampa prima
        out = [p for p in out if p[0] != round(before, 6) or p[1] == changed(at(start))]
    return sorted(dict(out).items())


def build_audio_layers(project: Project, tracks: List[Track], tempo_map,
                       offset_seconds: float = 0.0) -> List[AudioLayer]:
    """Clip udibili delle tracce audio fra 'tracks' (gia' filtrate per
    Solo/Mute dal chiamante), convertite in AudioLayer. offset_seconds
    sposta tutto indietro (riproduzione che parte a meta' brano senza
    streaming, vedi core.playback): la parte che cadrebbe prima di 0 viene
    tagliata. Le clip con il file mancante vengono saltate."""
    from .tempo_map import seconds_for_beats
    master = max(0, min(200, project.master_volume)) / 100.0
    layers = []
    for track in tracks:
        if not track.is_audio:
            continue
        track_gain = max(0, min(200, track.volume)) / 100.0 * master
        heard = [c for clip in track.audio_clips for c in loop_repeats(clip, tempo_map)]
        crossfades = auto_crossfades(heard, tempo_map)
        for clip in heard:
            if clip.muted or clip_play_seconds(clip) <= 0:
                continue
            auto_in, auto_out = crossfades.get(id(clip), (0.0, 0.0))
            fade_in, in_shape = _with_crossfade(max(0.0, clip.fade_in), clip.fade_shape, auto_in)
            fade_out, out_shape = _with_crossfade(max(0.0, clip.fade_out), clip.fade_shape, auto_out)
            fade_shape = in_shape if in_shape == out_shape else f"{in_shape}/{out_shape}"
            if clip.reverse:
                # al contrario: la clip suona il file rovesciato, dove i
                # tagli si scambiano di posto
                clip = dataclasses.replace(clip, trim_start=clip.trim_end, trim_end=clip.trim_start)
            start = seconds_for_beats(tempo_map, clip.start_beat) - offset_seconds
            trim_start = max(0.0, clip.trim_start)
            head_skip = 0.0
            stretch = _stretch(clip)
            if start < 0:
                trim_start -= start / stretch
                head_skip = -start
                start = 0.0
            layers.append(AudioLayer(
                path=os.path.abspath(clip.file), start_seconds=start, trim_start=trim_start,
                trim_end=max(0.0, clip.trim_end),
                gain=db_to_gain(clip.gain_db) * track_gain * (-1.0 if clip.invert else 1.0),
                pan=track.pan, fade_in=fade_in, fade_out=fade_out,
                fade_shape=fade_shape, head_skip=head_skip, stretch=stretch,
                segments=tempo_segments(clip, tempo_map, trim_start),
                transpose=clip.transpose, reverse=clip.reverse, channel=clip.channel,
                gain_points=tuple((float(t), float(db)) for t, db in clip.gain_points),
                pitch_correct=int(clip.pitch_correct), pitch_key=project.key if clip.pitch_correct else "",
            ))
    return layers


def layers_signature(layers: List[AudioLayer]) -> str:
    """Parte della chiave della cache di rendering (core.playback) che
    dipende dall'audio: include dimensione e data dei file, cosi' un file
    sostituito sul disco non riusa un mix vecchio."""
    return repr([(layer, _file_key(layer.path)) for layer in layers])


def _pan_gains(pan: int) -> Tuple[float, float]:
    """Bilanciamento: al centro entrambi i canali restano a 1 (nessun calo
    di volume rispetto a prima di aggiungere il pan), spostandosi si
    attenua solo il lato opposto."""
    p = max(-1.0, min(1.0, (pan - 64) / 63.0))
    return 1.0 - max(0.0, p), 1.0 + min(0.0, p)


def mix_layers(base: np.ndarray, samplerate: int, layers: List[AudioLayer], stems=()) -> np.ndarray:
    """Somma le clip a base (float, forma (frame, 2)) e ritorna il mix
    (piu' lungo di base se una clip finisce dopo). Nessun limite applicato
    qui: lo fa chi scrive il risultato su disco o nel driver.

    'stems' sono tracce gia' renderizzate ed elaborate (catena di effetti,
    vedi core.effect_render): [(campioni (frame, 2) a 'samplerate', inizio
    in secondi)], un inizio negativo ne taglia la parte iniziale."""
    # La lunghezza finale prima di mixare: allungare il mix a ogni clip lo
    # ricopierebbe tutto ogni volta (lentissimo con centinaia di pezzi). Il
    # mix si prepara subito lungo quanto serve e base vi si copia una volta.
    needed = len(base)
    for samples, start_seconds in stems:
        needed = max(needed, int(round(start_seconds * samplerate)) + len(samples))
    for layer in layers:
        info = cached_wav_info(layer.path)
        if info is not None:
            part = max(0.0, info.seconds - layer.trim_start - layer.trim_end) * layer.stretch
            needed = max(needed, int(round(layer.start_seconds * samplerate)) + int(math.ceil(part * samplerate)) + 2)
    mix = np.zeros((needed, 2), dtype=np.float32)
    mix[:len(base)] = base[:, :2]
    used = len(base)                               # fin dove si e' scritto davvero
    for samples, start_seconds in stems:
        offset = int(round(start_seconds * samplerate))
        part = samples[max(0, -offset):]
        offset = max(0, offset)
        end = offset + len(part)
        if len(part) == 0:
            continue
        if end > len(mix):
            mix = np.concatenate([mix, np.zeros((end - len(mix), 2), dtype=np.float32)])
        mix[offset:end] += part[:, :2]
        used = max(used, end)
    for layer in layers:
        try:
            samples, rate = decoded_wav(layer.path)
        except (ValueError, OSError):
            continue
        if rate != samplerate:
            samples = resample(samples, rate, samplerate)
        part = _layer_part(layer, samples, samplerate)
        if len(part) == 0:
            continue
        if _layer_needs_stretch(layer):
            part = _stretch_layer_part(layer, part, samplerate)
        part = apply_fades(part, samplerate, layer.fade_in, layer.fade_out, layer.fade_shape, layer.head_skip)
        if layer.gain_points:
            part = apply_gain_curve(part, samplerate, layer.gain_points, layer.head_skip)
        if part.shape[1] == 1:
            stereo = np.repeat(part, 2, axis=1)
        else:
            stereo = part[:, :2]
        left, right = _pan_gains(layer.pan)
        stereo = stereo * np.array([left * layer.gain, right * layer.gain], dtype=np.float32)
        offset = int(round(layer.start_seconds * samplerate))
        end = offset + len(stereo)
        if end > len(mix):
            mix = np.concatenate([mix, np.zeros((end - len(mix), 2), dtype=np.float32)])
        mix[offset:end] += stereo
        used = max(used, end)
    return mix[:used]


def _to_stereo(samples: np.ndarray) -> np.ndarray:
    if samples.shape[1] == 2:
        return samples
    if samples.shape[1] == 1:
        return np.repeat(samples, 2, axis=1)
    return samples[:, :2]


def mix_layers_with_wav(wav_path: str, layers: List[AudioLayer], stems=()) -> Tuple[np.ndarray, int]:
    """Il mix (float32 (frame, 2), frequenza) delle clip e degli stem sopra
    al WAV renderizzato wav_path (anche vuoto: un brano di sole tracce audio
    produce un rendering MIDI senza campioni). Un file mancante o
    illeggibile vale come silenzio."""
    try:
        base, rate = read_wav(wav_path)
        base = _to_stereo(base)
    except (ValueError, OSError):
        base, rate = np.zeros((0, 2), dtype=np.float32), AUDIO_SAMPLE_RATE
    return mix_layers(base, rate, layers, stems=stems), rate


def float_to_int16(samples: np.ndarray) -> np.ndarray:
    """Campioni float in [-1, 1] (oltre vengono limitati) -> int16, come li
    scrive write_wav a 16 bit, ma senza copie intermedie in piu'."""
    out = np.multiply(samples, 32767.0, dtype=np.float32)
    np.clip(out, -32767.0, 32767.0, out=out)
    np.rint(out, out=out)
    return out.astype(np.int16)


def mix_layers_into_wav(wav_path: str, layers: List[AudioLayer], out_path: Optional[str] = None,
                        bits: int = 16, stems=(), post=None) -> None:
    """Mixa le clip nel WAV renderizzato wav_path (vedi mix_layers_with_wav)
    e scrive il risultato in out_path (default: sopra a wav_path) a 'bits'
    bit. post(campioni, rate), se data, elabora il mix prima di scriverlo
    (catena del master)."""
    mixed, rate = mix_layers_with_wav(wav_path, layers, stems=stems)
    if post is not None:
        mixed = post(mixed, rate)
    write_wav(out_path or wav_path, mixed, rate, bits=bits)


# ---------------------------------------------------------------------------
# Unire i pezzi di una ripresa in una clip sola
# ---------------------------------------------------------------------------

JOIN_GAP_SECONDS = 0.1      # pezzi piu' lontani di cosi' non fanno parte dello stesso gruppo


def connected_pieces(clips: List[AudioClip], clip: AudioClip, tempo_map) -> List[AudioClip]:
    """I pezzi della stessa ripresa attorno a 'clip': le clip della traccia
    con lo stesso file che si toccano o si sovrappongono (a meno di
    JOIN_GAP_SECONDS), a catena. Per Quantizza l'audio, comping e tempo
    fisso, che ne lasciano tanti."""
    from .tempo_map import seconds_for_beats

    def span(c):
        start = seconds_for_beats(tempo_map, c.start_beat)
        return start, start + clip_play_seconds(c)

    same = sorted((c for c in clips if c.file == clip.file and not c.muted), key=lambda c: c.start_beat)
    if clip not in same:
        return [clip]
    group, (lo, hi) = [clip], span(clip)
    changed = True
    while changed:
        changed = False
        for c in same:
            if c in group:
                continue
            a, b = span(c)
            if a <= hi + JOIN_GAP_SECONDS and b >= lo - JOIN_GAP_SECONDS:
                group.append(c)
                lo, hi = min(lo, a), max(hi, b)
                changed = True
    return sorted(group, key=lambda c: c.start_beat)


def join_clips(project: Project, clips: List[AudioClip], dest_dir: str, name: str) -> AudioClip:
    """Una clip sola, con un file nuovo, che suona come i pezzi insieme
    (dissolvenze, guadagno e time-stretch gia' applicati): i file dei pezzi
    restano com'erano. Se i pezzi seguivano il tempo del brano, la nuova
    clip lo segue dal tempo di adesso."""
    from .tempo_map import build_tempo_beat_map, seconds_for_beats, value_at_beat
    tempo_map = build_tempo_beat_map(project)
    start_beat = min(c.start_beat for c in clips)
    probe = Project(tempo_bpm=project.tempo_bpm, time_sig=project.time_sig)
    probe.tempo_changes, probe.metrica_changes = list(project.tempo_changes), list(project.metrica_changes)
    probe.pickup = project.pickup
    track = probe.add_audio_track("unione")
    track.audio_clips = [dataclasses.replace(c) for c in clips]
    layers = build_audio_layers(probe, [track], tempo_map, offset_seconds=seconds_for_beats(tempo_map, start_beat))
    mixed = mix_layers(np.zeros((0, 2), dtype=np.float32), AUDIO_SAMPLE_RATE, layers)
    mono = all((cached_wav_info(c.file) or WavInfo(1, 1, 1, 16, 0, 0)).channels == 1 for c in clips)
    path = unique_audio_path(dest_dir, name)
    write_wav(path, mixed[:, :1] if mono else mixed, AUDIO_SAMPLE_RATE, bits=24)
    follows = any(c.source_bpm > 0 for c in clips)
    joined = AudioClip(name=name, file=path, start_beat=round(start_beat, 6))
    if follows:
        joined.source_bpm = float(value_at_beat(tempo_map, start_beat) or project.tempo_bpm)
    return joined

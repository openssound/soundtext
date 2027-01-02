"""
Impostazioni persistenti dell'applicazione, salvate in
~/.config/soundtext/settings.json su Linux (%APPDATA%\\SoundText\\ su
Windows, ~/Library/Application Support/SoundText/ su macOS), separate da
instruments.json. Gestisce il percorso del SoundFont (.sf2) predefinito
usato da fluidsynth per la riproduzione, eventuali override per singolo
strumento (vedi get_instrument_soundfont), ed e' pensato per essere esteso.
"""

import json
import logging
import os
import shutil
import sys
from typing import Dict, List, Optional, Tuple

# La variabile d'ambiente SOUNDTEXT_CONFIG_DIR sostituisce la cartella di
# configurazione (impostazioni, strumenti personalizzati, suoni del
# metronomo): la usano i test per non leggere ne' scrivere la configurazione
# reale dell'utente. Unica definizione: core.instruments la importa da qui.
if os.environ.get("SOUNDTEXT_CONFIG_DIR"):
    CONFIG_DIR = os.environ["SOUNDTEXT_CONFIG_DIR"]
elif sys.platform == "win32":
    CONFIG_DIR = os.path.join(os.environ.get("APPDATA", os.path.expanduser("~")), "SoundText")
elif sys.platform == "darwin":
    CONFIG_DIR = os.path.expanduser("~/Library/Application Support/SoundText")
else:
    CONFIG_DIR = os.path.expanduser("~/.config/soundtext")
SETTINGS_FILE = os.path.join(CONFIG_DIR, "settings.json")

_cache = None

# Le impostazioni che sono raccolte: una di un altro tipo (file modificato a
# mano) farebbe cadere chi la legge, e vale come se non ci fosse.
_CONTAINERS = {
    "instrument_soundfonts": dict, "drum_kit_overrides": dict, "input_latency_ms": dict, "hide_plugin_twins": dict,
    "audio_pitch_params": dict, "quantize_settings": dict, "download_sources": dict,
    "plugin_dirs": list, "instrument_fixes_accepted": list, "instrument_fixes_declined": list,
}

# I file di configurazione trovati rovinati in questa sessione: [(file, copia
# o "" se non si e' potuta fare)]. La finestra lo dice all'avvio.
config_problems: List[Tuple[str, str]] = []
_unreadable = set()         # file che non si sono potuti aprire: si mettono da parte prima di riscriverli


def _backup_name(path: str) -> str:
    """Il primo nome libero fra <path>.rovinato, <path>.rovinato-2..., o
    quello di una copia uguale gia' fatta a un avvio precedente."""
    n = 1
    while True:
        candidate = f"{path}.rovinato" + (f"-{n}" if n > 1 else "")
        if not os.path.exists(candidate):
            return candidate
        try:
            with open(path, "rb") as a, open(candidate, "rb") as b:
                if a.read() == b.read():
                    return candidate
        except OSError:
            pass
        n += 1


def keep_damaged_copy(path: str) -> None:
    """Il file di configurazione path e' rovinato, del tutto o in parte: ne
    tiene una copia accanto, perche' il prossimo salvataggio lo riscrive."""
    copy = _backup_name(path)
    try:
        if not os.path.exists(copy):
            shutil.copyfile(path, copy)
    except OSError:
        copy = ""
    logging.getLogger("soundtext").warning("File di configurazione rovinato: %s (copia: %s)", path, copy or "no")
    config_problems.append((path, copy))


def read_json_dict(path: str) -> dict:
    """Il contenuto di un file di configurazione, {} se non c'e' o non si
    legge: un file rovinato non deve impedire l'avvio (vedi keep_damaged_copy)."""
    try:
        with open(path, "r", encoding="utf-8-sig") as f:
            data = json.load(f)
        if isinstance(data, dict):
            return data
    except FileNotFoundError:
        return {}
    except OSError:
        _unreadable.add(path)
        config_problems.append((path, ""))
        return {}
    except (ValueError, RecursionError):        # JSON non valido, o byte che non sono UTF-8
        pass
    keep_damaged_copy(path)
    return {}


def _load() -> dict:
    global _cache
    if _cache is not None:
        return _cache
    data = read_json_dict(SETTINGS_FILE)
    wrong = [key for key, kind in _CONTAINERS.items() if key in data and not isinstance(data[key], kind)]
    if wrong:
        keep_damaged_copy(SETTINGS_FILE)
        for key in wrong:
            del data[key]
    _cache = data
    return data


def write_json_atomic(path: str, data) -> None:
    """Scrive un file di configurazione senza mai lasciarlo a meta': prima
    un file temporaneo nella stessa cartella, poi os.replace (come i brani,
    vedi core.project_io). Se il programma si chiude mentre scrive, resta il
    file di prima."""
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    tmp = f"{path}.{os.getpid()}.tmp"
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
            f.flush()
            os.fsync(f.fileno())
        if path in _unreadable:                 # non si e' potuto leggere: non si butta via
            if os.path.exists(path):
                os.replace(path, _backup_name(path))
            _unreadable.discard(path)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


def _save():
    write_json_atomic(SETTINGS_FILE, _cache)


def get_soundfont_path() -> Optional[str]:
    return _load().get("soundfont_path")


def set_soundfont_path(path: str):
    _load()
    _cache["soundfont_path"] = path
    _save()


def clear_soundfont_path():
    _load()
    _cache.pop("soundfont_path", None)
    _save()


def get_instrument_soundfont(instrument_name: str) -> Optional[str]:
    """SoundFont specifico per questo strumento (vedi Gestione strumenti),
    usato in riproduzione al posto di quello predefinito su tutti i canali
    MIDI assegnati a tracce con questo strumento. None se lo strumento non
    ha un override e deve usare il SoundFont predefinito."""
    return _load().get("instrument_soundfonts", {}).get(instrument_name)


def set_instrument_soundfont(instrument_name: str, path: str):
    _load()
    _cache.setdefault("instrument_soundfonts", {})[instrument_name] = path
    _save()


def clear_instrument_soundfont(instrument_name: str):
    _load()
    overrides = _cache.get("instrument_soundfonts")
    if overrides and instrument_name in overrides:
        del overrides[instrument_name]
        _save()


def get_all_instrument_soundfonts() -> Dict[str, str]:
    return dict(_load().get("instrument_soundfonts", {}))


def get_drum_kit_override(instrument_name: str) -> Optional[int]:
    """Numero di Program Change del drum kit General MIDI 2 (vedi
    core.instruments.GM_DRUM_KITS) scelto dall'utente per questo strumento a
    percussioni, applicato sopra al suo gm_program (vedi Gestione strumenti:
    a differenza degli altri campi, il kit percussioni si puo' cambiare
    anche per gli strumenti predefiniti come 'Drums'). None se lo strumento
    non ha un override e va usato il kit di base del profilo."""
    return _load().get("drum_kit_overrides", {}).get(instrument_name)


def set_drum_kit_override(instrument_name: str, program: int):
    _load()
    _cache.setdefault("drum_kit_overrides", {})[instrument_name] = int(program)
    _save()


def clear_drum_kit_override(instrument_name: str):
    _load()
    overrides = _cache.get("drum_kit_overrides")
    if overrides and instrument_name in overrides:
        del overrides[instrument_name]
        _save()


def get_all_drum_kit_overrides() -> Dict[str, int]:
    return dict(_load().get("drum_kit_overrides", {}))


def get_last_quantization_grid() -> int:
    return _load().get("audio_import_grid", 16)


def set_last_quantization_grid(denominator: int):
    _load()
    _cache["audio_import_grid"] = denominator
    _save()


def get_quick_song_sfz() -> bool:
    """«Un brano in 60 secondi»: usare gli strumenti campionati (SFZ) gia' scaricati (core.sound_advice)."""
    return bool(_load().get("quick_song_sfz", False))


def set_quick_song_sfz(value: bool):
    _load()
    _cache["quick_song_sfz"] = bool(value)
    _save()


def get_generator_view() -> dict:
    """Le finestre Genera...: {"more": «Altre regolazioni» aperto, "text": anteprima come testo}, com'erano l'ultima volta."""
    saved = _load().get("generator_view")
    saved = saved if isinstance(saved, dict) else {}
    return {"more": bool(saved.get("more", False)), "text": bool(saved.get("text", False))}


def set_generator_view(more: bool, text: bool):
    _load()
    _cache["generator_view"] = {"more": bool(more), "text": bool(text)}
    _save()


def get_last_quantization_ternary() -> bool:
    return _load().get("audio_import_ternary", False)


def set_last_quantization_ternary(ternary: bool):
    _load()
    _cache["audio_import_ternary"] = ternary
    _save()


def get_theme() -> str:
    return _load().get("theme", "dark")


def set_theme(name: str):
    _load()
    _cache["theme"] = "light" if name == "light" else "dark"
    _save()


def get_file_dialog_size():
    """Larghezza e altezza dell'ultimo dialogo file di Qt (Linux), o None."""
    size = _load().get("file_dialog_size")
    if isinstance(size, list) and len(size) == 2 and all(isinstance(v, int) and v > 0 for v in size):
        return tuple(size)
    return None


def set_file_dialog_size(width: int, height: int):
    _load()
    _cache["file_dialog_size"] = [int(width), int(height)]
    _save()


def get_metronome_sound() -> str:
    return _load().get("metronome_sound", "Click")


def set_metronome_sound(name: str):
    _load()
    _cache["metronome_sound"] = name
    _save()


def get_metronome_volume() -> int:
    return _load().get("metronome_volume", 80)


def set_metronome_volume(volume: int):
    _load()
    _cache["metronome_volume"] = max(0, min(100, int(volume)))
    _save()


def get_editor_text_size() -> int:
    """Dimensione in pixel del testo dell'editor della traccia (Ctrl+ / Ctrl-)."""
    return _load().get("editor_text_size", 13)


def set_editor_text_size(size: int):
    _load()
    _cache["editor_text_size"] = max(8, min(48, int(size)))
    _save()


def get_humanize_enabled() -> bool:
    return _load().get("humanize_enabled", False)


def set_humanize_enabled(value: bool):
    _load()
    _cache["humanize_enabled"] = bool(value)
    _save()


def get_humanize_amount() -> int:
    return _load().get("humanize_amount", 50)


def set_humanize_amount(amount: int):
    _load()
    _cache["humanize_amount"] = max(0, min(100, int(amount)))
    _save()


def get_playback_gain() -> float:
    """Guadagno lineare applicato dal synth fluidsynth in riproduzione
    (vedi core.playback): il default di fluidsynth (0.2) e' percepito come
    troppo silenzioso, ma un valore troppo alto satura il segnale PRIMA
    ancora che arrivi al driver audio, sentito come un crepitio/
    distorsione (con 1.2, su brani reali con mix densi, clippa oltre il 90%
    delle finestre da mezzo secondo). 0.9 e' un compromesso ragionevole; regolabile da Playback -> Volume di
    sintesi (gain)..."""
    return _load().get("playback_gain", 0.9)


def set_playback_gain(value: float):
    _load()
    _cache["playback_gain"] = max(0.1, min(2.0, float(value)))
    _save()


# Livello di latenza del synth in tempo reale per il dialogo "Suona con la
# tastiera" (Bassa/Media/Alta = 256/512/1024), espresso come dimensione del
# period in campioni a 48kHz: con 4 period ~21/43/85ms. Su Windows (WASAPI
# condiviso, che ignora la dimensione del period) si traduce invece nel
# numero di period, vedi core.playback._live_buffer_settings. Piu' basso =
# tasti piu' reattivi ma rischio di crepitii su macchine lente; la scelta
# giusta dipende dall'hardware, per questo e' regolabile dall'utente.
LIVE_PERIOD_SIZE_CHOICES = (256, 512, 1024)
LIVE_PERIOD_SIZE_DEFAULT = 512


def get_live_period_size() -> int:
    value = _load().get("live_period_size", LIVE_PERIOD_SIZE_DEFAULT)
    return value if value in LIVE_PERIOD_SIZE_CHOICES else LIVE_PERIOD_SIZE_DEFAULT


def set_live_period_size(value: int):
    if value not in LIVE_PERIOD_SIZE_CHOICES:
        return
    _load()
    _cache["live_period_size"] = value
    _save()


def get_midi_import_recognize_chords() -> bool:
    """Se vero, un gruppo di note simultanee riconosciuto come una qualita'
    di accordo nota viene importato in forma implicita (es. 'Cmaj7') invece
    che come blocco esplicito '[...]'. Predefinito falso: preserva sempre
    fedelmente il voicing/registro originale del MIDI, come prima
    dell'introduzione di questa opzione."""
    return _load().get("midi_import_recognize_chords", False)


def set_midi_import_recognize_chords(value: bool):
    _load()
    _cache["midi_import_recognize_chords"] = bool(value)
    _save()


def get_accidental_symbols() -> bool:
    """Se vero (predefinito), bemolli e diesis si scrivono nel testo con i
    simboli ♭ e ♯: mentre si scrive ('eb' diventa 'e♭' alla chiusura del
    token) e nel testo che i comandi generano. Falso: restano 'b' e '#'."""
    return _load().get("accidental_symbols", True)


def set_accidental_symbols(value: bool):
    _load()
    _cache["accidental_symbols"] = bool(value)
    _save()


def get_percussion_abbreviations() -> bool:
    """Se vero, il testo che i generatori scrivono usa le abbreviazioni
    delle percussioni ('bd', 'hh', 'sn'). Predefinito falso: i nomi lunghi
    si leggono meglio per chi comincia."""
    return _load().get("percussion_abbreviations", False)


def set_percussion_abbreviations(value: bool):
    _load()
    _cache["percussion_abbreviations"] = bool(value)
    _save()


# Soglia (in semitoni) sotto cui un pitch bend non e' un slide: 0,5 e' il
# minimo sensato (sotto, l'arrotondamento al semitono lo scarta comunque), 1,2
# coincide con la soglia di sempre su un canale con sensibilita' RPN di 12.
MIDI_IMPORT_SLIDE_THRESHOLD_MIN = 0.5
MIDI_IMPORT_SLIDE_THRESHOLD_MAX = 1.2
MIDI_IMPORT_SLIDE_THRESHOLD_DEFAULT = 0.8


def get_midi_import_slide_sensitive() -> bool:
    """Se vero, l'import MIDI usa la soglia slide personalizzata (vedi
    get_midi_import_slide_threshold) invece di quella di sempre. Predefinito
    falso: l'import resta identico a prima dell'introduzione dell'opzione."""
    return _load().get("midi_import_slide_sensitive", False)


def set_midi_import_slide_sensitive(value: bool):
    _load()
    _cache["midi_import_slide_sensitive"] = bool(value)
    _save()


def get_midi_import_slide_threshold() -> float:
    try:
        value = float(_load().get("midi_import_slide_threshold", MIDI_IMPORT_SLIDE_THRESHOLD_DEFAULT))
    except (TypeError, ValueError):
        value = MIDI_IMPORT_SLIDE_THRESHOLD_DEFAULT
    return max(MIDI_IMPORT_SLIDE_THRESHOLD_MIN, min(MIDI_IMPORT_SLIDE_THRESHOLD_MAX, value))


def set_midi_import_slide_threshold(value: float):
    _load()
    _cache["midi_import_slide_threshold"] = max(
        MIDI_IMPORT_SLIDE_THRESHOLD_MIN, min(MIDI_IMPORT_SLIDE_THRESHOLD_MAX, float(value)))
    _save()


def get_midi_import_bend_curve() -> bool:
    """Se vero, l'import MIDI scrive il pitch bend come curva esatta
    (automazione bend=, vedi core.midi_bend_curve) invece che come slide:
    per il bottleneck. Predefinito falso."""
    return bool(_load().get("midi_import_bend_curve", False))


def set_midi_import_bend_curve(value: bool):
    _load()
    _cache["midi_import_bend_curve"] = bool(value)
    _save()


def get_midi_import_fine_rhythm() -> bool:
    """Se vero, l'import MIDI usa i trentaduesimi dove spiegano gli attacchi
    meglio dei sedicesimi (brani suonati dal vivo). Predefinito falso."""
    return bool(_load().get("midi_import_fine_rhythm", False))


def set_midi_import_fine_rhythm(value: bool):
    _load()
    _cache["midi_import_fine_rhythm"] = bool(value)
    _save()


def get_midi_import_min_bend_semitones():
    """Valore da passare a min_bend_semitones dell'import MIDI: la soglia
    scelta se l'opzione e' attiva, altrimenti None (comportamento di sempre)."""
    return get_midi_import_slide_threshold() if get_midi_import_slide_sensitive() else None


# --- Registrazione delle tracce audio (core.audio_recording) ---------------

def get_audio_input_device() -> str:
    """Etichetta ('nome (driver)') dell'ingresso scelto l'ultima volta."""
    return _load().get("audio_input_device", "")


def set_audio_input_device(label: str):
    _load()
    _cache["audio_input_device"] = label
    _save()


def get_input_latency_ms(device_label: str) -> float:
    """Compensazione manuale della latenza di registrazione per quel
    dispositivo (ms), in aggiunta a quella dichiarata dal driver."""
    return float(_load().get("input_latency_ms", {}).get(device_label, 0.0))


def set_input_latency_ms(device_label: str, value: float):
    _load()
    _cache.setdefault("input_latency_ms", {})[device_label] = float(value)
    _save()


def get_record_count_in_bars() -> int:
    return int(_load().get("record_count_in_bars", 1))


def set_record_count_in_bars(value: int):
    _load()
    _cache["record_count_in_bars"] = max(0, min(4, int(value)))
    _save()


def get_audio_export_format() -> str:
    """L'estensione dell'ultimo formato audio esportato (".wav", ".mp3",
    ".flac", ".ogg"): le esportazioni la ripropongono."""
    value = str(_load().get("audio_export_format", ".wav"))
    return value if value in (".wav", ".mp3", ".flac", ".ogg") else ".wav"


def set_audio_export_format(ext: str):
    if ext not in (".wav", ".mp3", ".flac", ".ogg"):
        return
    _load()
    _cache["audio_export_format"] = ext
    _save()


def get_record_metronome() -> bool:
    return bool(_load().get("record_metronome", True))


def set_record_metronome(value: bool):
    _load()
    _cache["record_metronome"] = bool(value)
    _save()


def get_midi_input_port() -> str:
    """Nome dell'ultima tastiera MIDI scelta nel dialogo 'Suona con la
    tastiera' ('' = nessuna)."""
    return str(_load().get("midi_input_port", ""))


def set_midi_input_port(value: str):
    _load()
    _cache["midi_input_port"] = str(value or "")
    _save()


def get_audio_output() -> str:
    """Dove esce l'audio: "system" (PortAudio, il dispositivo del sistema) o
    "jack" (SoundText come client JACK, vedi core.jack_output)."""
    value = _load().get("audio_output", "system")
    return value if value in ("system", "jack") else "system"


def set_audio_output(value: str):
    _load()
    _cache["audio_output"] = value if value in ("system", "jack") else "system"
    _save()


def get_plugin_dirs() -> List[str]:
    """Cartelle in piu' in cui cercare i plugin VST3 (oltre a quelle
    standard del sistema, vedi core.plugins.vst3_dirs)."""
    return list(_load().get("plugin_dirs", []))


def set_plugin_dirs(dirs: List[str]):
    _load()
    _cache["plugin_dirs"] = [d for d in dirs if d]
    _save()


def get_hide_plugin_twins(fmt: str) -> bool:
    """Nell'elenco dei plugin, nascondere quelli di questo formato ("clap",
    "au") che esistono anche come VST3: di solito si'."""
    return bool(_load().get("hide_plugin_twins", {}).get(fmt, True))


def set_hide_plugin_twins(fmt: str, hide: bool):
    _load()
    _cache["hide_plugin_twins"] = {**_cache.get("hide_plugin_twins", {}), fmt: bool(hide)}
    _save()


def get_accepted_instrument_fixes() -> List[str]:
    """Strumenti salvati come ripiego dalle versioni vecchie (vedi
    core.instruments.legacy_instrument_fix) che l'utente ha fatto correggere."""
    return list(_load().get("instrument_fixes_accepted", []))


def get_declined_instrument_fixes() -> List[str]:
    """...e quelli che ha voluto tenere com'erano: non si chiede piu'."""
    return list(_load().get("instrument_fixes_declined", []))


def record_instrument_fix(name: str, accepted: bool):
    _load()
    key = "instrument_fixes_accepted" if accepted else "instrument_fixes_declined"
    names = _cache.setdefault(key, [])
    if name not in names:
        names.append(name)
    _save()


def get_language() -> Optional[str]:
    """Lingua dell'interfaccia scelta in Opzioni ("it", "en", "fr", "es"),
    None se mai scelta (si usa quella del sistema, vedi core.i18n)."""
    return _load().get("language")


def set_language(code: str):
    """Vale dal prossimo avvio (vedi core.i18n)."""
    _load()
    _cache["language"] = code
    _save()


def get_freeze_comment() -> bool:
    """Se Congela la trasformazione scrive sopra le note da dove vengono."""
    return _load().get("freeze_comment", True)


def set_freeze_comment(enabled: bool):
    _load()
    _cache["freeze_comment"] = bool(enabled)
    _save()


def get_audio_pitch_params() -> dict:
    """Parametri avanzati del pitch tracking dell'import audio scelti in
    Opzioni -> Import audio (vedi gui.audio_pitch_dialog): solo quelli
    cambiati; vuoto = valori standard."""
    return dict(_load().get("audio_pitch_params", {}))


def set_audio_pitch_params(params: dict):
    _load()
    if params:
        _cache["audio_pitch_params"] = dict(params)
    else:
        _cache.pop("audio_pitch_params", None)
    _save()


def get_quantize_settings() -> dict:
    """Quantizzazione regolabile scelta l'ultima volta (forza, finestra,
    swing, pulizia: vedi core.audio_quantize.QuantizeSettings e
    gui.quantize_options): solo i valori cambiati; vuoto = quella di sempre."""
    return dict(_load().get("quantize_settings", {}))


def set_quantize_settings(values: dict):
    _load()
    if values:
        _cache["quantize_settings"] = dict(values)
    else:
        _cache.pop("quantize_settings", None)
    _save()


def get_download_sources() -> Dict[str, str]:
    """Indirizzi cambiati dall'utente per le voci di "Scarica e installa"
    (Opzioni -> Sorgenti dei download, vedi core.downloads.sources): solo
    quelli diversi dall'originale."""
    return dict(_load().get("download_sources", {}))


def set_download_sources(values: Dict[str, str]):
    _load()
    if values:
        _cache["download_sources"] = dict(values)
    else:
        _cache.pop("download_sources", None)
    _save()


def get_arrangement_row_height() -> int:
    """Altezza delle righe della vista Struttura brano (Vista -> Altezza
    delle tracce); 0 = quella predefinita."""
    return int(_load().get("arrangement_row_height", 0) or 0)


def set_arrangement_row_height(height: int):
    _load()
    _cache["arrangement_row_height"] = int(height)
    _save()

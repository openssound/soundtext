"""
Serializzazione/deserializzazione del progetto nel formato testuale
descritto nella sezione 7 delle specifiche (Tempo, Metrica, blocchi
Pattern %Nome:, blocchi <Strumento> <indice>:), esteso con:
- blocchi Strumento Nome: per incorporare nel file la definizione degli
  eventuali strumenti personalizzati usati dal progetto (caricamento
  automatico);
- blocchi Mixer Nome: per persistere volume/pan/mute/solo e invio a
  riverbero/chorus di ogni traccia (altrimenti andrebbero persi ad ogni
  salvataggio/ricaricamento).

Questo e' anche il formato di salvataggio nativo (estensione .st, letta
tramite ST-Syntax — la grammatica del SoundText Language):
resta leggibile e modificabile a mano, coerentemente con la filosofia
"notazione testuale" del prodotto.
"""

import re
import os
from typing import Optional, List

from .model import Project, Clip, AudioClip, AudioTake, AUDIO_INSTRUMENT_NAME, Effect, FADE_SHAPES, CLIP_CHANNELS
from .arrangement import flatten_clips_to_text
from .notation import upgrade_midi_refs
from .i18n import tr
from .effects import DEFAULT_REVERB_ROOM, EFFECT_KINDS, REVERB_ROOMS, choice_key, clamp_params
from .instruments import (
    list_instrument_names, is_custom_instrument,
    ensure_instrument_available, resolve_instrument_type, InstrumentProfile,
    register_unresolved_instrument, unknown_instrument_message, legacy_instrument_fix,
    unrecognized_header_message,
)
from .settings import get_accepted_instrument_fixes
from .version import get_app_root, pick_writable_dir, USER_DATA_ROOT
from st_language import NotationError, upgrade_song_text
from st_language.song import PATTERN_SCOPE_VERSION
from st_language.stfile import (  # noqa: F401  (formato dei file .st, vedi st_language/stfile.py)
    RE_TEMPO, RE_METRICA, RE_MASTER, RE_KEY, RE_AMBIENTE, RE_TEMPO_LIST_HDR,
    RE_METRICA_LIST_HDR, RE_BAR_VALUE, RE_PATTERN_HDR, RE_INSTRUMENT_HDR, RE_MIXER_HDR,
    RE_EFFECTS_HDR, RE_MASTER_CHAIN_HDR, RE_EFFECT_ITEM, RE_SYNTH_HDR, RE_BOX_HDR, RE_AUDIO_HDR,
    RE_AUDIO_FILE, RE_AUDIO_TRIM, RE_AUDIO_GAIN, RE_AUDIO_INPUT, RE_AUDIO_CHANNELS,
    RE_TRACK_HDR, RE_TRACK_HDR_EXPLICIT, RE_KV_EQUALS, RE_KV_COLON, short_track_header,
    unrecognized_track_header,
    _TRACK_HDR_PATTERNS, VOLUME_MAX, _parse_bar_value_list, _si, _parse_kv_body,
    _convert_pan_to_0_127, _pan_0_127_to_normalized, _convert_volume, _parse_instrument_body,
    _parse_mixer_body, _notation_body_lines, _extract_named_blocks, _extract_box_blocks,
    RE_ST_VERSION, RE_PICKUP, LANGUAGE_VERSION, parse_pickup, format_pickup, instrument_blocks, parse_bpm,
    RE_KEY_LIST_HDR, RE_TITLE, RE_COMPOSER, RE_LYRICIST, parse_key_list,
    RE_CONVERSION_HDR, conversion_blocks, parse_conversion_body, conversion_body_text,
)


# le scelte di «Un brano in 60 secondi» (core.quicksong): il commento si conserva, per rifare il brano in un altro genere
RE_QUICK = re.compile(r"^// quick: (\{.*\})\s*$")

# Cartella predefinita per il salvataggio dei progetti (analoga a midi/ per la libreria)
DEFAULT_SONGS_DIR = os.path.join(get_app_root(), "songs")
# Progetti d'esempio distribuiti con l'app (Progetto -> Apri esempio...):
# solo da leggere, anche dove la cartella dell'app non e' scrivibile.
EXAMPLES_DIR = os.path.join(get_app_root(), "examples")
# Cartella predefinita in cui l'utente tiene i propri file SoundFont (.sf2):
# punto di partenza dei dialoghi "Scegli SoundFont" (Playback e Gestione
# strumenti), cosi' da non dover navigare da zero ogni volta.
DEFAULT_SOUNDFONTS_DIR = os.path.join(get_app_root(), "soundfonts")


# Dove salvare i progetti/SoundFont quando la cartella accanto all'app non e'
# scrivibile (AppImage, installazione di sistema): vedi pick_writable_dir.
USER_SONGS_DIR = os.path.join(USER_DATA_ROOT, "songs")
USER_SOUNDFONTS_DIR = os.path.join(USER_DATA_ROOT, "soundfonts")


def ensure_songs_dir() -> str:
    return pick_writable_dir(DEFAULT_SONGS_DIR, USER_SONGS_DIR)


def ensure_soundfonts_dir() -> str:
    return pick_writable_dir(DEFAULT_SOUNDFONTS_DIR, USER_SOUNDFONTS_DIR)


# compute_bar_beat_offsets: nella libreria (vedi st_language.timing), riesportata.
from st_language.timing import compute_bar_beat_offsets  # noqa: E402,F401


def _instrument_body_text(instr: InstrumentProfile) -> str:
    return (
        f"program={instr.gm_program} percussione={'si' if instr.is_percussion else 'no'} "
        f"ottava={instr.default_octave} range={instr.range_low}-{instr.range_high} "
        f"poly={'si' if instr.polyphonic else 'no'} voicing={instr.voicing_style}"
        + (f" trasposizione={instr.transposition}" if getattr(instr, "transposition", 0) else "")
    )


def _name_matches_instrument_convention(track_name: str, instrument_name: str) -> bool:
    """Vero se il nome della traccia segue la convenzione '<Strumento>' o
    '<Strumento> <indice>' (es. 'Guitar', 'Guitar 1'), che consente di
    dedurre lo strumento dalla sola intestazione, come nel formato originale."""
    if track_name == instrument_name:
        matches = True
    else:
        matches = re.fullmatch(re.escape(instrument_name) + r" \d+", track_name) is not None
    # ...e solo se l'intestazione corta si rilegge come la stessa traccia
    header = short_track_header(f"{track_name}:", {instrument_name})
    return matches and header is not None and \
        (f"{header[0]} {header[1]}".strip() if header[1] else header[0]) == track_name


def _format_beat(beat: float) -> str:
    return str(int(beat)) if beat == int(beat) else str(beat)


def _find_nam_profile(path: str) -> str:
    """Il profilo NAM indicato dal file; se li' non c'e', lo stesso file
    nelle cartelle dei profili (core.nam_profiles): gli esempi scrivono
    "../profili_nam/...", ma in un'app installata in una cartella non
    scrivibile i profili scaricati finiscono in quella dell'utente."""
    if not path or os.path.exists(path):
        return path
    from .nam_profiles import DEFAULT_NAM_DIR, USER_NAM_DIR
    for folder in (DEFAULT_NAM_DIR, USER_NAM_DIR):
        candidate = os.path.join(folder, os.path.basename(path))
        if os.path.exists(candidate):
            return candidate
    return path


def _parse_effects_body(body: str, base_dir: Optional[str] = None) -> List[Effect]:
    """Catena di effetti di un blocco 'Effetti Nome:'. Tipi sconosciuti
    (file di una versione piu' recente) si saltano; i parametri si
    riportano nei limiti."""
    effects = []
    for kind, rest in RE_EFFECT_ITEM.findall(body):
        kind = kind.lower()
        if kind not in EFFECT_KINDS:
            continue
        params, preset, ir, nam = {}, "", "", ""
        plugin, plugin_params, plugin_state = _parse_plugin_items(rest)
        for key, value in re.findall(r'([\w.]+)=("[^"]*"|[^\s]+)', rest):
            if key in ("ref", "stato") or key.startswith("p."):
                continue
            if key == "preset":
                preset = value.strip('"')
            elif key in ("ir", "nam"):
                # file IR della cassa o profilo NAM: relativo alla cartella del
                # .st, come le clip audio
                path = value.strip('"').replace("/", os.sep)
                if base_dir and path and not os.path.isabs(path):
                    path = os.path.normpath(os.path.join(base_dir, path))
                if key == "ir":
                    ir = path
                else:
                    nam = _find_nam_profile(path)
            else:
                params[key] = value if re.fullmatch(r"[A-Za-z_][\w/]*", value) else value.replace(",", ".")
        enabled = re.search(r"(^|\s)(spento|off)(\s|$)", rest) is None
        effects.append(Effect(kind=kind, params=clamp_params(kind, params), enabled=enabled, preset=preset,
                              ir=ir, nam=nam, plugin=plugin, plugin_params=plugin_params,
                              plugin_state=plugin_state))
    return effects


def _parse_plugin_items(text: str):
    """(ref, parametri, stato) di un plugin da 'ref="..." p.chiave=valore
    stato="..."' (effetto "plugin" o blocco "Plugin Nome:")."""
    ref, params, state = "", {}, ""
    for key, value in re.findall(r'([\w.]+)=("[^"]*"|[^\s]+)', text):
        value = value.strip('"')
        if key == "ref":
            ref = value
        elif key == "stato":
            state = value
        elif key.startswith("p.") and len(key) > 2:
            try:
                params[key[2:]] = float(value.replace(",", "."))
            except ValueError:
                pass
    return ref, params, state


def _plugin_items(ref: str, params: dict, state: str) -> List[str]:
    items = [f'ref="{ref}"']
    items += [f"p.{key}={float(value):g}" for key, value in params.items()]
    if state:
        items.append(f'stato="{state}"')
    return items


def _relative_path(path: str, base_dir: Optional[str]) -> str:
    if base_dir:
        try:
            path = os.path.relpath(os.path.abspath(path), os.path.abspath(base_dir))
        except ValueError:   # Windows: dischi diversi, resta assoluto
            pass
    return path.replace(os.sep, "/")


def _effects_body_lines(effects: List[Effect], base_dir: Optional[str] = None) -> List[str]:
    lines = []
    for effect in effects:
        params = clamp_params(effect.kind, effect.params)
        kinds = {param.key: param for param in EFFECT_KINDS[effect.kind]["params"]}
        # Il delay libero (in ms) non scrive la suddivisione: i progetti di
        # prima del delay a tempo restano identici.
        items = [f"{key}={choice_key(kinds[key], value)}" if kinds[key].choices else f"{key}={value:g}"
                 for key, value in params.items()
                 if not (key == "suddivisione" and value == kinds[key].default)]
        if effect.preset:
            items.append(f'preset="{effect.preset}"')
        if effect.nam:
            items.append(f'nam="{_relative_path(effect.nam, base_dir)}"')
        if effect.ir:
            items.append(f'ir="{_relative_path(effect.ir, base_dir)}"')
        if effect.kind == "plugin" and effect.plugin:
            items += _plugin_items(effect.plugin, effect.plugin_params, effect.plugin_state)
        if not effect.enabled:
            items.append("spento")
        lines.append(f"  {effect.kind}: " + " ".join(items))
    return lines


def register_embedded_instruments(text: str) -> List[str]:
    """Registra automaticamente (se non gia' disponibili) gli strumenti
    personalizzati definiti nel testo del progetto. Ritorna i nomi
    effettivamente registrati ora (per un eventuale messaggio all'utente)."""
    return _prepare_embedded_instruments(text)


def _prepare_embedded_instruments(text: str) -> List[str]:
    newly_registered = []
    for name, body in instrument_blocks(text.splitlines()):
        if ensure_instrument_available(_parse_instrument_body(name, body)):
            newly_registered.append(name)
    return newly_registered


# Chiavi delle clip audio aggiunte da SoundText dopo trim= e gain= (le
# regex di quelle stanno in st_language.stfile): dissolvenze 'fade=entrata,
# uscita' in secondi, loro forma 'fade_shape=equal' e 'mute'. Scritte solo
# se diverse dal valore di base; una versione vecchia le ignora.
RE_AUDIO_FADE = re.compile(r'\bfade\s*=\s*(\d+(?:\.\d+)?)\s*,\s*(\d+(?:\.\d+)?)')
RE_AUDIO_FADE_SHAPE = re.compile(r'\bfade_shape\s*=\s*(\w+)')
RE_AUDIO_MUTE = re.compile(r'(?<![\w=])mute(?![\w=])')
# Time-stretch 'stretch=1.05' e tempo da seguire 'bpm=96' (vedi
# AudioClip.stretch e source_bpm).
RE_AUDIO_STRETCH = re.compile(r'\bstretch\s*=\s*(\d+(?:\.\d+)?)')
RE_AUDIO_BPM = re.compile(r'\bbpm\s*=\s*(\d+(?:\.\d+)?)')
# Elaborazioni della clip (dalla 1.10): 'transpose=-0.3' in semitoni,
# 'reverse', 'invert' e 'channel=left' (vedi AudioClip.transpose ...).
RE_AUDIO_TRANSPOSE = re.compile(r'\btranspose\s*=\s*(-?\d+(?:\.\d+)?)')
RE_AUDIO_REVERSE = re.compile(r'(?<![\w=])reverse(?![\w=])')
RE_AUDIO_INVERT = re.compile(r'(?<![\w=])invert(?![\w=])')
RE_AUDIO_CHANNEL = re.compile(r'\bchannel\s*=\s*(\w+)')
# Ripeti in loop: 'loop=8', la lunghezza in beat della ripetizione.
RE_AUDIO_LOOP = re.compile(r'\bloop\s*=\s*(\d+(?:\.\d+)?)')
# Correzione dell'intonazione: 'pitch_correct=60' (forza in %).
RE_AUDIO_PITCH_CORRECT = re.compile(r'\bpitch_correct\s*=\s*(\d+)')
# Curva del volume: 'gain_points=0:0,2.5:-6' (secondi:dB).
RE_AUDIO_GAIN_POINTS = re.compile(r'\bgain_points\s*=\s*((?:\d+(?:\.\d+)?:-?\d+(?:\.\d+)?,?)+)')
# Riprese multiple (core.audio_takes): sulla riga principale quale e' attiva
# ('take=N', da 1), poi una riga per ripresa:
#   take "Ripresa 2" file="Voce ripresa 2.wav" delta=0.013
# Una versione vecchia legge la riga principale (la ripresa attiva) e
# ignora le altre.
RE_AUDIO_ACTIVE_TAKE = re.compile(r'(?<![\w"])take\s*=\s*(\d+)')
RE_AUDIO_TAKE = re.compile(r'(?<![\w=])take\s+"([^"]*)"\s+file\s*=\s*"([^"]*)"\s+delta\s*=\s*(-?\d+(?:\.\d+)?)')
_RE_QUOTED = re.compile(r'"[^"]*"')
# Traccia congelata in audio (core.freeze), nel suo blocco Mixer:
# 'congelata: "Nome della traccia audio"'. Una versione vecchia la ignora e
# trova la traccia silenziata: suona la versione congelata, come qui.
RE_MIXER_FROZEN = re.compile(r'\bcongelata\s*[:=]\s*"([^"]*)"')


def _parse_audio_clip_body(name: str, start_beat: float, body: str,
                           base_dir: Optional[str]) -> Optional[AudioClip]:
    m = RE_AUDIO_FILE.search(body)
    if not m or not m.group(1).strip():
        return None
    clip = AudioClip(name=name, file=_clip_file_path(m.group(1), base_dir), start_beat=start_beat)
    t = RE_AUDIO_TRIM.search(body)
    if t:
        clip.trim_start, clip.trim_end = float(t.group(1)), float(t.group(2))
    g = RE_AUDIO_GAIN.search(body)
    if g:
        clip.gain_db = float(g.group(1))
    takes = [AudioTake(take_name, _clip_file_path(take_file, base_dir), float(delta))
             for take_name, take_file, delta in RE_AUDIO_TAKE.findall(body)]
    body = RE_AUDIO_TAKE.sub("", body)
    rest = _RE_QUOTED.sub('""', body)   # un percorso o un nome con "fade=" o "mute" non conta
    f = RE_AUDIO_FADE.search(rest)
    if f:
        clip.fade_in, clip.fade_out = float(f.group(1)), float(f.group(2))
    shape = RE_AUDIO_FADE_SHAPE.search(rest)
    if shape and shape.group(1) in FADE_SHAPES:
        clip.fade_shape = shape.group(1)
    clip.muted = RE_AUDIO_MUTE.search(rest) is not None
    st = RE_AUDIO_STRETCH.search(rest)
    if st and float(st.group(1)) > 0:
        clip.stretch = float(st.group(1))
    bpm = RE_AUDIO_BPM.search(rest)
    if bpm:
        clip.source_bpm = float(bpm.group(1))
    transpose = RE_AUDIO_TRANSPOSE.search(rest)
    if transpose:
        clip.transpose = max(-24.0, min(24.0, float(transpose.group(1))))
    clip.reverse = RE_AUDIO_REVERSE.search(rest) is not None
    clip.invert = RE_AUDIO_INVERT.search(rest) is not None
    ch = RE_AUDIO_CHANNEL.search(rest)
    if ch and ch.group(1) in CLIP_CHANNELS:
        clip.channel = ch.group(1)
    lp = RE_AUDIO_LOOP.search(rest)
    if lp:
        clip.loop_length = float(lp.group(1))
    pc = RE_AUDIO_PITCH_CORRECT.search(rest)
    if pc:
        clip.pitch_correct = max(0, min(100, int(pc.group(1))))
    gp = RE_AUDIO_GAIN_POINTS.search(rest)
    if gp:
        points = [tuple(float(v) for v in item.split(":")) for item in gp.group(1).split(",") if item]
        clip.gain_points = sorted(points)
    if len(takes) > 1:
        active = RE_AUDIO_ACTIVE_TAKE.search(rest)
        index = int(active.group(1)) - 1 if active else 0
        clip.takes, clip.active_take = takes, max(0, min(len(takes) - 1, index))
    return clip


def _clip_file_path(path: str, base_dir: Optional[str]) -> str:
    path = path.strip().replace("/", os.sep)
    if base_dir and not os.path.isabs(path):
        path = os.path.normpath(os.path.join(base_dir, path))
    return path


def _relative_clip_path(path: str, base_dir: Optional[str]) -> str:
    if base_dir:
        try:
            path = os.path.relpath(os.path.abspath(path), os.path.abspath(base_dir))
        except ValueError:   # Windows: dischi diversi, resta assoluto
            pass
    return path.replace(os.sep, "/")


# La versione del linguaggio che un file usa davvero: la 2.9 ha portato solo
# i BPM decimali nella riga Tempo:, quindi un brano a tempi interi si
# dichiara 2.8 e resta leggibile, senza avvisi, dalle versioni precedenti.
_DECIMAL_TEMPO_VERSION = (2, 9)
_BASE_FILE_VERSION = (2, 8)
# Il blocco "Conversione Nome:" (traccia di note nata da una traccia audio)
# c'e' dalla 2.10: solo i file che ne hanno uno lo dichiarano.
_CONVERSION_VERSION = (2, 10)
# Dalla 2.12 quello che un pattern scrive finisce con lui: un file con pattern
# dichiara sempre la 2.12, altrimenti alla riapertura verrebbe riscritto come
# un file vecchio (upgrade_song_text) e il suono cambierebbe. Senza pattern le
# due regole si leggono uguali; dichiara la 2.12 solo chi scrive arpeggi, che
# fuori dai pattern ci sono dalla 2.12.
_RE_ARPEGGIO = re.compile(r"(?:^|\s)arp=|\.arpeggio\b", re.IGNORECASE)


def linked_conversion(project: Project, track) -> Optional[dict]:
    """Le scelte della conversione da cui e' nata la traccia di note, se la
    traccia audio da cui viene c'e' ancora; altrimenti None."""
    conversion = getattr(track, "conversion", None)
    if not conversion or track.is_audio:
        return None
    source = project.find_track(conversion.get("from"))
    return conversion if source is not None and source.is_audio else None


def _uses_arpeggio(project: Project) -> bool:
    return any(_RE_ARPEGGIO.search(text) for track in project.tracks
               for text in [track.text] + [clip.text for clip in track.clips])


# 2.13: il simbolo ♯ e le abbreviazioni delle percussioni
_SYMBOLS_VERSION = (2, 13)


def _uses_2_13(project: Project) -> bool:
    """Se un testo del brano usa '♯' o le abbreviazioni delle percussioni
    (st_language.language_version): i lettori della 2.12 non li conoscono."""
    from st_language import language_version
    texts = [" ".join(p.tokens) for p in project.patterns.values()]
    for track in project.tracks:
        texts.append(track.text)
        texts.extend(clip.text for clip in track.clips)
    keys = [project.key] + [key for _bar, key in getattr(project, "key_changes", [])] if project.key else []
    return any(language_version(text) for text in texts) or any("♯" in str(key) for key in keys)


def _file_language_version(project: Project) -> tuple:
    if _uses_2_13(project):
        return _SYMBOLS_VERSION
    if project.patterns or _uses_arpeggio(project):
        return PATTERN_SCOPE_VERSION
    if any(linked_conversion(project, t) for t in project.tracks):
        return _CONVERSION_VERSION
    tempos = [project.tempo_bpm] + [v for _b, v in project.tempo_changes]
    if any(isinstance(v, float) and not float(v).is_integer() for v in tempos):
        return _DECIMAL_TEMPO_VERSION
    return _BASE_FILE_VERSION


def _audio_clip_body_text(clip: AudioClip, base_dir: Optional[str]) -> str:
    parts = [f'file="{_relative_clip_path(clip.file, base_dir)}"']
    if clip.trim_start or clip.trim_end:
        parts.append(f"trim={round(clip.trim_start, 4):g},{round(clip.trim_end, 4):g}")
    if clip.gain_db:
        parts.append(f"gain={round(clip.gain_db, 2):g}")
    if clip.fade_in or clip.fade_out:
        parts.append(f"fade={round(clip.fade_in, 4):g},{round(clip.fade_out, 4):g}")
    if clip.fade_shape != "linear":
        parts.append(f"fade_shape={clip.fade_shape}")
    if clip.muted:
        parts.append("mute")
    if abs(clip.stretch - 1.0) > 1e-6:
        parts.append(f"stretch={round(clip.stretch, 6):g}")
    if clip.source_bpm:
        parts.append(f"bpm={round(clip.source_bpm, 3):g}")
    if abs(clip.transpose) > 1e-6:
        parts.append(f"transpose={round(clip.transpose, 3):g}")
    if clip.reverse:
        parts.append("reverse")
    if clip.invert:
        parts.append("invert")
    if clip.channel != "stereo":
        parts.append(f"channel={clip.channel}")
    if clip.loop_length > 0:
        parts.append(f"loop={round(clip.loop_length, 4):g}")
    if clip.pitch_correct:
        parts.append(f"pitch_correct={clip.pitch_correct}")
    if clip.gain_points:
        parts.append("gain_points=" + ",".join(f"{round(t, 4):g}:{round(db, 2):g}" for t, db in clip.gain_points))
    if len(clip.takes) > 1:
        parts.append(f"take={clip.active_take + 1}")
    lines = [" ".join(parts)]
    if len(clip.takes) > 1:
        for take in clip.takes:
            name = take.name.replace('"', "'")
            lines.append(f'take "{name}" file="{_relative_clip_path(take.file, base_dir)}" '
                         f'delta={round(take.delta, 6):g}')
    return "\n  ".join(lines)


def parse_project_text(text: str, project_name: str = "Progetto", base_dir: Optional[str] = None) -> Project:
    """base_dir e' la cartella del file .st: i percorsi (relativi) dei file
    delle clip audio vengono risolti rispetto a essa."""
    return _SongReader(text, project_name, base_dir).read()


# I tempi che un brano puo' avere: sotto i 3,6 BPM un file MIDI non sa scriverli (0 fermerebbe i calcoli dei
# secondi), 999 e' il massimo di tempo= nelle tracce.
MIN_SONG_BPM, MAX_SONG_BPM = 4, 999


def _line_problem(rx, m) -> str:
    """Perche' una riga Tempo: o Levare: non si puo' usare, "" se va bene."""
    if rx is RE_PICKUP:
        try:
            parse_pickup(m.group(1))
        except ValueError as e:             # "Levare: 1/0": il brano si apre senza levare
            return tr("saltata: {message}", message=e)
        return ""
    if rx is RE_TEMPO:
        values = [parse_bpm(m.group(1))]
    elif rx is RE_TEMPO_LIST_HDR:
        values = [bpm for _bar, bpm in _parse_bar_value_list(m.group(1), is_metrica=False)]
    else:
        return ""
    wrong = [bpm for bpm in values if not MIN_SONG_BPM <= bpm <= MAX_SONG_BPM]
    if not wrong:
        return ""
    return tr("saltata: il tempo {bpm} BPM non è possibile, va da {low} a {high}", bpm=f"{wrong[0]:g}",
              low=MIN_SONG_BPM, high=MAX_SONG_BPM)


def _set_tempo_list(project: Project, m) -> None:
    project.tempo_changes = _parse_bar_value_list(m.group(1), is_metrica=False)
    bar1 = next((v for b, v in project.tempo_changes if b == 1), None)
    project.tempo_bpm = bar1 if bar1 is not None else project.tempo_changes[0][1]


def _set_metrica_list(project: Project, m) -> None:
    project.metrica_changes = _parse_bar_value_list(m.group(1), is_metrica=True)
    bar1 = next((v for b, v in project.metrica_changes if b == 1), None)
    project.time_sig = bar1 if bar1 is not None else project.metrica_changes[0][1]


def _set_key_list(project: Project, m) -> None:
    project.key_changes = parse_key_list(m.group(1))
    first = next((k for b, k in project.key_changes if b == 1), None)
    project.key = first if first is not None else project.key_changes[0][1]


def _set_room(project: Project, m) -> None:
    room = m.group(1).lower()
    project.reverb_room = room if room in REVERB_ROOMS else DEFAULT_REVERB_ROOM


# Le righe di intestazione del brano (una riga, un valore), nell'ordine in cui
# si provano: chiudono il blocco aperto e impostano il progetto.
_SONG_LINES = (
    (RE_PICKUP, lambda project, m: setattr(project, "pickup", parse_pickup(m.group(1)))),
    (RE_TEMPO_LIST_HDR, _set_tempo_list),
    (RE_TEMPO, lambda project, m: setattr(project, "tempo_bpm", parse_bpm(m.group(1)))),  # 96, o 101.4 dalla 2.9
    (RE_METRICA_LIST_HDR, _set_metrica_list),
    (RE_METRICA, lambda project, m: setattr(project, "time_sig", m.group(1))),
    (RE_MASTER, lambda project, m: setattr(project, "master_volume", _convert_volume(m.group(1)))),
    (RE_KEY_LIST_HDR, _set_key_list),
    (RE_KEY, lambda project, m: setattr(project, "key", m.group(1).strip())),
    (RE_TITLE, lambda project, m: setattr(project, "title", m.group(1).strip())),
    (RE_COMPOSER, lambda project, m: setattr(project, "composer", m.group(1).strip())),
    (RE_LYRICIST, lambda project, m: setattr(project, "lyricist", m.group(1).strip())),
    (RE_AMBIENTE, _set_room),
    (RE_QUICK, lambda project, m: setattr(project, "quick", m.group(1))),
)

# Le intestazioni di blocco che non sono tracce: il modo in cui si leggono le
# righe che seguono e se il nome del blocco conta.
_BLOCK_HEADERS = (
    (RE_PATTERN_HDR, "pattern", True),
    (RE_INSTRUMENT_HDR, "instrument", True),
    (RE_MIXER_HDR, "mixer", True),
    # gia' letti nella pre-scansione (_read_side_blocks)
    (RE_EFFECTS_HDR, "effects", True),
    (RE_MASTER_CHAIN_HDR, "effects", True),
    (RE_SYNTH_HDR, "effects", True),
    # letto a parte, vedi _read_conversions
    (RE_CONVERSION_HDR, "effects", True),
    # Box e clip audio: il contenuto e' raccolto a parte (_attach_boxes); qui
    # basta saltare il blocco senza farlo confluire nel corpo di quello prima.
    (RE_BOX_HDR, "box", False),
    (RE_AUDIO_HDR, "box", False),
)

# Di che blocco sono i commenti scritti sopra ogni intestazione (vedi Project.comments)
_COMMENT_KINDS = {
    RE_PATTERN_HDR: "pattern", RE_INSTRUMENT_HDR: "instrument", RE_MIXER_HDR: "mixer", RE_EFFECTS_HDR: "fx",
    RE_MASTER_CHAIN_HDR: "master", RE_SYNTH_HDR: "synth", RE_CONVERSION_HDR: "conversion", RE_BOX_HDR: "box", RE_AUDIO_HDR: "audio",
}

_MIXER_FIELDS = ("volume", "pan", "mute", "solo", "reverb", "chorus")


# nomi di strumento che i brani rapidi hanno scritto da soli nell'intestazione corta ("Polysynth:") e che la libreria riconosce solo
# in "Traccia X [Polysynth]:": riaperto in una sessione nuova, il brano perdeva la traccia coi suoi box
_OLD_SHORT_NAMES = ("Polysynth",)


class _SongReader:
    """La lettura di un brano .st (vedi parse_project_text), in passi:

    1. gli strumenti personalizzati incorporati nel file si registrano
       subito, cosi' sono disponibili quando si incontrano le tracce che li
       usano, indipendentemente dall'ordine dei blocchi;
    2. i blocchi Mixer/Effetti/Synth/Master si leggono in una pre-scansione;
    3. le righe del file, una alla volta (read): intestazioni del brano,
       intestazioni di blocco e corpi di tracce e pattern;
    4. i box e le clip audio vanno alle loro tracce (_attach_boxes)."""

    def __init__(self, text: str, project_name: str, base_dir: Optional[str]):
        # Un file di prima della 2.12 riscritto per la regola nuova dei pattern:
        # suona come prima (questo lettore non passa da st_language.read_song).
        upgraded = upgrade_song_text(text)
        self.added_lines = upgraded.count("\n") - text.count("\n")   # la riga ST: di un file che non l'aveva
        self.declared = next((m for m in map(RE_ST_VERSION.match, map(str.strip, text.splitlines())) if m), None)
        self.text = upgraded
        self.base_dir = base_dir
        self.lines = upgraded.splitlines()
        _prepare_embedded_instruments(upgraded)
        self.project = Project(name=project_name)
        self._read_side_blocks()
        self._read_instruments()
        # il blocco aperto
        self.mode = None            # None | "pattern" | "instrument" | "mixer" | "effects" | "box" | "track" | "unrecognized"
        self.unrecognized_line = 0  # la riga di un "Nome:" che non e' uno strumento noto
        self.recognized = self.declared is not None or not text.strip()     # c'e' almeno una riga di un brano?
        self.box_headers = []       # (riga, traccia, testo) dei box e delle clip audio
        self.current_name = None
        self.current_instrument = None
        self.buffer = []
        self.block_line = 0         # la riga dell'intestazione del blocco aperto
        self.block_lines = []       # (riga, testo) di tutto il blocco aperto, intestazione compresa
        self.track_names = set()    # le tracce gia' lette
        self.mixer_lines = []       # (riga, traccia) dei blocchi Mixer
        self.pending = []           # i commenti letti fuori da un blocco, in attesa di sapere che cosa segue
        self.comment_key = None     # il blocco aperto, se i commenti nel suo corpo vanno messi da parte

    def _read_side_blocks(self) -> None:
        """I blocchi 'Mixer <Traccia>:' (volume/pan/mute/solo per traccia),
        gli effetti, gli strumenti plugin e la catena del master."""
        lines, base_dir = self.lines, self.base_dir
        self.mixer = {}
        for name, body in _extract_named_blocks(lines, RE_MIXER_HDR):
            self.mixer[name] = _parse_mixer_body(body)
        for name, body in _extract_named_blocks(lines, RE_MIXER_HDR):
            frozen = RE_MIXER_FROZEN.search(body)
            if frozen:
                self.mixer[name]["frozen"] = frozen.group(1)
        self.effects = {name: _parse_effects_body(body, base_dir)
                        for name, body in _extract_named_blocks(lines, RE_EFFECTS_HDR)}
        self.synths = {name: _parse_plugin_items(body)
                       for name, body in _extract_named_blocks(lines, RE_SYNTH_HDR)}
        self.project.master_effects = [effect for _name, body in _extract_named_blocks(lines, RE_MASTER_CHAIN_HDR)
                                       for effect in _parse_effects_body(body, base_dir)]

    def _read_instruments(self) -> None:
        project = self.project
        # Gli strumenti definiti nel file valgono per le tracce di questo brano,
        # anche se in locale c'e' gia' uno strumento con lo stesso nome definito
        # diversamente (per esempio da un altro brano aperto prima).
        project.instruments = {name: _parse_instrument_body(name, body)
                               for name, body in instrument_blocks(self.lines)}
        # I brani salvati prima della 2.11 di st-language incorporano anche gli
        # strumenti che allora finivano nel pianoforte (o nel fagotto): per i nomi
        # che l'utente ha gia' fatto correggere (vedi offer_instrument_fixes nella
        # finestra principale) vale il profilo nuovo anche qui.
        accepted = get_accepted_instrument_fixes()
        for name, profile in list(project.instruments.items()):
            fresh = legacy_instrument_fix(profile) if name in accepted else None
            if fresh is not None:
                project.instruments[name] = fresh

    # ------------------------------------------------------------ righe

    def read(self) -> Project:
        for line_number, raw_line in enumerate(self.lines, start=1):
            self._read_line(raw_line.strip(), line_number)
        self._close_block()
        self._keep_comments("end")
        self._attach_boxes()
        self._warn_missing_mixer_tracks()
        _read_conversions(self.project, self.lines)
        self.project.file_recognized = self.recognized
        self.project.skipped_lines.sort()
        self.project.file_warnings.sort(key=lambda warning: warning[0])
        return self.project

    def _skip_line(self, line: str, line_number: int) -> None:
        """Una riga che non entra nel progetto (vedi Project.skipped_lines)."""
        if not line.startswith("//"):
            self.project.skipped_lines.append((line_number - self.added_lines, line))

    def _keep_comments(self, kind: str, name: str = "") -> None:
        """I commenti in attesa sono di questo blocco."""
        if self.pending:
            self.project.comments.setdefault((kind, name), []).extend(self.pending)
            self.pending = []

    def _read_line(self, line: str, line_number: int) -> None:
        if line == "":
            self._close_block()
            if self.pending and self.pending[-1]:       # la riga vuota fra due commenti, una sola
                self.pending.append("")
            return
        if RE_ST_VERSION.match(line):
            self._close_block()
            self._keep_comments("head")
            # quella scritta nel file, come st_language.read_song: non la 2.12 della conversione
            declared = self.declared
            self.project.st_version = (int(declared.group(1)), int(declared.group(2))) if declared else None
            return
        for rx, apply in _SONG_LINES:
            m = rx.match(line)
            if m:
                self._close_block()
                self._keep_comments("head")
                self.recognized = True
                problem = _line_problem(rx, m)
                if problem:                     # il brano tiene il tempo che ha (120 se non ce n'e' un altro)
                    self._skip_line(line, line_number)
                    self.project.file_warnings.append((line_number - self.added_lines, problem))
                    return
                apply(self.project, m)
                return
        for rx, mode, named in _BLOCK_HEADERS:
            m = rx.match(line)
            if m:
                self._open_block(mode, m.group(1) if named else None, line=line, line_number=line_number)
                if mode == "mixer":
                    self.mixer_lines.append((line_number, m.group(1).strip()))
                key = (_COMMENT_KINDS[rx], m.group(1).strip() if rx is not RE_MASTER_CHAIN_HDR else "")
                self._keep_comments(*key)
                # il testo di un box lo tiene chi lo legge; negli altri blocchi un commento va sopra l'intestazione
                self.comment_key = key if key[0] != "box" else None
                self.recognized = True
                if mode == "box":
                    self.box_headers.append((line_number, m.group(1).strip(), line))
                return
        if self._read_track_header(line, line_number):
            self._keep_comments("track", self.current_name)
            self.recognized = True
            return
        # Una riga "Nome:" che non e' uno strumento noto, solo dove comincia
        # un blocco: dentro un corpo resta li', e la segnala l'errore di grammatica.
        unknown = None if self.mode else unrecognized_track_header(line, list_instrument_names())
        if unknown:
            self.current_name, self.mode = unknown, "unrecognized"
            self.unrecognized_line = line_number - self.added_lines
            self._skip_line(line, line_number)
            return
        if line.startswith("//"):
            if self.comment_key:
                self.project.comments.setdefault(self.comment_key, []).append(line)
                return
            if self.mode in (None, "unrecognized"):
                self.pending.append(line)
                return
        # riga di corpo (token della traccia/pattern corrente, o parametri
        # strumento/mixer); fuori da un blocco le righe non riconosciute si
        # saltano (commenti liberi / righe descrittive del documento, ma anche
        # le note dopo una riga vuota) e si tiene nota di quali
        if self.mode:
            self.buffer.append(line)
            self.block_lines.append((line_number, line))
        if self.mode in (None, "unrecognized"):
            self._skip_line(line, line_number)

    def _read_track_header(self, line: str, line_number: int) -> bool:
        m = RE_TRACK_HDR_EXPLICIT.match(line)
        if m:
            instrument = m.group(2)
            if instrument != AUDIO_INSTRUMENT_NAME:
                self._register_instrument(instrument, line_number)
            self._open_block("track", m.group(1).strip(), instrument, line, line_number)
            return True
        header = short_track_header(line, [*list_instrument_names(), *_OLD_SHORT_NAMES])
        if header:
            self._close_block()
            instrument, idx = header
            # Dalla 2.12.2 l'intestazione corta vale anche per i nomi General
            # MIDI e gli alias scritti per intero ("Flute:", "Flauto:"): lo
            # strumento si registra come con "Traccia X [Flute]:".
            self._register_instrument(instrument, line_number)
            self._open_block("track", f"{instrument} {idx}".strip() if idx else instrument, instrument, line, line_number)
            return True
        return False

    def _register_instrument(self, name: str, line_number: int) -> None:
        """Lo strumento di una traccia che non e' fra quelli noti ne' fra
        quelli del file. Si registra solo uno strumento che la libreria
        riconosce: uno sconosciuto suona come pianoforte per questa sessione,
        senza finire in instruments.json, cosi' l'avviso torna a ogni apertura."""
        if name in list_instrument_names() or name in self.project.instruments:
            return
        profile = resolve_instrument_type(name, name)
        if profile.resolved:
            ensure_instrument_available(profile)
        else:
            register_unresolved_instrument(profile)
            self.project.file_warnings.append((line_number - self.added_lines, unknown_instrument_message(name)))

    # ------------------------------------------------------------ blocchi

    def _open_block(self, mode: str, name: Optional[str], instrument: Optional[str] = None, line: str = "",
                    line_number: int = 0) -> None:
        self._close_block()
        self.mode, self.current_name, self.current_instrument = mode, name, instrument
        self.block_line, self.block_lines = line_number, [(line_number, line)]

    def _close_block(self) -> None:
        mode, name = self.mode, self.current_name
        self.comment_key = None
        if not mode:
            return
        # Le righe del testo di una traccia restano righe: un commento '//'
        # arriva fino a fine riga, unite con uno spazio si mangerebbe il resto.
        body = ("\n" if mode in ("track", "pattern") else " ").join(self.buffer).strip()
        if mode in ("track", "pattern"):
            body = upgrade_midi_refs(body)      # &Nome delle versioni prima della 2.6
        if mode == "unrecognized" and body:
            # "Pianoo:" con un corpo sotto: non e' una traccia, lo si dice
            self.project.file_warnings.append((self.unrecognized_line, unrecognized_header_message(name)))
        elif mode == "pattern" and name:
            try:
                self.project.add_pattern(name, body)
            except NotationError as e:
                # una parentesi non chiusa: il brano si apre lo stesso, e il pattern resta fra le righe saltate (chi lo
                # richiama da' errore, e Salva chiede conferma prima di perderlo)
                for number, line in self.block_lines:
                    self._skip_line(line, number)
                self.project.file_warnings.append((self.block_line - self.added_lines, tr(
                    "il pattern %{name} non si legge e si ignora: {message}", name=name, message=" ".join(str(e).split()))))
        elif mode == "track" and name:
            self._add_track(name, self.current_instrument, body)
        # gli altri blocchi sono gia' stati letti nella pre-scansione
        self.mode, self.current_name, self.current_instrument, self.buffer = None, None, None, []

    def _add_track(self, name: str, instrument: str, body: str) -> None:
        project = self.project
        if name in self.track_names:        # mixer, effetti e box trovano la traccia per nome
            project.file_warnings.append((self.block_line - self.added_lines, tr(
                "c'è già una traccia «{name}»: suonano tutte e due, ma conviene darle un altro nome", name=name)))
        self.track_names.add(name)
        if instrument == AUDIO_INSTRUMENT_NAME:
            track = project.add_audio_track(name)
            m_in, m_ch = RE_AUDIO_INPUT.search(body), RE_AUDIO_CHANNELS.search(body)
            track.input_profile = m_in.group(1) if m_in else ""
            track.input_channels = m_ch.group(1) if m_ch else ""
        else:
            track = project.add_track(name, instrument, body)
        if name in self.mixer:
            overrides = self.mixer[name]
            for field in _MIXER_FIELDS:
                if field in overrides:
                    setattr(track, field, overrides[field])
            track.frozen = overrides.get("frozen", "")
        if name in self.effects:
            track.effects = self.effects[name]
        if name in self.synths and self.synths[name][0]:
            track.synth, track.synth_params, track.synth_state = self.synths[name]

    def _warn_missing_mixer_tracks(self) -> None:
        for line_number, name in self.mixer_lines:
            if self.project.find_track(name) is None:
                self.project.file_warnings.append((line_number - self.added_lines, tr(
                    "il mixer è della traccia «{name}», che nel brano non c'è: si ignora", name=name)))

    def _attach_boxes(self) -> None:
        """Assegna alle rispettive tracce i box della vista Struttura brano
        (indipendenti dall'ordine nel file) e ricalcola il testo derivato di
        ogni traccia che ne ha (vedi core.arrangement.flatten_clips_to_text -
        nessun'altra parte della pipeline va toccata, legge semplicemente
        Track.text come sempre)."""
        project, lines = self.project, self.lines
        for line_number, track_name, line in self.box_headers:
            if project.find_track(track_name) is None:      # il box di una traccia che non c'e' si perde
                self._skip_line(line, line_number)
        for track_name, box_name, start_beat, body in _extract_box_blocks(lines):
            track = project.find_track(track_name)
            if track is not None and not track.is_audio:
                track.clips.append(Clip(name=box_name, text=upgrade_midi_refs(body), start_beat=start_beat))
        for track_name, clip_name, start_beat, body in _extract_box_blocks(lines, RE_AUDIO_HDR):
            track = project.find_track(track_name)
            if track is None:
                continue
            clip = _parse_audio_clip_body(clip_name, start_beat, body, self.base_dir)
            if track.is_audio and clip is not None:
                track.audio_clips.append(clip)
        for t in project.tracks:
            if t.clips:
                t.text = flatten_clips_to_text(t.clips, project.patterns, t.instrument.default_octave,
                                               meter=project.meter())


def _read_conversions(project: Project, lines) -> None:
    """I blocchi "Conversione Nome:" (2.10) sulle tracce di note. Come in
    st_language.song: si ignorano quelli di una traccia che non c'e' o e'
    audio, quelli il cui da= non e' una traccia audio e i doppioni (gli
    avvisi li da' "st-language check"); un valore non valido vale il
    predefinito."""
    for name, body, _line in conversion_blocks(lines):
        track = project.find_track(name)
        if track is None or track.is_audio or track.conversion is not None:
            continue
        conversion, _problems = parse_conversion_body(body)
        source = project.find_track(conversion["from"])
        if source is not None and source.is_audio:
            track.conversion = conversion


def project_to_text(project: Project, base_dir: Optional[str] = None) -> str:
    """base_dir e' la cartella in cui verra' salvato il file: i percorsi
    dei file delle clip audio vi vengono scritti relativi (vedi
    core.audio_tracks)."""
    if project.tempo_changes:
        tempo_line = "Tempo: " + ", ".join(f"{b}: {v}" for b, v in project.tempo_changes)
    else:
        tempo_line = f"Tempo: {project.tempo_bpm} BPM"
    if project.metrica_changes:
        metrica_line = "Metrica: " + ", ".join(f"{b}: {v}" for b, v in project.metrica_changes)
    else:
        metrica_line = f"Metrica: {project.time_sig}"
    comments = {key: list(value) for key, value in project.comments.items()}

    def comment(kind: str, name: str = "") -> list:
        """I commenti sopra un blocco, una volta sola."""
        return comments.pop((kind, name), [])

    def adopt(kind: str, tracks: list) -> list:
        """'tracks' sono le tracce con un blocco di questo tipo: la prima prende anche i commenti di quelle che non lo
        scrivono (un titolo come "// --- mixer" sopra il mixer di una traccia coi valori di partenza)."""
        names = {t.name for t in tracks}
        left = [key for key in comments if key[0] == kind and key[1] not in names]
        if tracks and left:
            first = (kind, tracks[0].name)
            comments[first] = [line for key in left for line in comments.pop(key)] + comments.get(first, [])
        return tracks

    # la versione del linguaggio in cima (i lettori piu' vecchi la ignorano)
    lines = comment("head") + ["ST: %d.%d" % _file_language_version(project)]
    if project.quick:
        lines.append("// quick: " + project.quick)
    for label, value in (("Titolo", project.title), ("Autore", project.composer), ("Parole", project.lyricist)):
        if value:
            lines.append(f"{label}: {value}")
    lines += [tempo_line, metrica_line]
    if project.pickup:
        lines.append(f"Levare: {format_pickup(project.pickup)}")
    if project.master_volume != 100:
        lines.append(f"Master: {project.master_volume}")
    if project.key_changes:
        # la tonalita' della battuta 1 e' quella del campo Tonalita' (project.key)
        changes = [(b, project.key if b == 1 and project.key else k) for b, k in project.key_changes]
        lines.append("Tonalita: " + ", ".join(f"{b}: {k}" for b, k in changes))
    elif project.key:
        lines.append(f"Tonalita: {project.key}")
    if project.reverb_room != DEFAULT_REVERB_ROOM:
        lines.append(f"Ambiente: {project.reverb_room}")
    lines.append("")

    # Strumenti personalizzati usati dal progetto: vengono incorporati nel file
    # cosi' che aprendolo altrove (o dopo aver ripulito la configurazione
    # locale) vengano registrati automaticamente invece di far perdere le tracce.
    # Prima quelli definiti nel brano stesso (Project.instruments), poi i
    # personalizzati locali usati dalle tracce e non ancora definiti.
    seen = dict(project.instruments)
    for t in project.tracks:
        # uno strumento sconosciuto (resolved falso) non si incorpora: resterebbe
        # un pianoforte definito nel file, e l'avviso non tornerebbe piu'
        if not t.is_audio and is_custom_instrument(t.instrument_name) and t.instrument_name not in seen \
                and t.instrument.resolved:
            seen[t.instrument_name] = t.instrument
    for name, instr in seen.items():
        lines.extend(comment("instrument", name))
        lines.append(f"Strumento {name}:")
        lines.append("  " + _instrument_body_text(instr))
        lines.append("")

    # Le tracce (nome, strumento e, se non hanno box, il testo) subito dopo
    # gli strumenti personalizzati: chi apre il file le vede in cima, e
    # l'intestazione corta "Lead8basslead:" trova gia' definito lo strumento
    # che nomina. La lettura non dipende dalla posizione dei blocchi.
    for t in project.tracks:
        lines.extend(comment("track", t.name))
        if t.is_audio:
            # Sempre in forma esplicita: "Audio:" da solo non e' un'intestazione
            # di traccia valida (Audio non e' fra gli strumenti).
            lines.append(f"Traccia {t.name} [{AUDIO_INSTRUMENT_NAME}]:")
            settings = []
            if t.input_profile:
                settings.append(f"ingresso={t.input_profile}")
            if t.input_channels:
                settings.append(f"canali={t.input_channels}")
            if settings:
                lines.append("  " + " ".join(settings))
            lines.append("")
            continue
        if _name_matches_instrument_convention(t.name, t.instrument_name):
            lines.append(f"{t.name}:")
        else:
            lines.append(f"Traccia {t.name} [{t.instrument_name}]:")
        # Con dei box il testo della traccia si ricostruisce da quelli alla
        # lettura (sezione 12.4 della specifica): riscriverlo raddoppierebbe
        # il file. Resta l'intestazione, che dice nome e strumento.
        if not t.clips:
            lines.extend(_notation_body_lines(t.text))
        lines.append("")

    # Da quale traccia audio e' nata una traccia di note (2.10): solo se
    # quella traccia audio c'e' ancora, vedi linked_conversion.
    for t in project.tracks:
        conversion = linked_conversion(project, t)
        if conversion:
            lines.extend(comment("conversion", t.name))
            lines.append(f"Conversione {t.name}:")
            lines.append("  " + conversion_body_text(conversion))
            lines.append("")

    for name, pat in project.patterns.items():
        lines.extend(comment("pattern", name))
        lines.append(f"Pattern %{name}:")
        lines.append("  " + " ".join(pat.tokens))
        lines.append("")

    # Mixer non-default per traccia: persiste volume/pan/mute/solo (altrimenti
    # andrebbero perduti ad ogni salvataggio/ricaricamento). Le tracce con
    # impostazioni tutte di default non generano alcun blocco, per non
    # appesantire inutilmente i file piu' semplici.
    def has_mixer(t) -> bool:
        return (t.volume != 100 or t.pan != 64 or t.mute or t.solo or t.reverb or t.chorus
                or project.find_track(t.frozen) is not None)

    for t in adopt("mixer", [t for t in project.tracks if has_mixer(t)]):
        frozen = t.frozen if project.find_track(t.frozen) is not None else ""
        lines.extend(comment("mixer", t.name))
        lines.append(f"Mixer {t.name}:")
        sends = (f" riverbero: {t.reverb}" if t.reverb else "") + (f" chorus: {t.chorus}" if t.chorus else "")
        sends += f' congelata: "{frozen}"' if frozen else ""
        lines.append(
            f"  volume: {t.volume} pan: {_pan_0_127_to_normalized(t.pan)} "
            f"mute: {'si' if t.mute else 'no'} solo: {'si' if t.solo else 'no'}{sends}"
        )
        lines.append("")

    # Catene di effetti (solo le tracce che ne hanno) e del master.
    for t in adopt("fx", [t for t in project.tracks if t.effects]):
        lines.extend(comment("fx", t.name))
        lines.append(f"Effetti {t.name}:")
        lines.extend(_effects_body_lines(t.effects, base_dir))
        lines.append("")
    for t in adopt("synth", [t for t in project.tracks if t.synth and not t.is_audio]):
        lines.extend(comment("synth", t.name))
        lines.append(f"Plugin {t.name}:")
        lines.append("  " + " ".join(_plugin_items(t.synth, t.synth_params, t.synth_state)))
        lines.append("")
    if project.master_effects:
        lines.extend(comment("master"))
        lines.append("Catena master:")
        lines.extend(_effects_body_lines(project.master_effects, base_dir))
        lines.append("")

    # Box della vista Struttura brano: solo per le tracce che li usano, cosi'
    # i progetti senza arrangiamento a box non generano alcun blocco.
    for t in project.tracks:
        for clip in sorted(t.clips, key=lambda c: c.start_beat):
            box_name = clip.name.replace('"', "'")
            lines.extend(comment("box", t.name))
            lines.append(f'Box {t.name} "{box_name}" |{_format_beat(clip.start_beat)}:')
            lines.extend(_notation_body_lines(clip.text))
            lines.append("")

    for t in project.tracks:
        for clip in sorted(t.audio_clips, key=lambda c: c.start_beat):
            clip_name = clip.name.replace('"', "'")
            lines.extend(comment("audio", t.name))
            lines.append(f'Audio {t.name} "{clip_name}" |{_format_beat(clip.start_beat)}:')
            lines.append("  " + _audio_clip_body_text(clip, base_dir))
            lines.append("")

    # in fondo, dopo quelli che c'erano gia', i commenti dei blocchi che non ci sono piu' (una traccia eliminata, un mixer
    # tornato ai valori di partenza): non si butta via quello che ha scritto l'utente
    for left in filter(None, [comment("end"), *comments.values()]):
        lines += [*left, ""] if left[-1] else left
    return "\n".join(lines).rstrip() + "\n"


def load_project_file(path: str) -> Project:
    # utf-8-sig: il Blocco note di Windows puo' mettere un segno (BOM) in testa, che nascondeva la prima riga
    try:
        with open(path, "r", encoding="utf-8-sig") as f:
            text = f.read()
    except UnicodeDecodeError as e:         # un file Latin-1 o UTF-16, di un altro editor
        raise ValueError(tr(
            "Il file «{name}» non è salvato in UTF-8, la codifica dei brani di SoundText. Aprilo con un editor di testo "
            "(per esempio il Blocco note), scegli «Salva con nome» con codifica UTF-8, poi aprilo di nuovo qui. "
            "Il file non è stato modificato.", name=os.path.basename(path))) from e
    name = os.path.splitext(os.path.basename(path))[0]
    return parse_project_text(text, project_name=name, base_dir=os.path.dirname(os.path.abspath(path)))


def save_project_file(project: Project, path: str):
    """Salva il progetto in path. Prima porta nella cartella audio del
    progetto ('<Nome>_audio/' accanto al file) i file delle clip audio che
    stanno ancora altrove (progetto mai salvato, 'Salva con nome'): vedi
    core.audio_tracks.consolidate_project_audio."""
    if any(t.audio_clips for t in project.tracks):
        from .audio_tracks import consolidate_project_audio
        consolidate_project_audio(project, path)
    text = project_to_text(project, base_dir=os.path.dirname(os.path.abspath(path)))
    # Tutto o niente: si scrive un file temporaneo accanto e lo si mette al
    # posto del vecchio solo alla fine, cosi' un crash o un disco pieno a
    # meta' salvataggio non lasciano un progetto troncato.
    tmp = f"{path}.{os.getpid()}.tmp"
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            f.write(text)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)

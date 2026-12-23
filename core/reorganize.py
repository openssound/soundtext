"""
Riorganizzazione della song attraverso l'uso (o meno) dei pattern:

- extract_patterns_for_project: individua blocchi di token ripetuti nelle
  tracce (anche non consecutivi) e li converte in pattern riutilizzabili
  (%Nome), compattando la notazione.
- expand_patterns_for_project: operazione inversa, sostituisce ogni
  riferimento (%pattern e &midi) con i token letterali corrispondenti,
  rendendo le tracce autosufficienti e rimuovendo i pattern ora inutilizzati.

Entrambe le funzioni accettano un progress_callback(fraction: float) opzionale
(fraction in [0.0, 1.0]) per alimentare una barra di progresso in GUI, e
l'estrazione ha un limite di tempo (timeout_seconds) e di ampiezza della
finestra di ricerca (max_window_cap) per garantire tempi di esecuzione
sempre limitati anche su tracce molto lunghe. Un'eccezione sollevata dal
progress_callback interrompe il lavoro: chi vuole poterlo annullare lavora su
una copia del progetto e riporta il risultato con apply_reorganized.
"""

import time
from functools import partial
from typing import Dict, List, Optional, Tuple, Callable

from st_language import expand_to_text

from ._st import check_expanded_length
from .arrangement import flatten_clips_to_text
from .i18n import tr
from .notation import (tokenize, NotationError, Pattern, RE_ARP, RE_GRID, RE_VELOCITY, find_references,
                       upgrade_pattern_state)
from .model import Project

# Le finestre di ricerca oltre questa lunghezza non vengono considerate: un
# pattern riutilizzabile ha senso come frase musicale breve (una o poche
# battute), non come blocco enorme; limitarle rende anche l'algoritmo molto
# piu' veloce (la complessita' per round e' O(n * max_window_cap^2) invece
# di O(n * (n/2)^2), indipendente dalla lunghezza della traccia).
DEFAULT_MAX_WINDOW_CAP = 24
DEFAULT_TIMEOUT_SECONDS = 8.0


def _next_pattern_name(existing_names, prefix: str = "Auto") -> str:
    i = 1
    while f"{prefix}{i}" in existing_names:
        i += 1
    return f"{prefix}{i}"


def _consolidate_consecutive_refs(tokens: List[str]) -> List[str]:
    """Trasforma '%Nome %Nome %Nome' in '3%Nome' (equivalente per i
    riferimenti a pattern, che ripetono semplicemente il contenuto)."""
    out = []
    i, n = 0, len(tokens)
    while i < n:
        tok = tokens[i]
        if tok.startswith("%"):
            count = 1
            while i + count < n and tokens[i + count] == tok:
                count += 1
            out.append(f"{count}{tok}" if count > 1 else tok)
            i += count
        else:
            out.append(tok)
            i += 1
    return out


def _is_pattern_ref(tok: str) -> bool:
    return tok.lstrip("0123456789").startswith("%")


def _is_state_command(tok: str) -> bool:
    """Vero per i comandi di stato (N: NT: N@ arp=), che non hanno un suono
    proprio: un pattern estratto non deve mai terminare con uno di questi
    'in sospeso' (rimarrebbe un cambio di griglia/velocity senza alcun
    evento sonoro associato all'interno del pattern stesso)."""
    return bool(RE_GRID.match(tok) or RE_VELOCITY.match(tok) or RE_ARP.match(tok))


def _is_pitch_state_command(tok: str) -> bool:
    """Vero per rel:/abs: e key=K: cambiano il modo di leggere le note che
    seguono. Un pattern parte sempre senza questo stato (in ottave assolute e
    senza tonalita'), quindi un blocco estratto da dopo un tale comando
    suonerebbe diverso."""
    return tok in ("rel:", "abs:") or tok.startswith("key=")


def _find_best_repeated_block(tokens: List[str], min_window: int, min_repeats: int,
                                max_window_cap: int, deadline: Optional[float],
                                check: Optional[Callable[[], None]] = None
                                ) -> Optional[Tuple[int, List[int]]]:
    """Cerca il blocco di token ripetuto (anche non consecutivo, non
    sovrapposto) che massimizza il risparmio in numero di token, limitando
    la finestra a max_window_cap ed interrompendosi comunque a 'deadline'
    (time.time() monotono) se la ricerca sta impiegando troppo tempo.
    Ritorna (lunghezza_blocco, posizioni_iniziali) oppure None. check, se
    c'e', si chiama a ogni finestra: con un'eccezione ferma la ricerca.

    I blocchi candidati che contengono un riferimento a un altro pattern
    (%Nome) vengono scartati: un pattern estratto non deve mai contenere
    riferimenti ad altri pattern (nessun nesting).

    Se la traccia contiene rel:/abs:/key=, si considerano solo i blocchi che
    stanno interamente prima del primo di questi comandi: da li' in poi le
    note dipendono dallo stato e non possono essere spostate in un pattern."""
    n = len(tokens)
    if n < min_window * min_repeats:
        return None
    state_limit = next((i for i, t in enumerate(tokens) if _is_pitch_state_command(t)), n)

    best = None  # (risparmio, window, posizioni)
    max_window = min(n // min_repeats, max_window_cap)
    for window in range(max_window, min_window - 1, -1):
        if deadline is not None and time.time() > deadline:
            break
        if check:
            check()
        seen: Dict[tuple, List[int]] = {}
        for start in range(0, n - window + 1):
            if start + window > state_limit:
                break  # il blocco tocca (o segue) un cambio di ottave/tonalita'
            block = tokens[start:start + window]
            if any(t.startswith("bar=") for t in block):
                continue  # un'ancora dice DOVE sta il testo: spostata in un pattern cambierebbe posto
            if any(t.startswith("transpose=") or t == "reset:" for t in block):
                continue  # trasposizione e reset: in un pattern valgono solo fino alla sua fine
            if any(_is_pattern_ref(t) for t in block):
                continue  # vietato: eviterebbe di poter nidificare pattern in pattern
            if _is_state_command(block[-1]):
                continue  # vietato: il pattern deve terminare con un evento sonoro (nota/accordo/pausa/percussione)
            key = tuple(block)
            seen.setdefault(key, []).append(start)
        for key, positions in seen.items():
            non_overlap = []
            last_end = -1
            for p in positions:
                if p >= last_end:
                    non_overlap.append(p)
                    last_end = p + window
            if len(non_overlap) >= min_repeats:
                savings = (window - 1) * len(non_overlap)
                if savings > 0 and (best is None or savings > best[0]):
                    best = (savings, window, non_overlap)
    if best is None:
        return None
    return best[1], best[2]


def extract_patterns_from_tokens(tokens: List[str], existing_pattern_names,
                                   min_window: int = 4, min_repeats: int = 2,
                                   max_extractions: int = 20, name_prefix: str = "Auto",
                                   max_window_cap: int = DEFAULT_MAX_WINDOW_CAP,
                                   timeout_seconds: float = DEFAULT_TIMEOUT_SECONDS,
                                   progress_callback: Optional[Callable[[float], None]] = None
                                   ) -> Tuple[List[str], Dict[str, List[str]]]:
    """Individua blocchi di token ripetuti e li sostituisce con riferimenti
    %Nome, definendo i pattern corrispondenti. Non altera il significato
    musicale (i pattern sono una pura fattorizzazione della stessa sequenza).
    I pattern estratti non contengono mai riferimenti ad altri pattern (niente
    pattern nidificati). Il tempo di esecuzione e' sempre limitato: se
    timeout_seconds viene superato, la funzione si ferma e ritorna i pattern
    trovati fino a quel momento (mai un blocco indefinito).
    Ritorna (nuovi_token, {nome_pattern: [token...]})."""
    tokens = list(tokens)
    names = set(existing_pattern_names)
    new_patterns: Dict[str, List[str]] = {}
    deadline = (time.time() + timeout_seconds) if timeout_seconds else None

    # Pre-consolidamento: se lo stesso riferimento %Nome compare gia' ripetuto
    # consecutivamente (es. scritto per esteso invece di 'N%Nome'), unificarlo
    # subito evita di avvolgerlo inutilmente in un nuovo pattern "involucro".
    tokens = _consolidate_consecutive_refs(tokens)

    for i in range(max_extractions):
        if progress_callback:
            progress_callback(i / max_extractions)
        if deadline is not None and time.time() > deadline:
            break
        check = partial(progress_callback, i / max_extractions) if progress_callback else None
        found = _find_best_repeated_block(tokens, min_window, min_repeats, max_window_cap, deadline, check)
        if not found:
            break
        window, positions = found
        block = tokens[positions[0]:positions[0] + window]
        name = _next_pattern_name(names, name_prefix)
        names.add(name)
        new_patterns[name] = block
        for p in reversed(positions):
            tokens[p:p + window] = [f"%{name}"]

    tokens = _consolidate_consecutive_refs(tokens)
    if progress_callback:
        progress_callback(1.0)
    return tokens, new_patterns


def extract_patterns_for_project(project: Project, min_window: int = 4,
                                   min_repeats: int = 2,
                                   max_window_cap: int = DEFAULT_MAX_WINDOW_CAP,
                                   timeout_seconds: float = DEFAULT_TIMEOUT_SECONDS,
                                   progress_callback: Optional[Callable[[float], None]] = None
                                   ) -> Dict[str, Dict[str, List[str]]]:
    """Applica l'estrazione a ciascuna traccia del progetto, registrando i
    pattern trovati in project.patterns. Il prefisso dei nomi generati e' lo
    strumento della traccia (es. 'Guitar1', 'Guitar2', ...). progress_callback
    (se fornito) viene chiamato con una frazione 0.0-1.0 del lavoro totale
    (basata sul numero di tracce), utile per una barra di progresso in GUI.
    Ritorna un riepilogo {nome_traccia: {nome_pattern: [token...]}} dei
    pattern effettivamente creati (tracce senza ripetizioni utili non
    compaiono, anche se il testo puo' comunque essere stato leggermente
    compattato, es. consolidando riferimenti gia' ripetuti consecutivamente)."""
    summary = {}
    total = max(1, len(project.tracks))
    # Il timeout e' per-traccia: una song con molte tracce non deve sommare i
    # tempi limite fino a diventare comunque lenta nel complesso.
    per_track_timeout = timeout_seconds

    for idx, track in enumerate(project.tracks):
        def track_progress(frac, idx=idx):
            if progress_callback:
                progress_callback((idx + frac) / total)

        raw_tokens = tokenize(track.text)
        new_tokens, new_patterns = extract_patterns_from_tokens(
            raw_tokens, project.patterns.keys(), min_window=min_window, min_repeats=min_repeats,
            name_prefix=track.instrument_name, max_window_cap=max_window_cap,
            timeout_seconds=per_track_timeout, progress_callback=track_progress,
        )
        created = {name: Pattern(name=name, tokens=body_tokens) for name, body_tokens in new_patterns.items()}
        if created:
            project.patterns.update(created)
            summary[track.name] = new_patterns
        if new_tokens != raw_tokens:
            # quello che i pattern nuovi scrivono finisce con loro: se le note
            # dopo lo usavano si riscrive dopo il richiamo. Solo per i pattern
            # nuovi, gli altri richiami seguono gia' la regola.
            track.text = upgrade_pattern_state(" ".join(new_tokens), created)

    if progress_callback:
        progress_callback(1.0)
    return summary


def _expanded(text: str, project: Project, instrument, midi_dir: Optional[str], origin_beat: float = 0.0) -> str:
    """Il testo con i riferimenti scritti per esteso. expand_to_text controlla
    il suono con il pianoforte e la tonalita' del punto d'inizio: qui si
    controlla con lo strumento della traccia e la tonalita' di ogni battuta."""
    from .transform_preview import sounding
    meter = project.meter()
    check_expanded_length(tokenize(text), project.patterns, midi_dir)
    result = expand_to_text(text, project.patterns, instrument.default_octave, midi_dir,
                            key=meter.key_at(origin_beat))
    if sounding(text, project.patterns, instrument, meter, origin_beat, midi_dir) \
            != sounding(result, {}, instrument, meter, origin_beat, midi_dir):
        raise NotationError(tr("Questo testo non si puo' scrivere per esteso senza cambiarne il suono"), text[:40])
    return result


def _has_references(text: str) -> bool:
    return any(reference.kind in ("pattern", "midi") for reference in find_references(text))


def expand_patterns_for_project(project: Project, midi_dir: Optional[str] = None,
                                  progress_callback: Optional[Callable[[float], None]] = None
                                  ) -> Dict[str, Tuple[int, int]]:
    """Espande tutti i riferimenti %pattern e &midi di ogni traccia e di ogni
    box in testo vero, rendendo le tracce autosufficienti, e rimuove dal
    progetto i pattern (ormai inutilizzati). Ritorna {nome_traccia:
    (n_token_prima, n_token_dopo)} per le sole tracce modificate. Se un testo
    non si puo' scrivere per esteso con lo stesso suono solleva ValueError e
    non cambia niente."""
    written = []                    # (traccia, box o None, testo nuovo)
    summary = {}
    total = max(1, len(project.tracks))
    for idx, track in enumerate(project.tracks):
        if progress_callback:
            progress_callback(idx / total)
        if track.is_audio:
            continue
        parts = [(clip, clip.text, clip.start_beat) for clip in track.clips] or [(None, track.text, 0.0)]
        before = after = 0
        for clip, text, origin in parts:
            if not _has_references(text):
                continue
            try:
                result = _expanded(text, project, track.instrument, midi_dir, origin)
            except NotationError as e:
                raise ValueError(tr("Traccia «{name}»: {msg}. Il brano non e' stato cambiato.",
                                    name=track.name, msg=e)) from e
            written.append((track, clip, result))
            before += len(tokenize(text))
            after += len(tokenize(result))
        if after:
            summary[track.name] = (before, after)

    for track, clip, result in written:
        if clip is None:
            track.text = result
        else:
            clip.text = result
    if summary:
        project.patterns.clear()
        for track in project.tracks:
            if track.clips and not track.is_audio:
                track.text = flatten_clips_to_text(track.clips, project.patterns, track.instrument.default_octave,
                                                   meter=project.meter())
    if progress_callback:
        progress_callback(1.0)
    return summary


def apply_reorganized(project: Project, result: Project) -> None:
    """Riporta in project quello che una riorganizzazione ha cambiato nella
    sua copia result: i testi di tracce e box e i pattern. Gli oggetti di
    project restano gli stessi (l'interfaccia ne tiene i riferimenti)."""
    for track, done in zip(project.tracks, result.tracks):
        track.text = done.text
        for clip, done_clip in zip(track.clips, done.clips):
            clip.text = done_clip.text
    project.patterns.clear()
    project.patterns.update(result.patterns)

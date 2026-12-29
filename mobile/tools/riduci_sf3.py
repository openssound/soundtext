#!/usr/bin/env python3
"""Riduce un SoundFont SF3 a un sottoinsieme di strumenti: la «base» di SoundText Mobile, ricavata da MuseScore General (MIT).

MuseScore General (38 MB, 310 preset) suona molto meglio di TimGM6mb (6 MB), ma caricarlo tutto costa nell'app piu' di 8 secondi.
Questo script tiene solo i programmi General MIDI che SoundText usa davvero, tutti quelli dei brani generati (e alcuni kit di batteria), senza ricodificare i
campioni (restano i byte Ogg Vorbis dell'originale), li risistema in un SF3 nuovo con gli indici rimappati e, se serve, ritocca
il volume di ogni programma. La base e' il suono di partenza dell'app e si carica SOTTO i pacchetti; TimGM6mb
resta come riserva per i programmi che non contiene.

    python mobile/tools/riduci_sf3.py --in MuseScore_General.sf3 --out soundtext-base.sf3
    python mobile/tools/riduci_sf3.py --in MuseScore_General.sf3 --out base.sf3 --elenco programmi.json   # un altro elenco
    python mobile/tools/riduci_sf3.py --in MuseScore_General.sf3 --unisci soundtext-completo.sf3 --out soundtext-completo.sf3

Con --unisci i programmi e i kit della base che mancano a un pacchetto gia' costruito gli si aggiungono in fondo, con gli stessi
ritocchi di volume. Serve al pacchetto completo: con quello la base non si carica, e la batteria, l'armonica, il clavinet, il banjo o
l'organo da chiesa suonavano con la riserva (TimGM6mb).

Il file di dati (mobile/tools/pacchetti/base.json) dice quali programmi (banco 0), quali kit (banco 128) e quali varianti ([banco,
programma]: il mandolino) tenere e, per ogni
programma, il ritocco in dB; il risultato e' sempre lo stesso a parita' di sorgente.
"""

import argparse
import hashlib
import json
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from costruisci_sf3 import chunk, lst, name20, zstr   # noqa: E402

DATI = Path(__file__).resolve().parent / "pacchetti" / "base.json"


def _chunks(data: bytes, start: int, end: int, out: dict) -> None:
    pos = start
    while pos < end:
        tag = data[pos:pos + 4]
        size = struct.unpack("<I", data[pos + 4:pos + 8])[0]
        if tag == b"LIST":
            sub: dict = {}
            _chunks(data, pos + 12, pos + 8 + size, sub)
            out[data[pos + 8:pos + 12]] = sub
        else:
            out[tag] = (pos + 8, size)
        pos += 8 + size + (size & 1)


def _records(data: bytes, loc: tuple, fmt: str) -> list:
    off, size = loc
    n = struct.calcsize(fmt)
    return [struct.unpack(fmt, data[off + i * n:off + (i + 1) * n]) for i in range(size // n)]


class SoundFont:
    """Un SoundFont letto: preset, strumenti, campioni (con i loro byte)."""

    @classmethod
    def from_bytes(cls, data: bytes) -> "SoundFont":
        return cls(Path("(in memoria)"), data)

    def __init__(self, path: Path, data: bytes | None = None):
        self.data = path.read_bytes() if data is None else data
        if self.data[:4] != b"RIFF" or self.data[8:12] != b"sfbk":
            raise SystemExit(f"{path}: non e' un SoundFont")
        tree: dict = {}
        _chunks(self.data, 12, len(self.data), tree)
        pdta, info, sdta = tree[b"pdta"], tree[b"INFO"], tree[b"sdta"]
        self.info = info
        self.compressed = struct.unpack("<HH", self.data[info[b"ifil"][0]:info[b"ifil"][0] + 4])[0] >= 3
        if not self.compressed:
            raise SystemExit("serve un SF3 (campioni Ogg Vorbis): la riduzione non ricodifica i campioni")
        self.smpl_at = sdta[b"smpl"][0]
        self.phdr = _records(self.data, pdta[b"phdr"], "<20sHHHIII")
        self.pbag = _records(self.data, pdta[b"pbag"], "<HH")
        self.pmod = _records(self.data, pdta[b"pmod"], "<10s")
        self.pgen = _records(self.data, pdta[b"pgen"], "<H2s")
        self.inst = _records(self.data, pdta[b"inst"], "<20sH")
        self.ibag = _records(self.data, pdta[b"ibag"], "<HH")
        self.imod = _records(self.data, pdta[b"imod"], "<10s")
        self.igen = _records(self.data, pdta[b"igen"], "<H2s")
        self.shdr = _records(self.data, pdta[b"shdr"], "<20sIIIIIBbHH")

    def preset_index(self, bank: int, program: int):
        for i, h in enumerate(self.phdr[:-1]):
            if h[2] == bank and h[1] == program:
                return i
        return None

    def zones(self, bags, gens, mods, first_bag, last_bag):
        """[(generatori, modulatori)] delle zone da first_bag a last_bag (esclusa)."""
        zones = []
        for b in range(first_bag, last_bag):
            g0, g1 = bags[b][0], bags[b + 1][0]
            m0, m1 = bags[b][1], bags[b + 1][1]
            zones.append(([(op, amount) for op, amount in gens[g0:g1]], [m[0] for m in mods[m0:m1]]))
        return zones


def reduce_soundfont(src: SoundFont, wanted: list, gains: dict, name: str, comment: str, thin: dict | None = None) -> bytes:
    """wanted: [(banco, programma)]; gains: {"banco/programma": dB}; thin: {"banco/programma": {"strumenti": {nome: nome}, "ogni": N}} per
    alleggerire un preset pesante (il pianoforte): gli strumenti col primo nome si sostituiscono con quelli del secondo (via lo strato
    forte, che ripete le stesse note) e di ogni N gruppi di note se ne tiene uno solo, che si estende ai vicini (le note si
    trasportano di uno o due semitoni)."""
    thin = thin or {}
    presets = []                     # (nome, programma, banco, zone)
    for bank, program in wanted:
        i = src.preset_index(bank, program)
        if i is None:
            raise SystemExit(f"nel SoundFont non c'e' il preset {bank}/{program}")
        h = src.phdr[i]
        presets.append((h[0], h[1], h[2], src.zones(src.pbag, src.pgen, src.pmod, h[3], src.phdr[i + 1][3]), (bank, program)))

    inst_map: dict = {}              # strumento vecchio -> nuovo
    smp_map: dict = {}               # campione vecchio -> nuovo
    inst_out = []                    # (nome, zone)

    def take_sample(old: int) -> int:
        if old not in smp_map:
            smp_map[old] = len(smp_map)
            link = src.shdr[old][8]
            if src.shdr[old][9] & (2 | 4 | 8) and link and link < len(src.shdr) - 1:   # stereo: l'altro canale viene con lui
                take_sample(link)
        return smp_map[old]

    def inst_by_name(name: bytes) -> int:
        for k, entry in enumerate(src.inst[:-1]):
            if entry[0].rstrip(b"\0") == name:
                return k
        raise SystemExit(f"nel SoundFont non c'e' lo strumento {name!r}")

    def thinned(zones: list, every: int) -> list:
        """Delle zone di campioni (una coppia sinistra/destra per ogni gruppo di note) ne tiene una ogni 'every' e allarga le note."""
        head = [z for z in zones if not any(op == 53 for op, _a in z[0])]
        body = [z for z in zones if any(op == 53 for op, _a in z[0])]
        groups: list = []
        for z in body:
            key = next((a for op, a in z[0] if op == 43), None)
            if groups and groups[-1][0] == key:
                groups[-1][1].append(z)
            else:
                groups.append((key, [z]))
        out = list(head)
        for n in range(0, len(groups), every):
            lo = groups[n][0][0]
            hi = groups[min(n + every, len(groups)) - 1][0][1]
            for gens, mods in groups[n][1]:
                out.append(([(op, bytes([lo, hi]) if op == 43 else a) for op, a in gens], mods))
        return out

    def take_instrument(old: int, every: int = 1) -> int:
        if (old, every) in inst_map:
            return inst_map[(old, every)]
        raw = src.zones(src.ibag, src.igen, src.imod, src.inst[old][1], src.inst[old + 1][1])
        if every > 1:
            raw = thinned(raw, every)                  # prima di rimappare i campioni: quelli delle zone tolte non si portano dietro
        zones = []
        for gens, mods in raw:
            new_gens = []
            for op, amount in gens:
                if op == 53:
                    amount = struct.pack("<H", take_sample(struct.unpack("<H", amount)[0]))
                new_gens.append((op, amount))
            zones.append((new_gens, mods))
        inst_map[(old, every)] = len(inst_out)
        inst_out.append((src.inst[old][0], zones))
        return inst_map[(old, every)]

    new_presets = []
    for pname, program, bank, zones, key in presets:
        db = float(gains.get(f"{key[0]}/{key[1]}", gains.get("tutti", 0.0)))
        light = thin.get(f"{key[0]}/{key[1]}", {})
        swap = {inst_by_name(a.encode()): inst_by_name(b.encode()) for a, b in light.get("strumenti", {}).items()}
        cb = int(round(db * -25))              # FluidSynth applica l'attenuazione con un fattore 0,4: 25 cB per dB (e non 10) ottengono quello voluto
        new_zones = []
        has_global = bool(zones) and not any(op == 41 for op, _a in zones[0][0])     # la prima zona senza strumento vale per tutte
        for n_zone, (gens, mods) in enumerate(zones):
            new_gens = []
            for op, amount in gens:
                if op == 41:
                    old = struct.unpack("<H", amount)[0]
                    amount = struct.pack("<H", take_instrument(swap.get(old, old), int(light.get("ogni", 1))))
                new_gens.append((op, amount))
            is_global = has_global and n_zone == 0
            if cb and (is_global or any(op == 41 for op, _a in new_gens)):
                # Un generatore di una zona del preset si somma a quello dello strumento, e quello della zona sostituisce quello della
                # zona globale: il ritocco di volume va sommato a ogni attenuazione gia' scritta e, se manca, messo dove vale per tutti
                # (nella zona globale se c'e', se no in ogni zona).
                at = [k for k, (op, _a) in enumerate(new_gens) if op == 48]
                if at:
                    new_gens[at[0]] = (48, struct.pack("<h", struct.unpack("<h", new_gens[at[0]][1])[0] + cb))
                elif is_global:
                    new_gens.append((48, struct.pack("<h", cb)))
                elif not has_global:
                    new_gens.insert(len(new_gens) - 1, (48, struct.pack("<h", cb)))
            new_zones.append((new_gens, mods))
        new_presets.append((pname, program, bank, new_zones))

    # i campioni nell'ordine nuovo
    order = sorted(smp_map, key=lambda old: smp_map[old])
    smpl = bytearray()
    shdr = bytearray()
    for old in order:
        n, start, end, loop_a, loop_b, rate, pitch, corr, link, typ = src.shdr[old]
        blob = src.data[src.smpl_at + start:src.smpl_at + end]
        s0 = len(smpl)
        smpl += blob
        new_link = smp_map.get(link, 0) if (typ & (2 | 4 | 8) and link) else 0
        shdr += struct.pack("<20sIIIIIBbHH", n, s0, len(smpl), loop_a, loop_b, rate, pitch, corr, new_link, typ)
    shdr += name20("EOS") + struct.pack("<IIIIIBbHH", 0, 0, 0, 0, 0, 0, 0, 0, 0)

    def write_zones(entries, bag_b, gen_b, mod_b, head, tail_name):
        """Scrive i bag/gen/mod di un elenco [(nome, parametri..., zone)]; ritorna anche la testata."""
        bag_i = gen_i = mod_i = 0
        for entry_head, zones in entries:
            head += entry_head(bag_i)
            for gens, mods in zones:
                bag_b += struct.pack("<HH", gen_i, mod_i)
                bag_i += 1
                for op, amount in gens:
                    gen_b += struct.pack("<H", op) + amount
                    gen_i += 1
                for m in mods:
                    mod_b += m
                    mod_i += 1
        bag_b += struct.pack("<HH", gen_i, mod_i)
        gen_b += struct.pack("<H", 0) + b"\0\0"
        mod_b += bytes(10)
        return bag_i

    pbag, pgen, pmod, phdr = bytearray(), bytearray(), bytearray(), bytearray()
    entries = [(lambda bag_i, p=p: name20(p[0].rstrip(b"\0").decode("ascii", "replace")) + struct.pack("<HHHIII", p[1], p[2], bag_i, 0, 0, 0), p[3])
               for p in new_presets]
    n_bags = write_zones(entries, pbag, pgen, pmod, phdr, "EOP")
    phdr += name20("EOP") + struct.pack("<HHHIII", 0, 0, n_bags, 0, 0, 0)

    ibag, igen, imod, inst = bytearray(), bytearray(), bytearray(), bytearray()
    entries = [(lambda bag_i, n=n: name20(n.rstrip(b"\0").decode("ascii", "replace")) + struct.pack("<H", bag_i), z) for n, z in inst_out]
    n_ibags = write_zones(entries, ibag, igen, imod, inst, "EOI")
    inst += name20("EOI") + struct.pack("<H", n_ibags)

    copyright = src.data[src.info[b"ICOP"][0]:src.info[b"ICOP"][0] + src.info[b"ICOP"][1]].split(b"\0")[0].decode("ascii", "replace")
    info = [chunk(b"ifil", struct.pack("<HH", 3, 1)), chunk(b"isng", b"EMU8000\0"), chunk(b"INAM", zstr(name)),
            chunk(b"ICOP", zstr(copyright)), chunk(b"ICMT", zstr(comment))]
    pdta = lst(b"pdta", chunk(b"phdr", bytes(phdr)), chunk(b"pbag", bytes(pbag)), chunk(b"pmod", bytes(pmod)), chunk(b"pgen", bytes(pgen)),
               chunk(b"inst", bytes(inst)), chunk(b"ibag", bytes(ibag)), chunk(b"imod", bytes(imod)), chunk(b"igen", bytes(igen)),
               chunk(b"shdr", bytes(shdr)))
    body = b"sfbk" + lst(b"INFO", *info) + lst(b"sdta", chunk(b"smpl", bytes(smpl))) + pdta
    return chunk(b"RIFF", body)


def wanted_from(spec: dict) -> list:
    return [(0, p) for p in spec["programmi"]] + [(128, k) for k in spec.get("batterie", [])] + [tuple(v) for v in spec.get("varianti", [])]


def _text(src: SoundFont, tag: bytes) -> str:
    off, size = src.info[tag]
    return src.data[off:off + size].split(b"\0")[0].decode("ascii", "replace")


def join_soundfonts(first: SoundFont, second: SoundFont, comment: str) -> bytes:
    """Un SF3 solo con i preset di tutti e due, prima quelli di 'first' (che tiene il nome). I campioni restano i byte di prima: si
    spostano solo gli indici."""
    taken = {(h[2], h[1]) for h in first.phdr[:-1]} & {(h[2], h[1]) for h in second.phdr[:-1]}
    if taken:
        raise SystemExit(f"preset in tutti e due i SoundFont: {sorted(taken)}")

    def sample_bytes(src: SoundFont) -> bytes:
        return src.data[src.smpl_at:src.smpl_at + max((h[2] for h in src.shdr[:-1]), default=0)]

    def pack(fmt: str, rows: list) -> bytes:
        return b"".join(struct.pack(fmt, *row) for row in rows)

    def moved(gens: list, op_index: int, by: int) -> list:
        return [(op, struct.pack("<H", struct.unpack("<H", a)[0] + by) if op == op_index else a) for op, a in gens]

    # l'ultima riga di ogni tabella e' il terminatore: quello del primo sparisce, quello del secondo resta (spostato)
    n_pbag, n_pgen, n_pmod = len(first.pbag) - 1, len(first.pgen) - 1, len(first.pmod) - 1
    n_ibag, n_igen, n_imod = len(first.ibag) - 1, len(first.igen) - 1, len(first.imod) - 1
    n_inst, n_smp = len(first.inst) - 1, len(first.shdr) - 1
    blob = sample_bytes(first)
    phdr = first.phdr[:-1] + [(h[0], h[1], h[2], h[3] + n_pbag, *h[4:]) for h in second.phdr]
    pbag = first.pbag[:-1] + [(g + n_pgen, m + n_pmod) for g, m in second.pbag]
    inst = first.inst[:-1] + [(n, b + n_ibag) for n, b in second.inst]
    ibag = first.ibag[:-1] + [(g + n_igen, m + n_imod) for g, m in second.ibag]
    shdr = list(first.shdr[:-1])
    for h in second.shdr[:-1]:
        link = h[8] + n_smp if h[9] & (2 | 4 | 8) else h[8]
        shdr.append((h[0], h[1] + len(blob), h[2] + len(blob), *h[3:8], link, h[9]))      # i loop di un SF3 sono relativi al campione
    shdr.append(second.shdr[-1])
    if max(len(pbag), len(ibag), pbag[-1][0], ibag[-1][0], len(shdr)) > 65535:
        raise SystemExit("troppe zone per un SoundFont solo")
    info = [chunk(b"ifil", struct.pack("<HH", 3, 1)), chunk(b"isng", b"EMU8000\0"), chunk(b"INAM", zstr(_text(first, b"INAM"))),
            chunk(b"ICOP", zstr(f"{_text(first, b'ICOP')}; {_text(second, b'ICOP')}")), chunk(b"ICMT", zstr(comment))]
    pdta = lst(b"pdta", chunk(b"phdr", pack("<20sHHHIII", phdr)), chunk(b"pbag", pack("<HH", pbag)),
               chunk(b"pmod", pack("<10s", first.pmod[:-1] + second.pmod)),
               chunk(b"pgen", pack("<H2s", first.pgen[:-1] + moved(second.pgen, 41, n_inst))),
               chunk(b"inst", pack("<20sH", inst)), chunk(b"ibag", pack("<HH", ibag)),
               chunk(b"imod", pack("<10s", first.imod[:-1] + second.imod)),
               chunk(b"igen", pack("<H2s", first.igen[:-1] + moved(second.igen, 53, n_smp))),
               chunk(b"shdr", pack("<20sIIIIIBbHH", shdr)))
    return chunk(b"RIFF", b"sfbk" + lst(b"INFO", *info) + lst(b"sdta", chunk(b"smpl", blob + sample_bytes(second))) + pdta)


def _pcm_bytes(src: SoundFont) -> int:
    """I byte dei campioni decompressi (mono, 16 bit): la posizione scritta nell'ultima pagina Ogg di ognuno."""
    total = 0
    for h in src.shdr[:-1]:
        ogg = src.data[src.smpl_at + h[1]:src.smpl_at + h[2]]
        total += 2 * struct.unpack("<q", ogg[ogg.rindex(b"OggS") + 6:][:8])[0]
    return total


def complete_pack(source: SoundFont, spec: dict, pack: SoundFont) -> tuple:
    """Il pacchetto con in piu' cio' che la base ha e lui no. Ritorna (byte, [(banco, programma)] aggiunti, i byte PCM aggiunti)."""
    have = {(h[2], h[1]) for h in pack.phdr[:-1]}
    wanted = [w for w in wanted_from(spec) if w not in have]
    extra = SoundFont.from_bytes(reduce_soundfont(source, wanted, spec.get("guadagni_db", {}), spec["nome"], spec["commento"]))
    comment = f"{_text(pack, b'ICMT')}; batteria e altri strumenti da MuseScore General (MIT)"
    return join_soundfonts(pack, extra, comment), wanted, _pcm_bytes(extra)


def join_main(args, src: SoundFont, spec: dict) -> None:
    card = json.loads(args.unisci.with_suffix(args.unisci.suffix + ".json").read_text(encoding="utf-8"))
    data, added, pcm = complete_pack(src, spec, SoundFont(args.unisci))
    if len(data) > args.limite_mb * 1e6:
        raise SystemExit(f"il pacchetto pesa {len(data) / 1e6:.1f} MB, oltre il limite di {args.limite_mb} MB")
    source_sha = hashlib.sha256(src.data).hexdigest()
    for bank, program in added:
        name = src.phdr[src.preset_index(bank, program)][0].rstrip(b"\0").decode("ascii", "replace")
        card["instruments"].append({"program": program, **({"bank": bank} if bank else {}), "name": name, "license": "MIT",
                                    "attribution": "MuseScore General (S. Christian Collins), da FluidR3 di Frank Wen", "source": "MuseScore_General.sf3",
                                    "source_sha256": source_sha})
    digest = hashlib.sha256(data).hexdigest()
    card.update(sha256=digest, bytes=len(data), pcm_bytes=card.get("pcm_bytes", 0) + pcm)
    args.out.write_bytes(data)
    args.out.with_suffix(args.out.suffix + ".json").write_text(json.dumps(card, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{args.out}: {len(data) / 1e6:.1f} MB, {len(added)} preset aggiunti, SHA-256 {digest}")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--in", dest="source", type=Path, required=True, help="MuseScore_General.sf3")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--elenco", type=Path, default=DATI, help="il file di dati (default: mobile/tools/pacchetti/base.json)")
    ap.add_argument("--unisci", type=Path, help="un pacchetto .sf3 gia' costruito (col suo .json accanto) a cui aggiungere cio' che gli manca")
    ap.add_argument("--limite-mb", type=float, default=25, help="con --unisci: si ferma se il risultato pesa di piu'")
    args = ap.parse_args()
    spec = json.loads(args.elenco.read_text(encoding="utf-8"))
    src = SoundFont(args.source)
    if args.unisci:
        join_main(args, src, spec)
        return
    data = reduce_soundfont(src, wanted_from(spec), spec.get("guadagni_db", {}), spec["nome"], spec["commento"], spec.get("alleggerisci"))
    limit = spec.get("limite_mb")
    if limit and len(data) > limit * 1e6:
        raise SystemExit(f"la base pesa {len(data) / 1e6:.1f} MB, oltre il limite di {limit} MB")
    args.out.write_bytes(data)
    digest = hashlib.sha256(data).hexdigest()
    print(f"{args.out}: {len(data) / 1e6:.1f} MB, SHA-256 {digest}")
    args.out.with_suffix(args.out.suffix + ".json").write_text(json.dumps(
        {"name": spec["nome"], "title": spec.get("titolo", spec["nome"]), "sha256": digest, "bytes": len(data),
         "source_sha256": hashlib.sha256(args.source.read_bytes()).hexdigest(), "programs": spec["programmi"], "kits": spec.get("batterie", []),
         **({"variants": spec["varianti"]} if spec.get("varianti") else {})},
        indent=1, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""
Rigenera assets/icon.png, assets/soundtext.ico e assets/SoundText.icns a
partire da assets/icon.svg, l'unica sorgente dell'icona: modificare lo SVG e
rilanciare questo script.

L'.ico contiene piu' dimensioni (16..256 px), ciascuna disegnata dallo SVG
alla sua misura reale invece che rimpicciolita da un'unica bitmap: Windows
sceglie quella adatta per barra delle applicazioni, Esplora risorse, ecc.
Viene versionato e usato cosi' com'e' dalle build Windows (vedi
build-windows-portable.ps1 e .github/workflows/build-release.yml).
L'.icns (16..1024 px, anche per gli schermi Retina) e' l'icona di
SoundText.app (soundtext.spec, packaging/macos/build-macos.sh).

Disegna anche le icone piccole dei controlli (assets/ui: frecce dei menu e dei
numeri, segno di spunta, pallino), usate dal foglio di stile di gui/theme.py.

Uso:
    python generate_icons.py
"""

import os
import struct
import sys

from PySide6.QtCore import QBuffer, QByteArray, QIODevice, QRectF, Qt
from PySide6.QtGui import QGuiApplication, QImage, QPainter
from PySide6.QtSvg import QSvgRenderer

ROOT = os.path.dirname(os.path.abspath(__file__))
SVG_PATH = os.path.join(ROOT, "assets", "icon.svg")
PNG_PATH = os.path.join(ROOT, "assets", "icon.png")
ICO_PATH = os.path.join(ROOT, "assets", "soundtext.ico")
ICO_SIZES = (16, 24, 32, 48, 64, 128, 256)
ICNS_PATH = os.path.join(ROOT, "assets", "SoundText.icns")
# tipi ICNS con immagini PNG (macOS 10.7 e successivi): tipo -> lato in pixel
ICNS_TYPES = (("icp4", 16), ("icp5", 32), ("ic11", 32), ("icp6", 64), ("ic12", 64), ("ic07", 128),
              ("ic08", 256), ("ic13", 256), ("ic09", 512), ("ic14", 512), ("ic10", 1024))

# Icone dei controlli: PNG e non SVG perche' il foglio di stile le carica senza il modulo SVG di Qt; "@2x" per gli schermi
# ad alta risoluzione. Nome -> (disegno in un riquadro 12x12, colori per variante)
UI_DIR = os.path.join(ROOT, "assets", "ui")
UI_SIZE = 12
_ARROW_COLORS = {"dark": "#c8c8cc", "dark_off": "#606066", "light": "#3c3c41", "light_off": "#a2a2a8"}
UI_ICONS = {
    "down": ('<path d="M2.5 4.2l3.5 3.6 3.5-3.6" fill="none" stroke="{c}" stroke-width="1.5" stroke-linecap="round" '
             'stroke-linejoin="round"/>', _ARROW_COLORS),
    "up": ('<path d="M2.5 7.8l3.5-3.6 3.5 3.6" fill="none" stroke="{c}" stroke-width="1.5" stroke-linecap="round" '
           'stroke-linejoin="round"/>', _ARROW_COLORS),
    "check": ('<path d="M2.2 6.3l2.7 2.7 4.9-5.6" fill="none" stroke="{c}" stroke-width="2" stroke-linecap="round" '
              'stroke-linejoin="round"/>', {"on": "#10151a"}),
    "dot": ('<circle cx="6" cy="6" r="2.8" fill="{c}"/>', {"on": "#10151a"}),
}


def write_ui_icons():
    os.makedirs(UI_DIR, exist_ok=True)
    for name, (body, colors) in UI_ICONS.items():
        for variant, color in colors.items():
            svg = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 12 12">' + body.replace("{c}", color) + "</svg>")
            renderer = QSvgRenderer(QByteArray(svg.encode()))
            for scale, suffix in ((1, ""), (2, "@2x")):
                render(renderer, UI_SIZE * scale).save(os.path.join(UI_DIR, f"{name}_{variant}{suffix}.png"))


def render(renderer: QSvgRenderer, size: int) -> QImage:
    image = QImage(size, size, QImage.Format_ARGB32)
    image.fill(Qt.transparent)
    painter = QPainter(image)
    painter.setRenderHint(QPainter.Antialiasing)
    renderer.render(painter, QRectF(0, 0, size, size))
    painter.end()
    return image


def png_bytes(image: QImage) -> bytes:
    data = QByteArray()
    buf = QBuffer(data)
    buf.open(QIODevice.WriteOnly)
    image.save(buf, "PNG")
    buf.close()
    return bytes(data)


def write_ico(path: str, images):
    """ICO con immagini PNG incorporate (supportate da Windows Vista in poi)."""
    entries = [(size, png_bytes(img)) for size, img in images]
    header = struct.pack("<HHH", 0, 1, len(entries))
    offset = len(header) + 16 * len(entries)
    directory = b""
    for size, data in entries:
        dim = 0 if size >= 256 else size  # 0 = 256 nel formato ICO
        directory += struct.pack("<BBBBHHII", dim, dim, 0, 0, 1, 32, len(data), offset)
        offset += len(data)
    with open(path, "wb") as f:
        f.write(header + directory + b"".join(data for _, data in entries))


def write_icns(path: str, renderer: QSvgRenderer):
    """ICNS con un PNG per ogni tipo (vedi ICNS_TYPES), disegnato dallo SVG
    alla sua misura: non serve iconutil, va anche fuori da macOS."""
    chunks = b""
    for kind, size in ICNS_TYPES:
        data = png_bytes(render(renderer, size))
        chunks += kind.encode("ascii") + struct.pack(">I", 8 + len(data)) + data
    with open(path, "wb") as f:
        f.write(b"icns" + struct.pack(">I", 8 + len(chunks)) + chunks)


def main():
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    app = QGuiApplication(sys.argv)  # noqa: F841  (necessaria per QPainter)
    renderer = QSvgRenderer(SVG_PATH)
    if not renderer.isValid():
        sys.exit(f"SVG non valido: {SVG_PATH}")
    render(renderer, 256).save(PNG_PATH, "PNG")
    write_ico(ICO_PATH, [(size, render(renderer, size)) for size in ICO_SIZES])
    write_icns(ICNS_PATH, renderer)
    write_ui_icons()
    print(f"Scritti {PNG_PATH}, {ICO_PATH}, {ICNS_PATH} e le icone in {UI_DIR}")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Render sample strings from the game's font.tex/fontuvs.txt atlas as a PNG."""

import argparse
import struct
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEXTURE = ROOT / "NPEB01424" / "USRDIR" / "data" / "textures" / "font.tex"
UV_TABLE = ROOT / "NPEB01424" / "USRDIR" / "data" / "misc" / "fontuvs.txt"


def read_atlas():
    data = TEXTURE.read_bytes()
    if data[:4] != b"0GMI" or data[-35:-31] != b"RXET":
        raise ValueError("Unsupported font.tex container")
    width, height = struct.unpack_from(">II", data, len(data) - 23)
    pixels = data[12:-35]
    if len(pixels) != width * height * 4:
        raise ValueError("font.tex dimensions do not match its pixel data")
    glyphs = {}
    for line_number, line in enumerate(UV_TABLE.read_text(encoding="ascii").splitlines(), 1):
        fields = line.split()
        if len(fields) != 4:
            raise ValueError(f"Invalid UV row {line_number}")
        code, x, y, glyph_width = map(int, fields)
        if code in glyphs:
            raise ValueError(f"Duplicate codepoint {code}")
        glyphs[code] = (x, y, glyph_width)
    return width, height, pixels, glyphs


def png_chunk(kind, payload):
    return (
        struct.pack(">I", len(payload))
        + kind
        + payload
        + struct.pack(">I", zlib.crc32(kind + payload) & 0xFFFFFFFF)
    )


def render(lines, destination, scale=3):
    atlas_width, atlas_height, atlas, glyphs = read_atlas()
    cell_height = 13
    rows = []
    for line in lines:
        placements = []
        cursor = 0
        for character in line:
            code = ord(character)
            if code > 255:
                encoded = character.encode("cp1251")
                if len(encoded) != 1:
                    raise ValueError(f"Character is not a single Windows-1251 byte: {character!r}")
                code = encoded[0]
            if code not in glyphs:
                raise ValueError(f"No glyph for U+{code:04X} ({character!r})")
            x, y, width = glyphs[code]
            if x + width > atlas_width or y + cell_height > atlas_height:
                raise ValueError(f"Glyph U+{code:04X} exceeds the atlas")
            placements.append((cursor, x, y, width))
            cursor += width + 1
        rows.append((cursor, placements))

    output_width = max((width for width, _ in rows), default=1) + 8
    output_height = len(rows) * (cell_height + 3) + 4
    rgba = bytearray((70, 82, 96, 255) * (output_width * output_height))
    for row_index, (line_width, placements) in enumerate(rows):
        top = 2 + row_index * (cell_height + 3)
        left = 4
        for cursor, atlas_x, atlas_y, glyph_width in placements:
            for gy in range(cell_height):
                for gx in range(glyph_width):
                    source = ((atlas_y + gy) * atlas_width + atlas_x + gx) * 4
                    red, green, blue, alpha = atlas[source : source + 4]
                    if alpha:
                        # Blend the glyph's own colour (white ink, dark outline)
                        # over the background, as the game draws it.
                        offset = ((top + gy) * output_width + left + cursor + gx) * 4
                        background = rgba[offset : offset + 3]
                        rgba[offset : offset + 3] = bytes(
                            (value * alpha + back * (255 - alpha)) // 255
                            for value, back in zip((red, green, blue), background)
                        )

    scaled_width = output_width * scale
    scaled_height = output_height * scale
    raw = bytearray()
    for y in range(output_height):
        row = rgba[y * output_width * 4 : (y + 1) * output_width * 4]
        enlarged = b"".join(row[x : x + 4] * scale for x in range(0, len(row), 4))
        for _ in range(scale):
            raw.extend(b"\x00" + enlarged)
    header = struct.pack(">2I5B", scaled_width, scaled_height, 8, 6, 0, 0, 0)
    png = (
        b"\x89PNG\r\n\x1a\n"
        + png_chunk(b"IHDR", header)
        + png_chunk(b"IDAT", zlib.compress(raw))
        + png_chunk(b"IEND", b"")
    )
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(png)
    print(f"Rendered {len(lines)} sample lines to {destination}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", nargs="?", type=Path, default=ROOT / "localization" / "font_preview.png")
    args = parser.parse_args()
    render(
        (
            "Русский: Привет, мир!",
            "Съешь же ещё этих мягких французских булок, да выпей чаю.",
            "Заменить сохранение? Вернуться в меню…",
            "ЁЖЗИЙЛПУФЦЧШЩЪЫЬЭЮЯ ёжзийлпуфцчшщъыьэюя",
            "«Ну и что?» — сказал он. © ™ ®",
            "English: Lone Survivor 0123456789 pqrstuvwxyz",
        ),
        args.destination,
    )


if __name__ == "__main__":
    main()

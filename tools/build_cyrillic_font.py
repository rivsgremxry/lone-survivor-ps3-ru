#!/usr/bin/env python3
"""Add hand-drawn Cyrillic pixel glyphs to Lone Survivor's font.tex/fontuvs.txt.

The game font is a 128x128 RGBA atlas with 13-pixel cells: white 1-pixel ink
and a dark outline around it (orthogonal neighbours opaque, diagonal-only
neighbours at alpha 150). Capitals are 5 pixels tall (cell rows 4-8), lowercase
letters 4 pixels (rows 5-8), descenders use row 9 and accents rows 2-3.

Strings are stored with Windows-1251 code values (see strings_bin.py
--font-encoding cp1251), so codes 168, 184 and 192-255 get Cyrillic glyphs.
Letters that look the same as Latin ones reuse the Latin cells. The rest are
drawn from the bitmaps below, so the font stays sharp at its native size.

The script always starts from font.tex.original and fontuvs.txt.original.
ASCII glyphs 32-126 stay where they are.
"""

import argparse
import shutil
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEXTURE = ROOT / "NPEB01424" / "USRDIR" / "data" / "textures" / "font.tex"
UV_TABLE = ROOT / "NPEB01424" / "USRDIR" / "data" / "misc" / "fontuvs.txt"

SIZE = 128
CELL_HEIGHT = 13
DATA_OFFSET = 12
INK = (255, 255, 255, 255)
OUTLINE_RGB = (3, 2, 17)
DIAGONAL_ALPHA = 150

# Cyrillic letters that share a shape with an existing Latin glyph.
LATIN_ALIASES = {
    "А": "A", "В": "B", "Е": "E", "К": "K", "М": "M", "Н": "H", "О": "O",
    "Р": "P", "С": "C", "Т": "T", "Х": "X",
    "а": "a", "е": "e", "о": "o", "р": "p", "с": "c", "у": "y", "х": "x",
}

# Glyphs copied pixel-for-pixel from the original atlas: new code <- original code.
ORIGINAL_GLYPHS = {
    168: 203,  # Ё <- Ë
    184: 235,  # ё <- ë
    153: 153,  # ™
    169: 169,  # ©
    174: 174,  # ®
}

# Windows-1251 punctuation drawn with existing ASCII glyphs.
PUNCTUATION_ALIASES = {
    130: ",", 132: '"', 145: "'", 146: "'", 147: '"', 148: '"',
    150: "-", 155: ">", 139: "<",
}

# Hand-drawn glyphs: (first cell row, ink rows). "#" is ink.
DRAWN = {
    # Capitals: rows 4-8, row 9 for descenders, row 2 for accents.
    "Б": (4, ["####", "#...", "###.", "#..#", "###."]),
    "Г": (4, ["###", "#..", "#..", "#..", "#.."]),
    "Д": (4, [".###.", ".#.#.", ".#.#.", ".#.#.", "#####", "#...#"]),
    "Ж": (4, ["#.#.#", "#.#.#", ".###.", "#.#.#", "#.#.#"]),
    "З": (4, ["###.", "...#", ".##.", "...#", "###."]),
    "И": (4, ["#..#", "#..#", "#.##", "##.#", "#..#"]),
    "Й": (2, [".##.", "....", "#..#", "#..#", "#.##", "##.#", "#..#"]),
    "Л": (4, [".###", ".#.#", ".#.#", ".#.#", "##.#"]),
    "П": (4, ["####", "#..#", "#..#", "#..#", "#..#"]),
    "У": (4, ["#..#", "#..#", ".###", "...#", "###."]),
    "Ф": (4, [".###.", "#.#.#", "#.#.#", ".###.", "..#.."]),
    "Ц": (4, ["#..#.", "#..#.", "#..#.", "#..#.", "#####", "....#"]),
    "Ч": (4, ["#..#", "#..#", ".###", "...#", "...#"]),
    "Ш": (4, ["#.#.#", "#.#.#", "#.#.#", "#.#.#", "#####"]),
    "Щ": (4, ["#.#.#.", "#.#.#.", "#.#.#.", "#.#.#.", "######", ".....#"]),
    "Ъ": (4, ["##...", ".#...", ".###.", ".#..#", ".###."]),
    "Ы": (4, ["#...#", "#...#", "###.#", "#.#.#", "###.#"]),
    "Ь": (4, ["#...", "#...", "###.", "#..#", "###."]),
    "Э": (4, ["###.", "...#", ".###", "...#", "###."]),
    "Ю": (4, ["#..##.", "#.#..#", "###..#", "#.#..#", "#..##."]),
    "Я": (4, [".###", "#..#", ".###", ".#.#", "#..#"]),
    # Lowercase: rows 5-8, row 4 for ascenders, row 9 for descenders.
    "б": (4, [".###", "#...", "###.", "#..#", ".##."]),
    "в": (5, ["##.", "###", "#.#", "###"]),
    "г": (5, ["###", "#..", "#..", "#.."]),
    "д": (5, [".###.", ".#.#.", ".#.#.", "#####", "#...#"]),
    "ж": (5, ["#.#.#", ".###.", "#.#.#", "#.#.#"]),
    "з": (5, ["###", ".##", "..#", "###"]),
    "и": (5, ["#..#", "#.##", "##.#", "#..#"]),
    "й": (3, [".##.", "....", "#..#", "#.##", "##.#", "#..#"]),
    "к": (5, ["#.#", "##.", "#.#", "#.#"]),
    "л": (5, [".###", ".#.#", ".#.#", "##.#"]),
    "м": (5, ["#...#", "##.##", "#.#.#", "#...#"]),
    "н": (5, ["#..#", "####", "#..#", "#..#"]),
    "п": (5, ["####", "#..#", "#..#", "#..#"]),
    "т": (5, ["###", ".#.", ".#.", ".#."]),
    "ф": (4, ["..#..", ".###.", "#.#.#", "#.#.#", ".###.", "..#.."]),
    "ц": (5, ["#..#.", "#..#.", "#..#.", "#####", "....#"]),
    "ч": (5, ["#..#", "#..#", ".###", "...#"]),
    "ш": (5, ["#.#.#", "#.#.#", "#.#.#", "#####"]),
    "щ": (5, ["#.#.#.", "#.#.#.", "#.#.#.", "######", ".....#"]),
    "ъ": (5, ["##..", ".###", ".#.#", ".###"]),
    "ы": (5, ["#...#", "###.#", "#.#.#", "###.#"]),
    "ь": (5, ["#..", "###", "#.#", "###"]),
    "э": (5, ["###.", ".###", "...#", "###."]),
    "ю": (5, ["#.##.", "###.#", "#.#.#", "#.##."]),
    "я": (5, [".###", "#..#", ".###", "#..#"]),
    # Punctuation that has no ASCII stand-in.
    "«": (5, [".#.#", "#.#.", ".#.#"]),
    "»": (5, ["#.#.", ".#.#", "#.#."]),
    "—": (6, ["#####"]),
    "…": (8, ["#.#.#"]),
}

# Free atlas space for new cells: (y, first x). ASCII ends at x=76 on row y=53.
FREE_ROWS = [(53, 78), (66, 1), (79, 1), (92, 1), (105, 1)]


def cp1251(character):
    return character.encode("cp1251")[0]


def read_texture(path):
    data = path.read_bytes()
    if data[:4] != b"0GMI" or data[-35:-31] != b"RXET":
        raise ValueError(f"{path}: unsupported texture container")
    width, height = struct.unpack_from(">II", data, len(data) - 23)
    if (width, height) != (SIZE, SIZE) or len(data) != DATA_OFFSET + SIZE * SIZE * 4 + 35:
        raise ValueError(f"{path}: expected a 128x128 RGBA font atlas")
    return data


def read_uvs(path):
    uvs = {}
    for line in path.read_text(encoding="ascii").splitlines():
        if line.strip():
            code, x, y, width = map(int, line.split())
            uvs[code] = (x, y, width)
    if sorted(uvs) != list(range(32, 256)):
        raise ValueError(f"{path}: expected codes 32-255")
    return uvs


def render_cell(start_row, rows):
    """Return a (width, 13-row RGBA list) cell with ink and outline."""
    ink_width = max(len(row) for row in rows)
    width = ink_width + 2
    ink = set()
    for row_index, row in enumerate(rows):
        for column, mark in enumerate(row):
            if mark == "#":
                ink.add((column + 1, start_row + row_index))
    if any(y < 1 or y > CELL_HEIGHT - 2 for _, y in ink):
        raise ValueError("Glyph does not fit in the cell")
    cell = [[(0, 0, 0, 0)] * width for _ in range(CELL_HEIGHT)]
    for y in range(CELL_HEIGHT):
        for x in range(width):
            if (x, y) in ink:
                cell[y][x] = INK
            elif any((x + dx, y + dy) in ink for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                cell[y][x] = OUTLINE_RGB + (255,)
            elif any((x + dx, y + dy) in ink for dx in (-1, 1) for dy in (-1, 1)):
                cell[y][x] = OUTLINE_RGB + (DIAGONAL_ALPHA,)
    return width, cell


def copy_cell(pixels, x0, y0, width):
    return width, [
        [tuple(pixels[((y0 + y) * SIZE + x0 + x) * 4 : ((y0 + y) * SIZE + x0 + x) * 4 + 4]) for x in range(width)]
        for y in range(CELL_HEIGHT)
    ]


def build(texture_path, uv_path):
    texture_backup = texture_path.with_name(texture_path.name + ".original")
    uv_backup = uv_path.with_name(uv_path.name + ".original")
    for current, backup in ((texture_path, texture_backup), (uv_path, uv_backup)):
        if not backup.exists():
            shutil.copyfile(current, backup)

    source = read_texture(texture_backup)
    original_uvs = read_uvs(uv_backup)
    pixels = bytearray(source[DATA_OFFSET : DATA_OFFSET + SIZE * SIZE * 4])

    # Cells to place: code -> (width, cell).
    cells = {}
    for code, original_code in ORIGINAL_GLYPHS.items():
        cells[code] = copy_cell(pixels, *original_uvs[original_code])
    for character, (start_row, rows) in DRAWN.items():
        cells[cp1251(character)] = render_cell(start_row, rows)

    # Clear the old extended-character area, keeping ASCII 32-126 intact.
    for y, first_x in FREE_ROWS:
        for row in range(y, min(y + CELL_HEIGHT, SIZE)):
            for x in range(first_x, SIZE):
                pixels[(row * SIZE + x) * 4 : (row * SIZE + x) * 4 + 4] = b"\xff\xff\xff\x00"
    for code in range(32, 127):
        x, y, width = original_uvs[code]
        if width and (y, x) >= (53, 78):
            raise ValueError(f"ASCII glyph {code} lies in the cleared area")

    uvs = {code: original_uvs[code] for code in range(32, 127)}
    row_index, cursor = 0, FREE_ROWS[0][1]
    for code in sorted(cells):
        width, cell = cells[code]
        if cursor + width > SIZE:
            row_index += 1
            if row_index >= len(FREE_ROWS):
                raise ValueError("Glyphs do not fit in the font atlas")
            cursor = FREE_ROWS[row_index][1]
        y0 = FREE_ROWS[row_index][0]
        for y in range(CELL_HEIGHT):
            for x in range(width):
                offset = ((y0 + y) * SIZE + cursor + x) * 4
                pixels[offset : offset + 4] = bytes(cell[y][x])
        uvs[code] = (cursor, y0, width)
        cursor += width + 1

    for cyrillic, latin in LATIN_ALIASES.items():
        uvs[cp1251(cyrillic)] = original_uvs[ord(latin)]
    for code, ascii_character in PUNCTUATION_ALIASES.items():
        uvs[code] = original_uvs[ord(ascii_character)]
    for code in range(127, 256):
        # Unused codes keep a zero-width entry, as in the original table.
        uvs.setdefault(code, (original_uvs[code][0], original_uvs[code][1], 0))

    missing = [c for c in "ЁАБВГДЕЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯабвгдежзийклмнопрстуфхцчшщъыьэюяё" if uvs[cp1251(c)][2] == 0]
    if missing:
        raise ValueError(f"Missing glyphs: {''.join(missing)}")

    output = bytearray(source)
    output[DATA_OFFSET : DATA_OFFSET + len(pixels)] = pixels
    texture_path.write_bytes(output)
    # The original table uses CRLF line endings.
    uv_path.write_bytes("".join(f"{code} {x} {y} {w}\r\n" for code, (x, y, w) in sorted(uvs.items())).encode("ascii"))
    print(f"Placed {len(cells)} new glyphs; atlas rows used: {row_index + 1} of {len(FREE_ROWS)}")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--texture", type=Path, default=TEXTURE)
    parser.add_argument("--uvs", type=Path, default=UV_TABLE)
    args = parser.parse_args()
    build(args.texture, args.uvs)


if __name__ == "__main__":
    main()

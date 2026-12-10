#!/usr/bin/env python3
"""Export and rebuild Lone Survivor's length-prefixed UTF-32 string tables."""

import argparse
import csv
import struct
from pathlib import Path


def read_table(path: Path):
    data = path.read_bytes()
    if len(data) < 4:
        raise ValueError(f"{path}: file is too short")
    count = struct.unpack_from("<I", data, 0)[0]
    offset = 4
    rows = []
    for index in range(count):
        if offset + 4 > len(data):
            raise ValueError(f"{path}: truncated key length at entry {index}")
        key_size = struct.unpack_from("<I", data, offset)[0]
        offset += 4
        key_end = offset + key_size
        if key_end + 4 > len(data):
            raise ValueError(f"{path}: truncated key at entry {index}")
        key = data[offset:key_end].decode("ascii")
        offset = key_end
        text_size = struct.unpack_from("<I", data, offset)[0]
        offset += 4
        text_end = offset + text_size * 4
        if text_end > len(data):
            raise ValueError(f"{path}: truncated text at entry {index}")
        text = data[offset:text_end].decode("utf-32le")
        offset = text_end
        rows.append((key, text))
    # Keep any game-specific trailing bytes intact when rebuilding.
    return rows, data[offset:]


def export_table(source: Path, destination: Path):
    rows, _ = read_table(source)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
        writer.writerow(("key", "text"))
        writer.writerows(rows)
    print(f"Exported {len(rows)} strings to {destination}")


def import_table(source: Path, translation: Path, destination: Path, font_encoding="unicode"):
    rows, trailer = read_table(source)
    with translation.open("r", encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, delimiter="\t")
        if reader.fieldnames != ["key", "text"]:
            raise ValueError("Translation file must have TSV columns: key, text")
        translated = {}
        for line, row in enumerate(reader, 2):
            key = row["key"]
            if key in translated:
                raise ValueError(f"Duplicate key on TSV line {line}: {key}")
            translated[key] = row["text"]

    original_keys = {key for key, _ in rows}
    unknown = translated.keys() - original_keys
    if unknown:
        raise ValueError(f"Unknown key in translation: {next(iter(unknown))}")

    output = bytearray(struct.pack("<I", len(rows)))
    for key, original in rows:
        text = translated.get(key, original)
        if key in translated and font_encoding == "cp1251":
            # Keep the binary's UTF-32 layout but store Windows-1251 code values
            # so the game's 0-255 font table can resolve Cyrillic glyphs.
            text = text.encode("cp1251").decode("latin-1")
        key_bytes = key.encode("ascii")
        text_bytes = text.encode("utf-32le")
        output += struct.pack("<I", len(key_bytes)) + key_bytes
        output += struct.pack("<I", len(text)) + text_bytes
    output += trailer
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(output)
    print(f"Wrote {len(translated)} translated strings to {destination}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    export = commands.add_parser("export", help="export a .bin file as UTF-8 TSV")
    export.add_argument("source", type=Path)
    export.add_argument("destination", type=Path)
    build = commands.add_parser("build", help="apply translated TSV to a .bin file")
    build.add_argument("source", type=Path)
    build.add_argument("translation", type=Path)
    build.add_argument("destination", type=Path)
    build.add_argument("--font-encoding", choices=("unicode", "cp1251"), default="unicode")
    args = parser.parse_args()
    if args.command == "export":
        export_table(args.source, args.destination)
    else:
        import_table(args.source, args.translation, args.destination, args.font_encoding)


if __name__ == "__main__":
    main()

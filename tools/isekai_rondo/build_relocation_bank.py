#!/usr/bin/env python3
"""Build a separate relocation bank from the extracted Isekai Rondo CSV.

This creates a deterministic bank and offset map. It does NOT patch the Unity
runtime or APK; a runtime adapter must be validated before the bank can be read
by the game.
"""
from __future__ import annotations
import argparse, csv, hashlib, json, math, struct
from pathlib import Path

MAGIC = b"IRBK"
VERSION = 1
HEADER = struct.Struct("<4sHI")
ENTRY_FIXED = struct.Struct("<HHQIII")

def read_rows(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        required = {"id", "asset", "original", "translation"}
        missing = required - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f"CSV missing columns: {', '.join(sorted(missing))}")
        rows, seen = [], set()
        for line, row in enumerate(reader, start=2):
            key = (row.get("id") or "").strip()
            if not key:
                raise ValueError(f"Empty id at CSV line {line}")
            if key in seen:
                raise ValueError(f"Duplicate id {key!r} at CSV line {line}")
            seen.add(key)
            if row.get("original") is None:
                raise ValueError(f"Missing original text at CSV line {line}")
            rows.append({k: (v or "") for k, v in row.items() if k is not None})
        return rows

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", type=Path, required=True)
    ap.add_argument("--output-dir", type=Path, required=True)
    ap.add_argument("--expansion-factor", type=float, default=3.0)
    ap.add_argument("--min-slot-bytes", type=int, default=64)
    args = ap.parse_args()
    if args.expansion_factor < 1.0 or not math.isfinite(args.expansion_factor):
        ap.error("--expansion-factor must be finite and >= 1")
    if args.min_slot_bytes < 1:
        ap.error("--min-slot-bytes must be >= 1")

    rows = read_rows(args.input)
    prepared, directory_size = [], 0
    for row in rows:
        ident, asset = row["id"].encode(), row["asset"].encode()
        source, translated = row["original"].encode(), row["translation"].encode()
        if len(ident) > 65535 or len(asset) > 65535:
            raise ValueError(f"Identifier or asset name too long: {row['id']}")
        capacity = max(args.min_slot_bytes, math.ceil(len(source) * args.expansion_factor) + 16, len(translated) + 1)
        directory_size += ENTRY_FIXED.size + len(ident) + len(asset)
        prepared.append((row, ident, asset, source, translated, capacity))

    current = HEADER.size + directory_size
    map_rows = []
    for row, ident, asset, source, translated, capacity in prepared:
        map_rows.append({
            "id": row["id"], "asset": row["asset"],
            "source_offset": row.get("resource_global_offset", ""),
            "new_bank_offset": current, "slot_capacity": capacity,
            "source_utf8_bytes": len(source), "translation_utf8_bytes": len(translated),
            "translated": bool(translated),
        })
        current += capacity

    args.output_dir.mkdir(parents=True, exist_ok=True)
    bank_path = args.output_dir / "relocation_bank.bin"
    with bank_path.open("wb") as out:
        out.write(HEADER.pack(MAGIC, VERSION, len(prepared)))
        for (row, ident, asset, source, translated, capacity), mapping in zip(prepared, map_rows):
            out.write(ENTRY_FIXED.pack(len(ident), len(asset), mapping["new_bank_offset"], capacity, len(source), len(translated)))
            out.write(ident)
            out.write(asset)
        for _, _, _, _, translated, capacity in prepared:
            if len(translated) >= capacity:
                raise ValueError("Translation exceeds allocated slot; increase expansion factor")
            out.write(translated)
            out.write(b"\\0" * (capacity - len(translated)))

    map_path = args.output_dir / "relocation_map.csv"
    fields = ["id", "asset", "source_offset", "new_bank_offset", "slot_capacity", "source_utf8_bytes", "translation_utf8_bytes", "translated"]
    with map_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(map_rows)

    translated_count = sum(bool(x[4]) for x in prepared)
    summary = {
        "format": "IRBK", "format_version": VERSION, "entries": len(prepared),
        "translated_entries": translated_count, "untranslated_entries": len(prepared) - translated_count,
        "expansion_factor": args.expansion_factor, "minimum_slot_bytes": args.min_slot_bytes,
        "bank_bytes": bank_path.stat().st_size,
        "bank_sha256": hashlib.sha256(bank_path.read_bytes()).hexdigest(),
        "runtime_linked": False,
        "warning": "Separate relocation bank only; not yet wired into the Unity runtime or APK."
    }
    (args.output_dir / "relocation_bank_report.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\\n", encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())

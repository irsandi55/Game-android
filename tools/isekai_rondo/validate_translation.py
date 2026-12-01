#!/usr/bin/env python3
"""Audit Indonesian text and preserve Unity message control tokens."""
from __future__ import annotations
import argparse, collections, csv, json, re
from pathlib import Path

PERCENT_TOKEN = re.compile(r"%[^%\\r\\n]*%")
BACKSLASH_TOKEN = re.compile(r"\\\\[A-Za-z]")
BRACE_TOKEN = re.compile(r"\\{[A-Za-z0-9_:. -]+\\}")

def tokens(value: str) -> collections.Counter[str]:
    found = PERCENT_TOKEN.findall(value)
    found += BACKSLASH_TOKEN.findall(value)
    found += BRACE_TOKEN.findall(value)
    return collections.Counter(found)

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", type=Path, required=True)
    ap.add_argument("--output-dir", type=Path, required=True)
    ap.add_argument("--allow-empty", action="store_true")
    args = ap.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    issues, total, translated = [], 0, 0
    with args.input.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        required = {"id", "original", "translation"}
        missing = required - set(reader.fieldnames or [])
        if missing:
            raise SystemExit("CSV missing columns: " + ", ".join(sorted(missing)))
        seen = set()
        for line, row in enumerate(reader, start=2):
            total += 1
            ident = (row.get("id") or "").strip()
            original, translation = row.get("original") or "", row.get("translation") or ""
            if not ident:
                issues.append({"line": line, "id": "", "issue": "empty_id"})
                continue
            if ident in seen:
                issues.append({"line": line, "id": ident, "issue": "duplicate_id"})
            seen.add(ident)
            if not translation.strip():
                issues.append({"line": line, "id": ident, "issue": "missing_translation"})
                continue
            translated += 1
            src_tokens, dst_tokens = tokens(original), tokens(translation)
            if src_tokens != dst_tokens:
                issues.append({"line": line, "id": ident, "issue": "control_token_mismatch",
                               "source_tokens": dict(src_tokens), "translation_tokens": dict(dst_tokens)})
    report = {"total_entries": total, "translated_entries": translated,
              "missing_translations": total-translated, "issues": len(issues),
              "passed": not issues, "allow_empty": args.allow_empty}
    (args.output_dir / "translation_audit.json").write_text(
        json.dumps({"summary": report, "details": issues}, ensure_ascii=False, indent=2) + "\\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    if issues and not (args.allow_empty and all(x["issue"] == "missing_translation" for x in issues)):
        return 2
    return 0

if __name__ == "__main__":
    raise SystemExit(main())

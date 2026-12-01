"""Apply the approved 2026-10-17 assignment change without rebuilding rules.

Only root-labelled las/emancip pieces may change.  Bare character replacement
is forbidden: 放 also occurs in impertinent=放肆, for example.  Ordinary source
resync and Kanji generation use these same functions, including when their
historical input snapshot still contains the superseded assignments.
"""
import argparse
import csv
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SCOPE_PATH = HERE / "reviewed_las_assignment_20261017.json"
SCOPE = json.loads(SCOPE_PATH.read_text(encoding="utf-8"))
ASSIGNMENTS = SCOPE["assignments"]
if SCOPE.get("schema_version") != 1 or ASSIGNMENTS != {
    "las": {"before": "留", "after": "放"},
    "emancip": {"before": "放", "after": "放ᴱ"},
}:
    raise ValueError("Reviewed las assignment scope changed")

FORMAT = "HTML格式_Ruby文字_大小调整_汉字替换"
CSV_NAME = "世界语词根-汉字对应列表_参照2新割当_7791.csv"
RUBY = re.compile(r"<ruby>(.*?)<rt[^>]*>(.*?)</rt></ruby>", re.DOTALL)
BREAK = re.compile(r"<br\s*/?>", re.IGNORECASE)


def approved_value(root, value):
    decision = ASSIGNMENTS[root]
    if value not in (decision["before"], decision["after"]):
        raise ValueError(f"Unexpected {root} assignment: {value!r}")
    return decision["after"]


def migrate_root_map(authority):
    result = dict(authority)
    for root in ASSIGNMENTS:
        if root not in result:
            raise ValueError(f"Missing reviewed root: {root}")
        result[root] = approved_value(root, result[root])
    return result


def migrate_word_pairs(words):
    result = {}
    for key, pairs in words.items():
        result[key] = [
            [root, approved_value(root, value)] if root in ASSIGNMENTS
            else list(pair)
            for pair in pairs for root, value in [pair]
        ]
    return result


def load_formatter(app):
    spec = importlib.util.spec_from_file_location(
        "reviewed_las_formatter", app / "esp_replacement_json_make_module.py",
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    widths = json.loads((app / "app_data/char_widths.json").read_text(encoding="utf-8"))
    return module.output_format, widths


def migrate_payload(payload, formatter, widths):
    """Return a new payload; never mutate source keys, placeholders, or rows."""
    result = {}
    for group, rows in payload.items():
        updated = []
        for row in rows:
            def replace(match):
                spelling = BREAK.sub("", match[2])
                root = spelling.lower()
                if root not in ASSIGNMENTS:
                    return match[0]
                display = approved_value(root, match[1])
                return formatter(spelling, display, FORMAT, widths)
            changed = RUBY.sub(replace, row[1])
            updated.append([row[0], changed, *row[2:]])
        result[group] = updated
    return result


def migrate_csv(raw):
    """Keep every byte outside the two unquoted assignment cells unchanged."""
    text = raw.decode("utf-8")
    result = []
    seen = set()
    for line in text.splitlines(keepends=True):
        body = line.rstrip("\r\n")
        ending = line[len(body):]
        row = next(csv.reader([body]), [])
        if row and row[0] in ASSIGNMENTS:
            root = row[0]
            if root in seen or len(row) != 2 or body != ",".join(row):
                raise ValueError(f"Unexpected reviewed CSV row: {body!r}")
            seen.add(root)
            line = root + "," + approved_value(root, row[1]) + ending
        result.append(line)
    if seen != set(ASSIGNMENTS):
        raise ValueError(f"Reviewed CSV roots missing: {set(ASSIGNMENTS) - seen}")
    return "".join(result).encode("utf-8")


def pure_payload(payload):
    def strip(value):
        value = re.sub(r"<rt[^>]*>.*?</rt>", "", value)
        return value.replace("<ruby>", "").replace("</ruby>", "")
    return {group: [[row[0], strip(row[1]), *row[2:]] for row in rows]
            for group, rows in payload.items()}


def _bytes(value):
    return json.dumps(value, ensure_ascii=False).encode("utf-8")


def atomic_bytes(path, raw):
    temporary = path.with_name(path.name + ".tmp_las_assignment")
    with temporary.open("wb") as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    temporary.replace(path)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--write", action="store_true")
    action.add_argument("--check", action="store_true")
    parser.add_argument("--report", type=Path)
    args = parser.parse_args(argv)
    pending, report = [], []
    for language in ("JA", "ZH", "KO"):
        app = ROOT / ("Esperanto-Kanji-Ruby-" + language)
        formatter, widths = load_formatter(app)
        path = app / "app_data/置換リスト_漢字.json"
        before = path.read_bytes()
        data = json.loads(before)
        updated = migrate_payload(data, formatter, widths)
        after = _bytes(updated)
        changed_rows = {group: sum(a != b for a, b in zip(rows, updated[group]))
                        for group, rows in data.items()}
        pending.append((path, before, after))
        report.append({"path": path.relative_to(ROOT).as_posix(), "changed_rows": changed_rows})
        path = app / "app_data" / CSV_NAME
        before = path.read_bytes()
        pending.append((path, before, migrate_csv(before)))
        if language == "JA":
            expected_pure = _bytes(pure_payload(updated))
    path = HERE / "out/kanji_root.csv"
    before = path.read_bytes()
    pending.append((path, before, migrate_csv(before)))
    path = HERE / "out/word_kanji.json"
    before = path.read_bytes()
    pending.append((path, before, _bytes(migrate_word_pairs(json.loads(before)))))
    pure_path = ROOT / "Esperanto-Kanji-Ruby-JA/app_data/置換リスト_漢字_純粋置換.json"
    pending.append((pure_path, pure_path.read_bytes(), expected_pure))
    changes = [path for path, before, after in pending if before != after]
    if args.check and changes:
        raise SystemExit("Reviewed las assignments are stale: " + ", ".join(
            path.relative_to(ROOT).as_posix() for path in changes))
    if args.write:
        # All data was validated before the first mutation.  Use the canonical
        # pure derivation script, and prove it matches the expected projection.
        for path, before, after in pending:
            if path != pure_path and before != after:
                atomic_bytes(path, after)
        subprocess.run([sys.executable, str(HERE / "derive_pure_kanji.py")], check=True)
        if pure_path.read_bytes() != expected_pure:
            raise ValueError("Canonical pure derivation differs from reviewed HTML")
    output = {
        "scope_sha256": hashlib.sha256(SCOPE_PATH.read_bytes()).hexdigest(),
        "write": args.write, "changed_files": len(changes), "payloads": report,
        "files": [{"path": path.relative_to(ROOT).as_posix(),
                   "before_sha256": hashlib.sha256(before).hexdigest(),
                   "after_sha256": hashlib.sha256(after).hexdigest(),
                   "bytes_before": len(before), "bytes_after": len(after)}
                  for path, before, after in pending],
    }
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(json.dumps(output, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"changed_files": len(changes), "checked_files": len(pending),
                      "mode": "write" if args.write else "check"}))


if __name__ == "__main__":
    main()

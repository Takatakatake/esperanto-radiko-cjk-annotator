"""Current Japanese headwords for sugar cane and saccharides.

Only exact annotated headwords receive the long definitions. Established
short compound annotations, root boundaries and the legacy data are kept.
"""
import argparse
import csv
import json
from pathlib import Path
import re

from reviewed_las_assignment import BREAK, RUBY, atomic_bytes, load_formatter

HERE = Path(__file__).resolve().parent
SCOPE = json.loads((HERE / "reviewed_engineer_saccharide_20261212.json").read_bytes())
GLOSSES = SCOPE["annotations_ja"]
OLD = {"sakar": "糖", "sakarid": "糖類"}
HEAD = re.compile(r"(sakarid|sakar)(?:oj?n?)?", re.I)
ROOT_CSV = "エスペラント語根-日本語訳ルビ対応リスト.csv"
RUBY_JSON = "置換リスト_ルビ.json"
FORMAT = "HTML格式_Ruby文字_大小调整"


def gloss(root, before):
    if before not in (OLD[root], GLOSSES[root]):
        raise ValueError(f"Unexpected {root} gloss {before!r}")
    return GLOSSES[root]


def update_csv(raw):
    lines = []
    seen = set()
    for line in raw.decode("utf-8").splitlines(keepends=True):
        body = line.rstrip("\r\n")
        cells = next(csv.reader([body]), [])
        if cells and cells[0] in GLOSSES:
            root, old = cells
            if root in seen:
                raise ValueError("Duplicate " + root)
            seen.add(root)
            line = root + "," + gloss(root, old) + line[len(body):]
        lines.append(line)
    if "sakar" not in seen:
        raise ValueError("Missing sakar")
    if "sakarid" not in seen:
        # The downloadable root table originally had only sakar.
        ending = "\r\n" if b"\r\n" in raw else "\n"
        if lines and not lines[-1].endswith(("\n", "\r")):
            lines[-1] += ending
        lines.append("sakarid," + GLOSSES["sakarid"] + ending)
    return "".join(lines).encode("utf-8")


def update_payload(obj, formatter, widths):
    global_rows, = [rows for name, rows in obj.items() if "replacements_final_list" in name]
    local_rows, = [rows for name, rows in obj.items() if "localized_string" in name]
    for rows in (global_rows, local_rows):
        for row in rows:
            match = HEAD.fullmatch(row[0].strip())
            if not match:
                continue
            root = match[1].lower()
            part, = RUBY.finditer(row[1])
            spelling = BREAK.sub("", part[1])
            if spelling.lower() != root:
                raise ValueError(f"Unexpected headword decomposition: {row}")
            note = gloss(root, BREAK.sub("", part[2]))
            new = formatter(spelling, note, FORMAT, widths)
            row[1] = row[1][:part.start()] + new + row[1][part.end():]

    return obj


def transform(name, raw, formatter, widths):
    if name in (ROOT_CSV, "anno_root_ja.csv"):
        return update_csv(raw)
    obj = json.loads(raw)
    if name == RUBY_JSON:
        update_payload(obj, formatter, widths)
    else:
        for root in GLOSSES:
            parts = obj[root]
            if len(parts) != 1 or parts[0][0] != root:
                raise ValueError(f"Unexpected Japanese word annotation for {root}: {parts}")
            parts[0][1] = gloss(root, parts[0][1])
    return json.dumps(obj, ensure_ascii=False).encode("utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args()
    app = HERE.parent / "Esperanto-Kanji-Ruby-JA"
    formatter, widths = load_formatter(app)
    paths = [app / "app_data" / name for name in (ROOT_CSV, RUBY_JSON, "word_anno.json")]
    paths += [HERE / "out" / name for name in ("anno_root_ja.csv", "word_anno_ja.json")]
    for path in paths:
        raw = path.read_bytes()
        result = transform(path.name, raw, formatter, widths)
        if raw != result:
            if not args.write:
                raise ValueError(f"Stale Japanese headword glosses: {path}")
            atomic_bytes(path, result)


if __name__ == "__main__":
    main()

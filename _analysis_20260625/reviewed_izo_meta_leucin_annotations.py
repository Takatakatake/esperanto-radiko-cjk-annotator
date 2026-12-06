"""Keep the three Japanese headword glosses distinct from context-specific readings."""
import argparse
import csv
import json
from pathlib import Path
import re

from reviewed_las_assignment import BREAK, RUBY, atomic_bytes, load_formatter

HERE = Path(__file__).resolve().parent
GLOSSES = {
    "izo": ("等", "【接頭】等しい・同じ。化学では異性体を示す"),
    "meta": ("後・超", "【接頭】対象を包括する・その範囲を越える。化学ではメタ位などを示す"),
    "leŭcin": ("ロイシン", "【化】ロイシン（必須アミノ酸）"),
}
HEAD = re.compile(r"(izo|meta|leŭcin)(?:ojn?|on?)?", re.I)
ROOT_CSV = "エスペラント語根-日本語訳ルビ対応リスト.csv"
RUBY_JSON = "置換リスト_ルビ.json"
FORMAT = "HTML格式_Ruby文字_大小调整"


def gloss(root, value, edition):
    before, after = GLOSSES[root]
    if value not in (before, after):
        raise ValueError(f"Unexpected {root} annotation: {value!r}")
    return before if edition == "legacy" else after


def transform(name, raw, edition, formatter, widths):
    if name in (ROOT_CSV, "anno_root_ja.csv"):
        lines = []
        seen = set()
        for line in raw.decode("utf-8").splitlines(keepends=True):
            body = line.rstrip("\r\n")
            cells = next(csv.reader([body]), [])
            if cells and cells[0] in GLOSSES:
                root, old = cells
                line = root + "," + gloss(root, old, edition) + line[len(body):]
                seen.add(root)
            lines.append(line)
        if seen != set(GLOSSES):
            raise ValueError(f"Missing Japanese CSV roots in {name}")
        return "".join(lines).encode("utf-8")

    obj = json.loads(raw)
    if name == RUBY_JSON:
        for rows in obj.values():
            for row in rows:
                key = row[0].strip()
                head = HEAD.fullmatch(key)
                if not head or key == "METa":  # Explicit dictionary abbreviation.
                    continue
                root = head[1].lower()
                matches = list(RUBY.finditer(row[1]))
                if len(matches) != 1 or BREAK.sub("", matches[0][1]).lower() != root:
                    raise ValueError(f"Unexpected headword decomposition: {row}")
                match = matches[0]
                spelling = BREAK.sub("", match[1])
                new = formatter(spelling, gloss(root, BREAK.sub("", match[2]), edition), FORMAT, widths)
                row[1] = row[1][:match.start()] + new + row[1][match.end():]
    else:
        for root in GLOSSES:
            parts = obj[root]
            if len(parts) != 1 or parts[0][0] != root:
                raise ValueError(f"Unexpected Japanese word annotation for {root}: {parts}")
            parts[0][1] = gloss(root, parts[0][1], edition)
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
        result = transform(path.name, raw, "current", formatter, widths)
        if raw != result:
            if not args.write:
                raise ValueError(f"Stale Japanese headword glosses: {path}")
            atomic_bytes(path, result)


if __name__ == "__main__":
    main()

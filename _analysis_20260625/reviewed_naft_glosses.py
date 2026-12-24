"""Keep both PIV senses in the current Japanese naft note, including its compounds."""
import argparse
import json
from pathlib import Path

from reviewed_las_assignment import BREAK, RUBY, atomic_bytes, load_formatter

HERE = Path(__file__).resolve().parent
APP = HERE.parent / "Esperanto-Kanji-Ruby-JA"
NOTE = "原油・ナフタレンの略"
ACCEPTED = {"ナフサ", "[化]ナフサ", NOTE}


def update_csv(raw):
    lines = raw.splitlines(keepends=True)
    pos, = [i for i, line in enumerate(lines) if line.startswith(b"naft,")]
    body = lines[pos].rstrip(b"\r\n")
    if body.decode("utf8").split(",", 1)[1] not in ACCEPTED:
        raise ValueError("Unexpected naft note in CSV")
    lines[pos] = ("naft," + NOTE).encode() + lines[pos][len(body):]
    return b"".join(lines)


def update_words(obj):
    for key, pairs in obj.items():
        for pair in pairs:
            if pair[0] == "naft":
                if pair[1] not in ACCEPTED:
                    raise ValueError("Unexpected naft note in " + key)
                pair[1] = NOTE


def update_ruby(obj, formatter, widths):
    def reviewed(m):
        spelling = BREAK.sub("", m[1])
        if spelling.lower() != "naft":
            return m[0]
        if BREAK.sub("", m[2]) not in ACCEPTED:
            raise ValueError(f"Unexpected naft annotation {m[0]}")
        return formatter(spelling, NOTE, "HTML格式_Ruby文字_大小调整", widths)

    for rows in obj.values():
        for row in rows:
            if "naft" in row[0].lower():
                row[1] = RUBY.sub(reviewed, row[1])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args()

    def apply(path, transform):
        raw = path.read_bytes()
        if path.suffix == ".csv":
            new = transform(raw)
        else:
            data = json.loads(raw)
            transform(data)
            new = json.dumps(data, ensure_ascii=False).encode()
        if raw == new:
            return
        if args.check:
            raise ValueError(f"Stale naft gloss in {path}")
        atomic_bytes(path, new)

    data = APP / "app_data"
    formatter, widths = load_formatter(APP)
    apply(data / "エスペラント語根-日本語訳ルビ対応リスト.csv", update_csv)
    apply(HERE / "out/anno_root_ja.csv", update_csv)
    apply(data / "word_anno.json", update_words)
    apply(HERE / "out/word_anno_ja.json", update_words)
    apply(data / "置換リスト_ルビ.json", lambda obj: update_ruby(obj, formatter, widths))


if __name__ == "__main__":
    main()

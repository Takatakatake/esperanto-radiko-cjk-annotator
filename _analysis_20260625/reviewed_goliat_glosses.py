"""Retain the personal name and include the beetle sense of goliat in current glosses."""
import argparse
import json
from pathlib import Path

from reviewed_las_assignment import BREAK, RUBY, atomic_bytes, load_formatter

HERE = Path(__file__).resolve().parent
APPROVED = json.loads((HERE / "reviewed_antlion_four_20261220.json").read_bytes())["goliat_glosses"]
GLOSSES = {
    "JA": ("ゴリアテ", APPROVED["JA"], "エスペラント語根-日本語訳ルビ対応リスト.csv"),
    "ZH": ("歌利亚", APPROVED["ZH"], "世界语词根-中文注释对应列表.csv"),
    "KO": ("골리앗", APPROVED["KO"], "에스페란토 어근-한국어 번역 루비 대응 목록.csv"),
}


def reviewed(note, lang):
    old, new, _ = GLOSSES[lang]
    if note not in (old, new):
        raise ValueError(f"Unexpected {lang} goliat gloss {note!r}")
    return new


def update_ruby(obj, lang, formatter, widths):
    for name, rows in obj.items():
        if "final_list" not in name and "localized_string" not in name:
            continue
        matches = 0
        for row in rows:
            if row[0].strip().lower() not in {"goliat", "goliato", "goliaton", "goliatoj", "goliatojn"}:
                continue
            part, = RUBY.finditer(row[1])
            spelling = BREAK.sub("", part[1])
            if spelling.lower() != "goliat":
                raise ValueError(f"Unexpected goliat spelling {spelling!r}")
            gloss = reviewed(BREAK.sub("", part[2]), lang)
            rendered = formatter(spelling, gloss, "HTML格式_Ruby文字_大小调整", widths)
            row[1] = row[1][:part.start()] + rendered + row[1][part.end():]
            matches += 1
        if matches != (15 if "final_list" in name else 3):
            raise ValueError(f"Unexpected {name} goliat count {matches}")


def update_words(obj, lang):
    pair, = obj["goliat"]
    if pair[0] != "goliat":
        raise ValueError(f"Unexpected {lang} goliat entry {pair}")
    pair[1] = reviewed(pair[1], lang)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args()

    def update(path, result):
        if result != path.read_bytes():
            if args.check:
                raise ValueError(f"Stale goliat gloss in {path}")
            atomic_bytes(path, result)

    def json_bytes(obj):
        return json.dumps(obj, ensure_ascii=False).encode("utf8")

    out = HERE / "out"
    table = out / "_anno_jck_table.json"
    if table.exists():
        notes = json.loads(table.read_bytes())
    for lang, (_, new, csv_name) in GLOSSES.items():
        app = HERE.parent / f"Esperanto-Kanji-Ruby-{lang}"
        data = app / "app_data"
        for path in (data / csv_name, out / f"anno_root_{lang.lower()}.csv"):
            raw = path.read_bytes()
            entry, = (row for row in raw.splitlines() if row.startswith(b"goliat,"))
            reviewed(entry.decode("utf8").split(",", 1)[1], lang)
            update(path, raw.replace(entry, f"goliat,{new}".encode("utf8"), 1))
        for path in (data / "word_anno.json", out / f"word_anno_{lang.lower()}.json"):
            words = json.loads(path.read_bytes())
            update_words(words, lang)
            update(path, json_bytes(words))
        if table.exists():
            notes["goliat"][lang.lower()] = reviewed(notes["goliat"][lang.lower()], lang)
        path = data / "置換リスト_ルビ.json"
        obj = json.loads(path.read_bytes())
        update_ruby(obj, lang, *load_formatter(app))
        update(path, json_bytes(obj))
        del obj
    if table.exists():
        update(table, json_bytes(notes))
    source = out / "_word_anno_ja_pn.json"
    if source.exists():
        words = json.loads(source.read_bytes())
        update_words(words, "JA")
        update(source, json_bytes(words))


if __name__ == "__main__":
    main()

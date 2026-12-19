"""Keep the Cynosurus gloss consistent in the current Japanese, Chinese and Korean tables."""
import argparse
import json
from pathlib import Path

from reviewed_las_assignment import BREAK, RUBY, atomic_bytes, load_formatter

HERE = Path(__file__).resolve().parent
GLOSSES = {
    "JA": ("オオカニツリ属", "クシガヤ属", "エスペラント語根-日本語訳ルビ対応リスト.csv"),
    "ZH": ("狗尾草属", "洋狗尾草属", "世界语词根-中文注释对应列表.csv"),
    "KO": ("개꼬리풀속", "빗살새속", "에스페란토 어근-한국어 번역 루비 대응 목록.csv"),
}


def reviewed(note, lang):
    old, new, _ = GLOSSES[lang]
    if note not in (old, new):
        raise ValueError(f"Unexpected {lang} cinozur gloss {note!r}")
    return new


def update_ruby(obj, lang, formatter, widths):
    for name, rows in obj.items():
        if "final_list" not in name and "localized_string" not in name:
            continue
        matches = 0
        for row in rows:
            if row[0].strip().lower() != "cinozur":
                continue
            part, = RUBY.finditer(row[1])
            spelling = BREAK.sub("", part[1])
            if spelling.lower() != "cinozur":
                raise ValueError(f"Unexpected cinozur spelling {spelling!r}")
            gloss = reviewed(BREAK.sub("", part[2]), lang)
            rendered = formatter(spelling, gloss, "HTML格式_Ruby文字_大小调整", widths)
            row[1] = row[1][:part.start()] + rendered + row[1][part.end():]
            matches += 1
        if matches != 3:
            raise ValueError(f"Unexpected {name} cinozur count {matches}")


def update_words(obj, lang):
    pair, = obj["cinozur"]
    if pair[0] != "cinozur":
        raise ValueError(f"Unexpected {lang} cinozur entry {pair}")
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
                raise ValueError(f"Stale cinozur gloss in {path}")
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
            entry, = (row for row in raw.splitlines() if row.startswith(b"cinozur,"))
            reviewed(entry.decode("utf8").split(",")[1], lang)
            update(path, raw.replace(entry, f"cinozur,{new}".encode("utf8"), 1))
        for path in (data / "word_anno.json", out / f"word_anno_{lang.lower()}.json"):
            words = json.loads(path.read_bytes())
            update_words(words, lang)
            update(path, json_bytes(words))
        if table.exists():
            notes["cinozur"][lang.lower()] = reviewed(notes["cinozur"][lang.lower()], lang)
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

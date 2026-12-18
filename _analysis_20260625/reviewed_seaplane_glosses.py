"""Repair only the wing-surface sense of plan in current seaplane words."""
import argparse
import json
from pathlib import Path

from reviewed_las_assignment import BREAK, RUBY, atomic_bytes, load_formatter

HERE = Path(__file__).resolve().parent
GLOSSES = {"JA": ("計画", "翼面"), "ZH": ("计划", "翼面"), "KO": ("계획", "날개면")}
WORDS = {"hidr/o/plan", "hidr/o/aer/o/plan"}
STEMS = {key.replace("/", "") for key in WORDS}


def update_words(obj, language):
    for key in WORDS:
        parts = obj[key]
        if [part[0] for part in parts] != key.split("/") or parts[-1][1] not in GLOSSES[language]:
            raise ValueError(f"Unexpected plan in {language} {key}: {parts}")
        parts[-1][1] = GLOSSES[language][1]


def update_ruby(obj, language, formatter, widths):
    rows, = (rows for group, rows in obj.items() if "replacements_final_list" in group)
    seen = set()
    for row in rows:
        stem = row[0].strip().lower()
        if stem not in STEMS:
            continue
        labels = list(RUBY.finditer(row[1]))
        last = labels[-1]
        base = BREAK.sub("", last[1])
        if (base.lower() != "plan" or BREAK.sub("", last[2]) not in GLOSSES[language]
                or (BREAK.sub("", labels[0][1])).lower() != "hidr"):
            raise ValueError(f"Unexpected seaplane rendering: {row}")
        if BREAK.sub("", last[2]) != GLOSSES[language][1]:
            replacement = formatter(base, GLOSSES[language][1], "HTML格式_Ruby文字_大小调整", widths)
            row[1] = row[1][:last.start()] + replacement + row[1][last.end():]
        seen.add(stem)
    if seen != STEMS:
        raise ValueError(f"Missing seaplane forms: {STEMS - seen}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args()

    def update(path, transform, *params):
        raw = path.read_bytes()
        data = json.loads(raw)
        transform(data, *params)
        result = json.dumps(data, ensure_ascii=False).encode("utf8")
        if result != raw:
            if args.check:
                raise ValueError(f"Stale seaplane gloss in {path}")
            atomic_bytes(path, result)

    for lang in GLOSSES:
        app = HERE.parent / f"Esperanto-Kanji-Ruby-{lang}"
        data = app / "app_data"
        update(data / "置換リスト_ルビ.json", update_ruby, lang, *load_formatter(app))
        update(data / "word_anno.json", update_words, lang)
        update(HERE / "out" / f"word_anno_{lang.lower()}.json", update_words, lang)


if __name__ == "__main__":
    main()

"""Use the intended readings for the reviewed words, preserving separate roots."""
import argparse
import json
from pathlib import Path

from reviewed_short16_20261228 import protect_mikoriz
from reviewed_las_assignment import atomic_bytes, load_formatter, RUBY, BREAK

FORMAT = "HTML格式_Ruby文字_大小调整"
LANGUAGES = ("JA", "ZH", "KO")
# Each new marked term takes priority over its shorter substrings, exactly
# as in the marked kanji dictionary. Standalone fon, fil, it, io etc. stay put.
MARKED = {
    "dakriocistit": ("涙嚢炎", "泪囊炎", "눈물주머니염"),
    "bibliofili": ("愛書趣味", "爱书", "애서 취미"),
    "bibliofil": ("愛書家", "爱书人", "애서가"),
    "dodekafoni": ("十二音技法", "十二音技法", "12음기법"),
    "dodekafon": ("十二音", "十二音", "십이음"),
    "telefoni": ("電話通信", "电话通信", "전화 통신"),
    "dekalog": ("十戒", "十诫", "십계명"),
}
SENSES = {
    "dodekafoni": ("fon", ("背景", "背景", "배경"), ("音", "音", "음")),
    "bibliofili": ("bibli", ("聖書", "圣经", "성서"), ("書物", "书", "책")),
    "dekalog": ("log", ("言", "言", "말"), ("戒め", "诫", "계명")),
}
SENSES["dodekafonism"] = SENSES["dodekafoni"]
SENSES["bibliofil"] = SENSES["bibliofili"]


def forms(stem):
    return stem, stem.upper(), stem.capitalize()


def update_ruby(payload, lang, formatter, widths):
    index = LANGUAGES.index(lang)
    ordinary, = (v for k, v in payload.items() if "final_list" in k)
    local, = (v for k, v in payload.items() if "localized_string" in k)
    active = {" psikiatrio ": "psikiatri", " psikiatria ": "psikiatri", " teozofio ": "teozofi"}
    atoms = {r[0]: r[1] for r in ordinary if r[0] in active.values()}
    for row in ordinary:
        key = row[0].lower()
        if key in SENSES:
            part, old, new = SENSES[key]

            def replace(m):
                if m[1].lower() != part:
                    return m[0]
                prior = BREAK.sub("", m[2])
                if prior not in (old[index], new[index]):
                    raise ValueError(f"Unexpected {lang} sense in {row}")
                return formatter(m[1], new[index], FORMAT, widths)

            row[1] = RUBY.sub(replace, row[1])
        elif row[0] in active:
            row[1] = " " + atoms[active[key]] + row[0][-2:]
    protect_mikoriz(ordinary)
    # telefoni in verbal use retains the existing telephone reading.
    # The more specific communication sense requires a nominal ending.
    added = []
    for word in forms("telefoni"):
        label = formatter(word, MARKED["telefoni"][index], FORMAT, widths)
        for ending in ("o", "on", "oj", "ojn", "a", "an", "aj", "ajn", "e"):
            suffix = ending.upper() if word.isupper() else ending
            added.append([f" {word}{suffix} ", f" {label}{suffix} ", f" $S16T{len(added):05d}$ "])
    keys, tokens = ({r[j] for r in added} for j in (0, 2))
    present = [r for r in ordinary if r[0] in keys or r[2] in tokens]
    if present and present != added:
        raise ValueError(f"Conflicting telephone glosses: {present}")
    if not present:
        ordinary[3:3] = added
    for i, (stem, gloss) in enumerate(MARKED.items()):
        additions = [[s, formatter(s, gloss[index], FORMAT, widths), f"@91{3*i + j:06d}@"]
                     for j, s in enumerate(forms(stem))]
        reserved = {r[2] for r in additions}
        present = [r for r in local if r[0].lower() == stem or r[2] in reserved]
        if present and present != additions:
            raise ValueError(f"Conflicting {stem} glosses: {present}")
        if not present:
            position = next(j for j, row in enumerate(local) if row[0].lower() in stem)
            local[position:position] = additions


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    flag = parser.add_mutually_exclusive_group(required=True)
    flag.add_argument("--check", action="store_true")
    flag.add_argument("--write", action="store_true")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    for lang in LANGUAGES:
        path = root / f"Esperanto-Kanji-Ruby-{lang}" / "app_data/置換リスト_ルビ.json"
        before = path.read_bytes()
        obj = json.loads(before)
        update_ruby(obj, lang, *load_formatter(path.parents[1]))
        rendered = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        if rendered != before:
            if args.check:
                raise ValueError(f"Stale glossary in {path}")
            atomic_bytes(path, rendered)
        del obj, rendered, before


if __name__ == "__main__":
    main()

"""Keep marked nouns and their homographs distinct in current ruby data."""
import argparse
import json
from pathlib import Path
import re

from reviewed_las_assignment import BREAK, RUBY, atomic_bytes, load_formatter
from reviewed_goliat_glosses import GLOSSES as SOURCES

HERE = Path(__file__).resolve().parent
APPROVED = json.loads((HERE / "reviewed_kokolit_four_20261220.json").read_bytes())["glosses"]
PREVIOUS = {
    "JA": {"kokolit": "円石", "anakardi": "カシューナット", "trap": "トラピスト", "baŝo": "芭蕉"},
    "ZH": {"kokolit": "颗石", "anakardi": "腰果", "trap": "特拉普派", "baŝo": "松尾芭蕉"},
    "KO": {"kokolit": "코콜리스", "anakardi": "캐슈", "trap": "트라피스트", "baŝo": "마쓰오 바쇼"},
}
RUBY_FORMAT = "HTML格式_Ruby文字_大小调整"


def csv_value(lang, root, old):
    glosses = APPROVED[lang]
    note = glosses[root]
    if root in {"trap", "baŝo"}:
        note += ("・" if lang == "JA" else "·") + glosses[root.capitalize()]
    if old not in (PREVIOUS[lang][root], note):
        raise ValueError(f"Unexpected {lang} {root} gloss {old!r}")
    return note


def update_ruby(obj, lang, formatter, widths):
    notes = APPROVED[lang]
    for group, rows in obj.items():
        local = "localized_string" in group
        if not local and "final_list" not in group:
            continue
        # Keep trap/an and baŝ/o, along with explicitly split contexts.
        for row in rows:
            word = row[0].strip()
            if not re.fullmatch(r"kokolit(?:ul)?|anakardi(?:ac(?:oj)?)?|(?:trap|baŝo)oj?n?", word, re.I):
                continue
            atom = RUBY.search(row[1])
            if not atom:
                continue
            spelling = BREAK.sub("", atom[1])
            root = spelling.lower()
            if root not in PREVIOUS[lang]:
                continue
            key = spelling.capitalize() if root in {"trap", "baŝo"} and spelling[0].isupper() else root
            note = notes[key]
            old = BREAK.sub("", atom[2])
            if old not in {note, PREVIOUS[lang][root], csv_value(lang, root, PREVIOUS[lang][root])}:
                raise ValueError((lang, row))
            if note != old:
                item = formatter(spelling, note, RUBY_FORMAT, widths)
                row[1] = row[1][:atom.start()] + item + row[1][atom.end():]


def update_csv(raw, lang):
    rows = raw.splitlines(keepends=True)
    seen = set()
    for i, row in enumerate(rows):
        body = row.rstrip(b"\r\n")
        word, _, value = body.decode("utf8").partition(",")
        if word in PREVIOUS[lang]:
            if word in seen:
                raise ValueError(f"Duplicate {word}")
            seen.add(word)
            gloss = csv_value(lang, word, value)
            rows[i] = f"{word},{gloss}".encode("utf8") + row[len(body):]
    if seen != PREVIOUS[lang].keys():
        raise ValueError(f"Missing {lang} annotation")
    return b"".join(rows)


def update_words(obj, lang):
    for key in ("trap", "baŝo", "kokolit", "kokolit/ul", "anakardi"):
        if key not in obj:
            continue
        root, value = obj[key][0]
        if root != key.partition("/")[0] or value not in (
                PREVIOUS[lang][root], APPROVED[lang][root],
                csv_value(lang, root, PREVIOUS[lang][root])):
            raise ValueError((key, obj[key]))
        obj[key][0][1] = APPROVED[lang][root]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args()

    def update(path, result):
        if result != path.read_bytes():
            if args.check:
                raise ValueError(f"Stale glosses in {path}")
            atomic_bytes(path, result)

    def json_bytes(obj):
        return json.dumps(obj, ensure_ascii=False).encode("utf8")

    out = HERE / "out"
    table = out / "_anno_jck_table.json"
    if table.exists():
        notes = json.loads(table.read_bytes())
    for lang, roots in APPROVED.items():
        app = HERE.parent / f"Esperanto-Kanji-Ruby-{lang}"
        data = app / "app_data"
        for path in (data / SOURCES[lang][2], out / f"anno_root_{lang.lower()}.csv"):
            update(path, update_csv(path.read_bytes(), lang))
        for path in (data / "word_anno.json", out / f"word_anno_{lang.lower()}.json"):
            words = json.loads(path.read_bytes())
            update_words(words, lang)
            update(path, json_bytes(words))
        if table.exists():
            for root in PREVIOUS[lang]:
                row = notes.setdefault(root, {})
                row[lang.lower()] = csv_value(lang, root, row.get(lang.lower()))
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

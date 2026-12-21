"""Correct three domain-specific readings in the current edition.

Only the full stems receive independent localized labels. Explicitly marked
formi, form, il, at, in, elektrod and dinamism keep their usual senses.
"""
import argparse
import csv
import json
from pathlib import Path

from reviewed_goliat_glosses import GLOSSES as SOURCES
from reviewed_las_assignment import BREAK, RUBY, atomic_bytes, load_formatter

HERE = Path(__file__).resolve().parent
APPROVED = json.loads((HERE / "reviewed_formi_nine_20261221.json").read_bytes())["glosses"]
RUBY_FORMAT = "HTML格式_Ruby文字_大小调整"
SPLITS = {"formiat": "form/i/at", "formiil": "form/i/il", "elektrodinamism": "elektr/o/dinam/ism"}
NOTES = {
    "JA": {"formiat": ("ギ酸", "塩"), "formiil": ("ホルミル", "基"),
           "elektrodinamism": ("電気", "力", "学")},
    "ZH": {"formiat": ("甲酸", "盐"), "formiil": ("甲酰", "基"),
           "elektrodinamism": ("电", "动力", "学")},
    "KO": {"formiat": ("개미산", "염"), "formiil": ("포르밀", "기"),
           "elektrodinamism": ("전기", "역", "학")},
}


def update_words(words, lang):
    for stem, split in SPLITS.items():
        pairs = words[split]
        if [label for label, _ in pairs] != split.split("/"):
            raise ValueError(f"Unexpected decomposition of {split}")
        for pair, note in zip([pairs[0], *pairs[2:]], NOTES[lang][stem], strict=True):
            pair[1] = note
        gloss = APPROVED[lang][stem]
        words[stem] = [[stem, gloss]]


def update_csv(raw, lang):
    rows = {r[0]: r[1] for r in csv.reader(raw.decode("utf-8-sig").splitlines()) if len(r) == 2}
    ending = b"\r\n" if b"\r\n" in raw else b"\n"
    for stem, note in APPROVED[lang].items():
        if stem in rows:
            if rows[stem] != note:
                raise ValueError((lang, stem, rows[stem]))
            continue
        if not raw.endswith(b"\n"):
            raw += ending
        raw += f"{stem},{note}".encode() + ending
    return raw


def update_ruby(obj, lang, formatter, widths):
    def ruby(spelling, note):
        return formatter(spelling, note, RUBY_FORMAT, widths)

    for group, rows in obj.items():
        if "final_list" in group:
            for row in rows:
                stem = row[0].lower()
                if stem not in SPLITS:
                    continue
                notes = NOTES[lang][stem]
                fragments = list(RUBY.finditer(row[1]))
                components = [BREAK.sub("", m[1]) for m in fragments]
                if len(components) == 2 and stem == "elektrodinamism":
                    notes = (notes[0], notes[1] + notes[2])
                labels = SPLITS[stem].split("/")
                labels.pop(1)  # The connecting i or o has no annotation.
                if len(components) == 2 and stem == "elektrodinamism":
                    labels = ["elektr", "dinamism"]
                if [piece.lower() for piece in components] != labels:
                    raise ValueError((lang, row))
                iterator = iter([ruby(spelling, note) for spelling, note in zip(components, notes, strict=True)])
                row[1] = RUBY.sub(lambda _match: next(iterator), row[1])
        elif "localized_string" in group:
            # Existing slots and ordering must remain stable. Prepend missing
            # full roots so the shorter botanical and grammatical senses cannot win.
            existing = {row[0]: row for row in rows}
            used = {row[2] for row in rows}
            extra = []
            for stem, note in APPROVED[lang].items():
                for spelling in (stem, stem.upper(), stem.capitalize()):
                    rendered = ruby(spelling, note)
                    if spelling in existing:
                        existing[spelling][1] = rendered
                        continue
                    token = f"@83{len(extra):06d}@"
                    if token in used:
                        raise ValueError(f"Occupied localized token {token}")
                    extra.append([spelling, rendered, token])
            rows[:0] = extra


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--write", action="store_true")
    action.add_argument("--check", action="store_true")
    args = parser.parse_args()

    def update(path, obj):
        result = obj if isinstance(obj, bytes) else json.dumps(obj, ensure_ascii=False).encode("utf8")
        if result != path.read_bytes():
            if args.check:
                raise ValueError(f"Stale glosses in {path}")
            atomic_bytes(path, result)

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
            update(path, words)
        if table.exists():
            for stem, note in roots.items():
                notes.setdefault(stem, {})[lang.lower()] = note
        path = data / "置換リスト_ルビ.json"
        obj = json.loads(path.read_bytes())
        update_ruby(obj, lang, *load_formatter(app))
        update(path, obj)
        del obj
    if table.exists():
        update(table, notes)
    source = out / "_word_anno_ja_pn.json"
    if source.exists():
        words = json.loads(source.read_bytes())
        update_words(words, "JA")
        update(source, words)


if __name__ == "__main__":
    main()

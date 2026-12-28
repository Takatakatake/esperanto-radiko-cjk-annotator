"""Use the intended readings for the reviewed words, preserving separate roots."""
import argparse
import json
from pathlib import Path

from reviewed_las_assignment import atomic_bytes, load_formatter, RUBY, BREAK

FORMAT = "HTML格式_Ruby文字_大小调整"
LANGUAGES = ("JA", "ZH", "KO")
# In @bi@ the kanji table selects the life sense. This concise gloss
# retains the existing "two" reading as well. Ordinary bi is unchanged.
MARKED_BI = ("生・二", "生·二", "생명·둘")


def update_ruby(payload, lang, formatter, widths):
    index = LANGUAGES.index(lang)
    local, = (v for k, v in payload.items() if "localized_string" in k)
    seen = set()
    for row in local:
        if row[0].lower() != "bi":
            continue
        m = RUBY.fullmatch(row[1])
        if not m or m[1] != row[0] or BREAK.sub("", m[2]) not in (
                ("二", "二", "이")[index], MARKED_BI[index]):
            raise ValueError(f"Unexpected bi gloss: {row}")
        seen.add(row[0])
        row[1] = formatter(row[0], MARKED_BI[index], FORMAT, widths)
    if seen != {"bi", "Bi", "BI"}:
        raise ValueError(f"Incomplete marked bi rows: {seen}")
    # Use the ordinary organism gloss only for the longer biont stem.
    # Keep biontologi ahead of it, and the future participle ont below it.
    entries = biont_rows(lang, formatter, widths)
    codes = {row[2] for row in entries}
    existing = [row for row in local if row[0].lower() == "biont" or row[2] in codes]
    if existing and existing != entries:
        raise ValueError("Unexpected biont glosses")
    if not existing:
        position = next(i for i, row in enumerate(local) if row[0].lower() in "biont")
        local[position:position] = entries


def biont_rows(lang, formatter, widths):
    gloss = ("生物体", "生物体", "생물체")[LANGUAGES.index(lang)]
    return [[form, formatter(form, gloss, FORMAT, widths), f"@94{i:06d}@"]
            for i, form in enumerate(("biont", "BIONT", "Biont"))]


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

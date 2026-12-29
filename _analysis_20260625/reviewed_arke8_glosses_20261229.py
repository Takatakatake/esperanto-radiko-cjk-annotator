"""Use the intended readings for the reviewed words, preserving separate roots."""
import argparse
import json
from pathlib import Path

from reviewed_las_assignment import atomic_bytes, load_formatter

FORMAT = "HTML格式_Ruby文字_大小调整"
LANGUAGES = ("JA", "ZH", "KO")
GLOSSES = ("古細菌", "古菌", "고세균")


def update_ruby(payload, lang, formatter, widths):
    # Mirror the three already bounded kanji readings of arkeoj.
    # An unbounded arke, arkeojn, a marked stem and the legacy data
    # must keep the earlier glosses.
    gloss = GLOSSES[LANGUAGES.index(lang)]
    ordinary, = (v for k, v in payload.items() if "replacements_final_list" in k)
    entries = []
    for stem, ending, marker in (("arke", "oj", 15), ("Arke", "oj", 423), ("ARKE", "OJ", 424)):
        rendered = formatter(stem, gloss, FORMAT, widths)
        entries.append([f" {stem}{ending} ", f" {rendered}{ending} ", f" $R69E{marker:05d}$ "])
    markers = {row[2].strip() for row in entries}
    existing = [r for r in ordinary if r[0].lower() == " arkeoj " or r[2].strip() in markers]
    if existing and existing != entries:
        raise ValueError(f"Unexpected arkeoj entries in {lang}: {existing}")
    if not existing:
        ordinary[:0] = entries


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

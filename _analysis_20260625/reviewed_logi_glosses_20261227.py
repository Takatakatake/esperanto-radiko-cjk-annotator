"""Reuse reviewed ordinary glosses for six stems in the @ dictionary.

The lexical entries are added immediately before the first competing substring.
Keep every existing slot and its order, including paleontologi and deont.
"""
import argparse
import json
from pathlib import Path

from reviewed_las_assignment import atomic_bytes, load_formatter, RUBY

STEMS = ("heteronomi", "ontologi", "leŭkemi", "anemiiĝ", "biontologi", "ontogenez")
SPELLINGS = tuple(s for stem in STEMS for s in (stem, stem.upper(), stem.capitalize()))


def update_words(words):
    # The bi/ont pair has the senses used by bio/logi and ont/o/logi.
    pairs = words["bi/ont/o/logi"]
    if [r[0] for r in pairs] != ["bi", "ont", "o", "logi"]:
        raise ValueError("Unexpected biontologi decomposition")
    pairs[0][1] = words["bio/logi"][0][1]
    pairs[1][1] = words["ont/o/logi"][0][1]
    return pairs


def update_ruby(payload, pairs, formatter, widths):
    ordinary, = (v for k, v in payload.items() if "final_list" in k)
    local, = (v for k, v in payload.items() if "localized_string" in k)
    for row in ordinary:
        if row[0].lower() != "biontologi":
            continue
        fragments = list(RUBY.finditer(row[1]))
        if [m[1].lower() for m in fragments] != ["bi", "ont", "logi"]:
            raise ValueError("Unexpected biontologi annotation")
        head = "".join(formatter(m[1], pair[1], "HTML格式_Ruby文字_大小调整", widths)
                       for m, pair in zip(fragments[:2], pairs[:2], strict=True))
        row[1] = head + row[1][fragments[1].end():]
    glosses = {r[0]: r[1] for r in ordinary if r[0] in SPELLINGS}
    if set(glosses) != set(SPELLINGS):
        raise ValueError("Missing ordinary gloss")
    tokens = {r[2] for r in local}
    for index, stem in enumerate(STEMS):
        existing = [r for r in local if r[0].lower() == stem]
        if existing:
            if (len(existing) != 3 or any(r[1] != glosses[r[0]] for r in existing)):
                raise ValueError(f"Conflicting local entry for {stem}")
            continue
        offset = index * 3
        missing = [[form, glosses[form], f"@84{offset + pos:06d}@"]
                   for pos, form in enumerate(SPELLINGS[offset:offset + 3])]
        if tokens.intersection(row[2] for row in missing):
            raise ValueError("Occupied local placeholder")
        where = next(i for i, row in enumerate(local) if row[0].lower() in stem)
        local[where:where] = missing


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--write", action="store_true")
    action.add_argument("--check", action="store_true")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    out = root / "_analysis_20260625/out"
    for lang in ("JA", "ZH", "KO"):
        path = root / f"Esperanto-Kanji-Ruby-{lang}" / "app_data/置換リスト_ルビ.json"
        before = path.read_bytes()
        obj = json.loads(before)
        words = [path.with_name("word_anno.json"), out / f"word_anno_{lang.lower()}.json"]
        if lang == "JA" and (out / "_word_anno_ja_pn.json").exists():
            words.append(out / "_word_anno_ja_pn.json")
        for source in words:
            raw = source.read_bytes()
            table = json.loads(raw)
            pairs = update_words(table)
            data = json.dumps(table, ensure_ascii=False).encode("utf-8")
            if data != raw:
                if args.check:
                    raise ValueError(f"Stale biontologi notes in {source}")
                atomic_bytes(source, data)
        update_ruby(obj, pairs, *load_formatter(path.parents[1]))
        rendered = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        if rendered != before:
            if args.check:
                raise ValueError(f"Stale localized annotations in {path}")
            atomic_bytes(path, rendered)
        del obj, rendered, before


if __name__ == "__main__":
    main()

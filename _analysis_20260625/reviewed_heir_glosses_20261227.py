"""Re-use the language-specific readings while retaining ordinary boundaries."""
import argparse
import json
from pathlib import Path

from reviewed_heir_20261227 import protect_metoksi
from reviewed_las_assignment import atomic_bytes, load_formatter, RUBY

# Include the longer heliografi so @heliografio@ keeps the existing grafi reading.
STEMS = ("heliograf", "heliografi", "magneton", "ditionat", "tetrationat", "vulkaniz")
SPELLINGS = tuple(s for stem in STEMS for s in (stem, stem.upper(), stem.capitalize()))
READINGS = {
    "JA": (("加硫", "する"), ("磁", "子")),
    "ZH": (("硫", "化"), ("磁", "子")),
    "KO": (("가황", "하다"), ("마그네", "톤")),
}
FORMAT = "HTML格式_Ruby文字_大小调整"


def update_words(words, lang):
    for key in ("vulkan/iz", "vulkan/iz/il", "magnet/on"):
        pairs = words[key]
        if [r[0] for r in pairs] != key.split("/"):
            raise ValueError(f"Unexpected decomposition {key}")
        pairs[0][1], pairs[1][1] = READINGS[lang][int(key == "magnet/on")]


def update_ruby(payload, lang, formatter, widths):
    ordinary, = (v for k, v in payload.items() if "final_list" in k)
    local, = (v for k, v in payload.items() if "localized_string" in k)
    protect_metoksi(ordinary)
    glosses = {}
    for row in ordinary:
        word = row[0]
        # Plain magneton is magnet/o/n. Keep its accusative reading.
        if word.lower() in ("vulkaniz", "vulkanizil"):
            fragments = list(RUBY.finditer(row[1]))
            if [m[1].lower() for m in fragments[:2]] != ["vulkan", "iz"]:
                raise ValueError(f"Unexpected vulkaniz annotation {row!r}")
            head = "".join(formatter(m[1], gloss, FORMAT, widths)
                           for m, gloss in zip(fragments[:2], READINGS[lang][0], strict=True))
            row[1] = head + row[1][fragments[1].end():]
        if word.lower() in ("heliograf", "heliografi"):
            glosses[word] = row[1]
        if word.endswith(" ") and word.strip().lower() in ("magnetono", "ditionato", "tetrationato"):
            gloss, = RUBY.finditer(row[1])
            if gloss[1] != word.strip()[:-1]:
                raise ValueError(f"Unexpected noun reading {row!r}")
            glosses[gloss[1]] = gloss[0]
    for stem in ("vulkaniz", "VULKANIZ", "Vulkaniz"):
        glosses[stem] = formatter(stem, "".join(READINGS[lang][0]), FORMAT, widths)
    if set(glosses) != set(SPELLINGS):
        raise ValueError(f"Missing ordinary gloss {set(SPELLINGS) - glosses.keys()}")
    tokens = {r[2] for r in local}
    for index, stem in enumerate(STEMS):
        existing = [r for r in local if r[0].lower() == stem]
        if existing:
            if len(existing) != 3 or any(r[1] != glosses[r[0]] for r in existing):
                raise ValueError(f"Conflicting local entry for {stem}")
            continue
        offset = index * 3
        missing = [[form, glosses[form], f"@86{offset + pos:06d}@"]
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
            update_words(table, lang)
            data = json.dumps(table, ensure_ascii=False).encode("utf-8")
            if data != raw:
                if args.check:
                    raise ValueError(f"Stale heir notes in {source}")
                atomic_bytes(source, data)
        update_ruby(obj, lang, *load_formatter(path.parents[1]))
        rendered = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        if rendered != before:
            if args.check:
                raise ValueError(f"Stale localized annotations in {path}")
            atomic_bytes(path, rendered)
        del obj, rendered, before


if __name__ == "__main__":
    main()

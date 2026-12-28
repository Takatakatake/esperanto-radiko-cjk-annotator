"""Preserve chemical readings in whole forms and the longest marked stem."""
import argparse
import json
from pathlib import Path

from reviewed_inherit9_20261228 import shapes, protect_words, add_local
from reviewed_las_assignment import atomic_bytes, load_formatter

FORMAT = "HTML格式_Ruby文字_大小调整"
# The existing @dimetoksi@ gloss in the runtime.
DIMETOKSI = {"JA": "ジメトキシ", "ZH": "二甲氧基", "KO": "다이메톡시"}


def update_ruby(payload, lang, formatter, widths):
    ordinary, = (v for k, v in payload.items() if "final_list" in k)
    local, = (v for k, v in payload.items() if "localized_string" in k)
    values = {}
    for stem in ("butilhidroksi", "dimetoksi", "dietil", "bifenil"):
        if stem == "dimetoksi":
            for form in shapes(stem):
                values[form] = formatter(form, DIMETOKSI[lang], FORMAT, widths)
        else:
            # bifenilojn inherits the existing bifeniloj reading, while the
            # standalone chemical terms inherit their existing marked glosses.
            rows = ordinary if stem == "bifenil" else local
            known = {r[0]: r[1] for r in rows if r[0].lower() == stem}
            for form in shapes(stem):
                values[form] = known[form]
    protect_words(ordinary, values)
    # The explicit atom has its own reading. The same longest-match dictionary
    # entry must precede metoksi when the user encloses a longer expression.
    add_local(local, "dimetoksi", {f: values[f] for f in shapes("dimetoksi")}, 36)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    flag = parser.add_mutually_exclusive_group(required=True)
    flag.add_argument("--check", action="store_true")
    flag.add_argument("--write", action="store_true")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    for lang in DIMETOKSI:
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

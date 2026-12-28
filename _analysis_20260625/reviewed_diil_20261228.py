"""Preserve ordinary di/il identifiers in the 32 reviewed learner words only."""
import argparse
import json
from pathlib import Path

from reviewed_las_assignment import RUBY, BREAK, FORMAT, atomic_bytes, load_formatter, pure_payload
from reviewed_flan_20261118 import encode

SCOPE_PATH = Path(__file__).with_suffix(".json")
SCOPE = json.loads(SCOPE_PATH.read_bytes())
WORDS = SCOPE["words"]
LABELS = {"di": ("二", "二ᴰᴵ"), "il": ("基", "基ᴵ")}
if (SCOPE["version"] != "diil-20261228" or len(WORDS) != 32
        or sum(len(d["segments"]) for d in WORDS.values()) != 33):
    raise ValueError("Unexpected learner word scope")

FORMS = {
    key.replace("/", "") + ending: row["segments"]
    for key, row in WORDS.items()
    for ending in ("", "o", "oj", "on", "ojn", "a", "aj", "an", "ajn", "e", "en")
}


def migrate_word_pairs(words):
    result = dict(words)
    for key, entry in WORDS.items():
        pairs = [list(r) for r in words[key]]
        seen = []
        for part in pairs:
            root, label = part
            if root in entry["segments"]:
                if label not in LABELS[root]:
                    raise ValueError(f"Unexpected label {key}: {part}")
                part[1] = LABELS[root][1]
                seen.append(root)
        if (seen != entry["segments"]
                or "".join(x[1] for x in pairs) + "o" != entry["after"]):
            raise ValueError(f"Unexpected learner split {key}")
        result[key] = pairs
    return result


def migrate_payload(payload, formatter, widths):
    output = dict(payload)
    group, = (k for k in payload if "final_list" in k)
    rows = list(payload[group])
    output[group] = rows
    for i, row in enumerate(rows):
        parts = FORMS.get(row[0].strip().lower().replace("-", ""))
        if not parts:
            continue

        def replace(match):
            spelling = BREAK.sub("", match[2])
            root = spelling.lower()
            if root not in parts or match[1] != LABELS[root][0]:
                return match[0]
            return formatter(spelling, LABELS[root][1], FORMAT, widths)

        changed = RUBY.sub(replace, row[1])
        if changed != row[1]:
            rows[i] = [row[0], changed, *row[2:]]
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--write", action="store_true")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]

    def update(path, payload):
        raw = encode(payload)
        if raw != path.read_bytes():
            if args.check:
                raise ValueError(f"Stale learner labels in {path}")
            atomic_bytes(path, raw)

    path = root / "_analysis_20260625/out/word_kanji.json"
    update(path, migrate_word_pairs(json.loads(path.read_bytes())))
    for lang in ("JA", "ZH", "KO"):
        app = root / f"Esperanto-Kanji-Ruby-{lang}"
        source = app / "app_data/置換リスト_漢字.json"
        payload = migrate_payload(json.loads(source.read_bytes()), *load_formatter(app))
        update(source, payload)
        if lang == "JA":
            update(source.with_name("置換リスト_漢字_純粋置換.json"), pure_payload(payload))
        del payload


if __name__ == "__main__":
    main()

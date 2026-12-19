"""Update the 27 reviewed displays and preserve ordinary particle decompositions."""
import json
from pathlib import Path

import reviewed_flan_20261118 as migration

SCOPE_PATH = Path(__file__).with_suffix(".json")
SCOPE = json.loads(SCOPE_PATH.read_bytes())
VALUES = SCOPE["assignments"]
if SCOPE["schema_version"] != 1 or SCOPE["version"] != "particles-poaceae-20261219":
    raise ValueError("Unexpected particles and Poaceae review")


def migrate_root_map(authority):
    return migration.migrate_root_map(authority, assignments=VALUES)


def migrate_csv(raw, *, assignments=VALUES):
    return migration.migrate_csv(raw, assignments=assignments)


def display_for(root, display, assignments, idiom):
    # The learning segmentation is retained even though the whole word means
    # a characteristic expression. Never change "idiot" or "ism" on their own.
    if idiom:
        old, new = {"idiot": ("愚ᴵ", "习"), "ism": ("主义", "语")}[root]
        if display not in (old, new):
            raise ValueError(f"Unexpected idiot/ism reading {display!r}")
        return new
    return migration.approved_value(root, display, assignments=assignments)


def migrate_word_pairs(words, *, assignments=VALUES):
    updated = {}
    for key, pairs in words.items():
        idiom = key == "idiot/ism"
        if idiom and [r for r, _ in pairs] != key.split("/"):
            raise ValueError(f"Unexpected segmentation for {key!r}")
        updated[key] = [[root, display_for(root, text, assignments, idiom)]
                        for root, text in pairs]
    return updated


def migrate_payload(payload, formatter, widths, *, assignments=VALUES):
    result = {}
    for group, rows in payload.items():
        updated = []
        for row in rows:
            if "<ruby>" not in row[1]:
                updated.append(row)
                continue
            matches = list(migration.RUBY.finditer(row[1]))
            roots = [migration.BREAK.sub("", m[2]).lower() for m in matches]
            idiom = roots == ["idiot", "ism"]

            def replace(match):
                spelling = migration.BREAK.sub("", match[2])
                root = migration.normalize_root(spelling)
                display = display_for(root, match[1], assignments, idiom)
                if display == match[1]:
                    return match[0]
                return formatter(spelling, display, migration.FORMAT, widths)

            updated.append([row[0], migration.RUBY.sub(replace, row[1]), *row[2:]])
        result[group] = updated
    return result


if __name__ == "__main__":
    migration.main(assignments=VALUES, scope_path=SCOPE_PATH, payload_transform=migrate_payload,
                   word_transform=migrate_word_pairs)

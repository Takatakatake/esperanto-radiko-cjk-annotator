"""Align explicit kredit and trilobit while preserving the reviewed word boundaries."""
from functools import partial
import json
from pathlib import Path

import reviewed_flan_20261118 as migration

SCOPE_PATH = Path(__file__).with_suffix(".json")
SCOPE = json.loads(SCOPE_PATH.read_bytes())
VALUES = SCOPE["assignments"]
if SCOPE["schema_version"] != 1 or SCOPE["date"] != "2026-12-13" or set(VALUES) != {"kredit", "trilobit"}:
    raise ValueError("Unexpected assignment review")

migrate_root_map = partial(migration.migrate_root_map, assignments=VALUES)
migrate_csv = partial(migration.migrate_csv, assignments=VALUES)


def display(root, current, *, trilobite, assignments):
    # The last segment of tri/lob/it only gets the fossil's category sign.
    # An independent @it@, including @tri@@lob@@it@, keeps its participle.
    if root == "it" and trilobite:
        if current not in ("受", "虫"):
            raise ValueError(f"Unexpected tri/lob/it display {current!r}")
        return "虫"
    return migration.approved_value(root, current, allow_preserved_sense=True, assignments=assignments)


def migrate_word_pairs(words, *, assignments=VALUES):
    result = {}
    for key, parts in words.items():
        result[key] = [[label, display(migration.normalize_root(label), value,
                                       trilobite=key == "tri/lob/it", assignments=assignments)]
                       for label, value in parts]
    return result


def migrate_payload(payload, formatter, widths, *, assignments=VALUES):
    result = {}
    for group, rows in payload.items():
        updated = []
        ordinary = "replacements_final_list" in group
        for key, markup, *rest in rows:
            trilobite = ordinary and key.strip().lower() == "trilobit"

            def replace(match):
                spelling = migration.BREAK.sub("", match[2])
                root = migration.normalize_root(spelling)
                if root not in assignments and not (trilobite and root == "it"):
                    return match[0]
                glyph = display(root, match[1], trilobite=trilobite, assignments=assignments)
                return match[0] if glyph == match[1] else formatter(
                    spelling, glyph, migration.FORMAT, widths)

            updated.append([key, migration.RUBY.sub(replace, markup), *rest])
        result[group] = updated
    return result


if __name__ == "__main__":
    migration.main(assignments=VALUES, scope_path=SCOPE_PATH,
                   payload_transform=migrate_payload, word_transform=migrate_word_pairs)

"""Apply twelve reviewed roots, preserving explicit boundaries and tango's separate sense."""
from functools import partial
import json
from pathlib import Path

import reviewed_flan_20261118 as migration

SCOPE_PATH = Path(__file__).with_suffix(".json")
SCOPE = json.loads(SCOPE_PATH.read_bytes())
VALUES = SCOPE["assignments"]
if SCOPE["schema_version"] != 1 or SCOPE["date"] != "2026-12-12" or len(VALUES) != 12:
    raise ValueError("Unexpected assignment review")

ANTI_WORDS = frozenset(SCOPE["contrast_words"])
NOUNS = frozenset(("tango", "tangoj", "tangon", "tangojn"))
migrate_root_map = partial(migration.migrate_root_map, assignments=VALUES)
migrate_csv = partial(migration.migrate_csv, assignments=VALUES)


def display(root, current, *, noun, contrast, assignments):
    if root == "tang" and noun:
        if current not in ("舞ᵀ", "颠", "摇ᵀ"):
            raise ValueError(f"Unexpected tango display {current!r}")
        return "舞ᵀ"
    if root == "anti" and contrast:
        if current not in ("抗ᴬ", "反ᴬ"):
            raise ValueError(f"Unexpected anti display {current!r}")
        return "反ᴬ"
    return migration.approved_value(root, current, allow_preserved_sense=True, assignments=assignments)


def migrate_word_pairs(words, *, assignments=VALUES):
    result = {}
    for key, parts in words.items():
        noun = key == "tang/o"
        contrast = key in ANTI_WORDS
        result[key] = [[label, display(migration.normalize_root(label), value, noun=noun,
                                       contrast=contrast, assignments=assignments)]
                       for label, value in parts]
    return result


def migrate_payload(payload, formatter, widths, *, assignments=VALUES):
    # Derive the spelling set from the exact decompositions. The independent
    # anti in @anti@@pod@ remains 抗ᴬ, while @antipod@ is a single reviewed root.
    contrast_stems = {key.replace("/", "") for key in ANTI_WORDS}
    result = {}
    for group, rows in payload.items():
        updated = []
        ordinary = "replacements_final_list" in group
        for key, markup, *rest in rows:
            stem = migration.normalize_root(key.strip())

            def replace(match):
                spelling = migration.BREAK.sub("", match[2])
                root = migration.normalize_root(spelling)
                if root not in assignments and root != "anti":
                    return match[0]
                glyph = display(root, match[1], noun=ordinary and stem in NOUNS,
                                contrast=ordinary and stem in contrast_stems,
                                assignments=assignments)
                return match[0] if glyph == match[1] else formatter(
                    spelling, glyph, migration.FORMAT, widths)

            updated.append([key, migration.RUBY.sub(replace, markup), *rest])
        result[group] = updated
    return result


if __name__ == "__main__":
    migration.main(assignments=VALUES, scope_path=SCOPE_PATH,
                   payload_transform=migrate_payload, word_transform=migrate_word_pairs)

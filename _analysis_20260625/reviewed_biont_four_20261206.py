"""Apply the four reviewed displays while retaining the learner's original spelling and segmentation."""
from functools import partial
import json
from pathlib import Path

import reviewed_flan_20261118 as migration

SCOPE_PATH = Path(__file__).with_suffix(".json")
SCOPE = json.loads(SCOPE_PATH.read_bytes())
VALUES = SCOPE["assignments"]
if SCOPE["schema_version"] != 1 or SCOPE["version"] != "biont-four-20261206":
    raise ValueError("Unexpected assignment review")

migrate_root_map = partial(migration.migrate_root_map, assignments=VALUES)
migrate_csv = partial(migration.migrate_csv, assignments=VALUES)


def migrate_word_pairs(words, *, assignments=VALUES):
    updated = migration.migrate_word_pairs(words, assignments=assignments)
    for word, change in SCOPE["word_overrides"].items():
        if updated.get(word) not in (change["before"], change["after"]):
            raise ValueError(f"Unexpected decomposition for {word}: {updated.get(word)}")
        updated[word] = [pair.copy() for pair in change["after"]]
    return updated


def migrate_payload(payload, formatter, widths, *, assignments=VALUES):
    updated = migration.migrate_payload(payload, formatter, widths, assignments=assignments)
    for group, rows in updated.items():
        if "replacements_final_list" not in group:
            continue
        for row in rows:
            key = row[0].lower()
            if key in {"biont", "bionto", "biontoj", "bionton", "biontojn"}:
                labels, target, before, after = ["bi", "ont"], 1, "将", "在ᴼ"
            elif key in {"izopropil", "izopropilbenzen"}:
                labels, target, before, after = ["izo", "prop", "il"], 0, "等ᴵ", "异ᴵ"
            else:
                continue
            matches = list(migration.RUBY.finditer(row[1]))
            spellings = [migration.BREAK.sub("", match[2]) for match in matches]
            if [text.lower() for text in spellings] != labels:
                raise ValueError(f"Unexpected decomposition for {row[0]}: {row[1]}")
            match = matches[target]
            if match[1] == before:
                replacement = formatter(spellings[target], after, migration.FORMAT, widths)
                row[1] = row[1][:match.start()] + replacement + row[1][match.end():]
            elif match[1] != after:
                raise ValueError(f"Unexpected display for {row[0]}: {row[1]}")
    return updated


if __name__ == "__main__":
    migration.main(assignments=VALUES, scope_path=SCOPE_PATH,
                   payload_transform=migrate_payload, word_transform=migrate_word_pairs)


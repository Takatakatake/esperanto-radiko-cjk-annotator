"""Apply geotrup and the common izo spelling without changing learner word boundaries."""
from functools import partial
import json
from pathlib import Path

import reviewed_flan_20261118 as migration

SCOPE_PATH = Path(__file__).with_suffix(".json")
SCOPE = json.loads(SCOPE_PATH.read_bytes())
VALUES = SCOPE["assignments"]
migrate_root_map = partial(migration.migrate_root_map, assignments=VALUES)
migrate_csv = partial(migration.migrate_csv, assignments=VALUES)


def migrate_word_pairs(words, *, assignments=VALUES):
    updated = migration.migrate_word_pairs(words, assignments=assignments)
    for word, change in SCOPE["word_overrides"].items():
        if updated.get(word) not in (change["before"], change["after"]):
            raise ValueError(f"Unexpected learner decomposition for {word}: {updated.get(word)}")
        updated[word] = [pair.copy() for pair in change["after"]]
    return updated


def migrate_payload(payload, formatter, widths, *, assignments=VALUES):
    result = migration.migrate_payload(payload, formatter, widths, assignments=assignments)
    for group, rows in result.items():
        if "replacements_final_list" not in group:
            continue
        for row in rows:
            if row[0].lower() not in {"izopropil", "izopropilbenzen"}:
                continue
            matches = list(migration.RUBY.finditer(row[1]))
            labels = [migration.BREAK.sub("", m[2]) for m in matches]
            if [label.lower() for label in labels] != ["izo", "prop", "il"]:
                raise ValueError(f"Unexpected learner decomposition for {row[0]}: {row[1]}")
            first = matches[0]
            if first[1] == "异ᴵ":
                replacement = formatter(labels[0], "等ᴵ", migration.FORMAT, widths)
                row[1] = row[1][:first.start()] + replacement + row[1][first.end():]
            elif first[1] != "等ᴵ":
                raise ValueError(f"Unexpected izo display for {row[0]}: {first[1]}")
    return result


if __name__ == "__main__":
    migration.main(assignments=VALUES, scope_path=SCOPE_PATH,
                   payload_transform=migrate_payload, word_transform=migrate_word_pairs)

"""Update reviewed measuring terms. Keep the unit, metre of verse and other readings."""
from functools import partial
import json
from pathlib import Path

import reviewed_flan_20261118 as migration

SCOPE_PATH = Path(__file__).with_suffix(".json")
SCOPE = json.loads(SCOPE_PATH.read_bytes())
VALUES = SCOPE["assignments"]
if SCOPE["schema_version"] != 1 or SCOPE["version"] != "meter-20261216":
    raise ValueError("Unexpected assignment review")

migrate_root_map = partial(migration.migrate_root_map, assignments=VALUES)
migrate_csv = partial(migration.migrate_csv, assignments=VALUES)


def _display(word, label, old, assignments):
    # The same root also means a metre in independent and unit readings.
    if label == "metr":
        if old == "测ᴹᴱ" or (old == "米" and word in ("izometr", "metrologi")):
            return "计ᴹ"
        return old
    return migration.approved_value(label, old, assignments=assignments)


def migrate_word_pairs(words, *, assignments=VALUES):
    return {source: [[label, _display(source.replace("/", "").lower(), label.lower(), value, assignments)]
                     for label, value in pairs]
            for source, pairs in words.items()}


def migrate_payload(payload, formatter, widths, *, assignments=VALUES):
    result = {}
    for group, rows in payload.items():
        updated = []
        for source, value, *tail in rows:
            word = source.strip().lower()

            def replace(match):
                spelling = migration.BREAK.sub("", match[2])
                label = spelling.lower()
                if label not in assignments and label != "metr":
                    return match[0]
                new = _display(word, label, match[1], assignments)
                if new == match[1]:
                    return match[0]
                return formatter(spelling, new, migration.FORMAT, widths)

            updated.append([source, migration.RUBY.sub(replace, value), *tail])
        result[group] = updated
    return result


if __name__ == "__main__":
    migration.main(assignments=VALUES, scope_path=SCOPE_PATH,
                   payload_transform=migrate_payload, word_transform=migrate_word_pairs)

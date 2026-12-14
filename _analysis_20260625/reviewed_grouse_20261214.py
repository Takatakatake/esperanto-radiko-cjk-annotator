"""Apply the 11 approved spellings, the linked bird identifier and period readings."""
from functools import partial
import json
from pathlib import Path

import reviewed_flan_20261118 as migration

SCOPE_PATH = Path(__file__).with_suffix(".json")
SCOPE = json.loads(SCOPE_PATH.read_bytes())
VALUES = SCOPE["assignments"]
if SCOPE["schema_version"] != 1 or SCOPE["version"] != "grouse-20261214":
    raise ValueError("Unexpected assignment review")

migrate_root_map = partial(migration.migrate_root_map, assignments=VALUES)
migrate_csv = partial(migration.migrate_csv, assignments=VALUES)
PERIODS = {"paleolitik", "mezolitik", "neolitik", "epipaleolitik"}
BIRDS = {"tetrao", "tetraon", "tetraoj", "tetraojn"}


def _display(word, label, old, assignments):
    if label == "tetra" and old == "四ᵀᴬ":
        return assignments["tetra"]["after"] if word in BIRDS else old
    if label == "ik" and word in PERIODS and old == "学ᴵ":
        return "纪"
    return migration.approved_value(label, old, assignments=assignments)


def migrate_word_pairs(words, *, assignments=VALUES):
    result = {}
    for source, pairs in words.items():
        word = source.replace("/", "").lower()
        result[source] = [[label, _display(word, label.lower(), value, assignments)]
                          for label, value in pairs]
    return result


def migrate_payload(payload, formatter, widths, *, assignments=VALUES):
    result = {}
    for group, rows in payload.items():
        local = "localized" in group
        updated = []
        for source, value, *tail in rows:
            word = source.strip().lower()

            def replace(match):
                spelling = migration.BREAK.sub("", match[2])
                label = spelling.lower()
                if label not in assignments and label != "ik":
                    return match[0]
                new = _display(word, label, match[1], assignments)
                if new == match[1]:
                    return match[0]
                return formatter(spelling, new, migration.FORMAT, widths)

            if local and word == "tetraon":
                # @tetraon@ names the genus. In ordinary text tetraon is tetra + on.
                new_value = formatter(source.strip(), "鸟ᵀᵀ", migration.FORMAT, widths)
            else:
                new_value = migration.RUBY.sub(replace, value)
            updated.append([source, new_value, *tail])
        result[group] = updated
    return result


if __name__ == "__main__":
    migration.main(assignments=VALUES, scope_path=SCOPE_PATH,
                   payload_transform=migrate_payload, word_transform=migrate_word_pairs)

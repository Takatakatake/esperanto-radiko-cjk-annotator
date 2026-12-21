"""Apply the nine reviewed roots and preserve the internal i of form/i/at and form/i/il."""
import json
from pathlib import Path

import reviewed_flan_20261118 as migration
from reviewed_las_assignment import BREAK, FORMAT, RUBY

SCOPE_PATH = Path(__file__).with_suffix(".json")
SCOPE = json.loads(SCOPE_PATH.read_bytes())
VALUES = SCOPE["assignments"]
if SCOPE["schema_version"] != 1 or SCOPE["version"] != "formi-nine-20261221":
    raise ValueError("Unexpected spelling review")

CHEMICAL_FORMS = {"formiat": "form/i/at", "formiil": "form/i/il"}


def migrate_root_map(authority):
    return migration.migrate_root_map(authority, assignments=VALUES)


def migrate_csv(raw, *, assignments=VALUES):
    return migration.migrate_csv(raw, assignments=assignments)


def migrate_word_pairs(words, *, assignments=VALUES):
    result = migration.migrate_word_pairs(words, assignments=assignments)
    for word in CHEMICAL_FORMS.values():
        if word not in result:
            continue
        labels = result[word]
        if ([root for root, _ in labels] != word.split("/")
                or labels[0][1] not in {"形", "蚁"}):
            raise ValueError((word, labels))
        labels[0][1] = "蚁"
    return result


def migrate_payload(payload, formatter, widths, *, assignments=VALUES):
    updated = migration.migrate_payload(payload, formatter, widths, assignments=assignments)
    for group, rows in updated.items():
        if "final_list" not in group:
            continue
        for row in rows:
            if row[0].lower() not in CHEMICAL_FORMS:
                continue
            first = RUBY.match(row[1])
            if not first:
                raise ValueError(row)
            label = BREAK.sub("", first[2])
            if label.lower() == row[0].lower():
                continue
            if label.lower() != "form" or first[1] not in {"形", "蚁"}:
                raise ValueError(row)
            row[1] = formatter(label, "蚁", FORMAT, widths) + row[1][first.end():]
    return updated


if __name__ == "__main__":
    migration.main(assignments=VALUES, scope_path=SCOPE_PATH,
                   word_transform=migrate_word_pairs, payload_transform=migrate_payload)

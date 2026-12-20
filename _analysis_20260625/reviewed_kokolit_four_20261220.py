"""Apply four reviewed natural-history spellings to labelled occurrences only."""
import json
from pathlib import Path

import reviewed_flan_20261118 as migration

SCOPE_PATH = Path(__file__).with_suffix(".json")
SCOPE = json.loads(SCOPE_PATH.read_bytes())
VALUES = SCOPE["assignments"]
if SCOPE["schema_version"] != 1 or SCOPE["version"] != "kokolit-four-20261220":
    raise ValueError("Unexpected spelling review")


def migrate_root_map(authority):
    return migration.migrate_root_map(authority, assignments=VALUES)


def migrate_csv(raw, *, assignments=VALUES):
    return migration.migrate_csv(raw, assignments=assignments)


def migrate_word_pairs(words, *, assignments=VALUES):
    return migration.migrate_word_pairs(words, assignments=assignments)


def migrate_payload(payload, formatter, widths, *, assignments=VALUES):
    # A few historical spelling exceptions contain der inside a name or
    # an unrelated word. They must not inherit the botanical reassignment.
    result = {}
    for group, rows in payload.items():
        changes = [row for row in rows if row[0].strip().lower() in
                   {"kokolit", "kokolitul", "baŭhini", "anakardi", "anakardiac",
                    "anakardiacoj", "der", "dero", "deron", "deroj", "derojn"}]
        values = migration.migrate_payload({group: changes}, formatter, widths, assignments=assignments)
        updated = {row[0]: value for row, value in zip(changes, values[group], strict=True)}
        result[group] = [updated.get(row[0], row) for row in rows]
    return result


if __name__ == "__main__":
    migration.main(assignments=VALUES, scope_path=SCOPE_PATH, payload_transform=migrate_payload)

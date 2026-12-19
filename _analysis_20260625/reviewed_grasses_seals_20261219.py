"""Update nine current readings while preserving ordinary split words and explicit roots."""
import json
from pathlib import Path

import reviewed_flan_20261118 as migration

SCOPE_PATH = Path(__file__).with_suffix(".json")
SCOPE = json.loads(SCOPE_PATH.read_bytes())
VALUES = SCOPE["assignments"]
if SCOPE["schema_version"] != 1 or SCOPE["version"] != "grasses-seals-20261219":
    raise ValueError("Unexpected grass and animal review")

def migrate_root_map(authority):
    return migration.migrate_root_map(authority, assignments=VALUES)


def migrate_csv(raw, *, assignments=VALUES):
    return migration.migrate_csv(raw, assignments=assignments)


def migrate_word_pairs(words, *, assignments=VALUES):
    return migration.migrate_word_pairs(words, assignments=assignments)


def migrate_payload(payload, formatter, widths, *, assignments=VALUES):
    return migration.migrate_payload(payload, formatter, widths, assignments=assignments)


if __name__ == "__main__":
    migration.main(assignments=VALUES, scope_path=SCOPE_PATH)

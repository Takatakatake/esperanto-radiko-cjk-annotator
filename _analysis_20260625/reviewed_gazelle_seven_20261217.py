"""Migrate six animal roots and dietik, retaining the non-insect melo in melomanio."""
import json
from pathlib import Path

import reviewed_flan_20261118 as migration

SCOPE_PATH = Path(__file__).with_suffix(".json")
SCOPE = json.loads(SCOPE_PATH.read_bytes())
VALUES = SCOPE["assignments"]
if SCOPE["schema_version"] != 1 or SCOPE["version"] != "gazelle-seven-20261217":
    raise ValueError("Unexpected gazelle review")

def migrate_root_map(authority):
    return migration.migrate_root_map(authority, assignments=VALUES)


def migrate_csv(raw, *, assignments=VALUES):
    return migration.migrate_csv(raw, assignments=assignments)


def migrate_word_pairs(words, *, assignments=VALUES):
    # A literal melo in melo/mani denotes music, not the beetle stem.
    key = "melo/mani"
    if key not in words:
        return migration.migrate_word_pairs(words, assignments=assignments)
    if words[key][0] != ["melo", "melo"]:
        raise ValueError("Unexpected musical melo reading")
    updated = migration.migrate_word_pairs(
        {k: v for k, v in words.items() if k != key}, assignments=assignments)
    return {k: updated[k] if k != key else words[key] for k in words}


def migrate_payload(payload, formatter, widths, *, assignments=VALUES):
    return migration.migrate_payload(payload, formatter, widths, assignments=assignments)


if __name__ == "__main__":
    migration.main(assignments=VALUES, scope_path=SCOPE_PATH, csv_transform=migrate_csv,
                   payload_transform=migrate_payload, word_transform=migrate_word_pairs)

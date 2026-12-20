"""Apply two reviewed botany spellings to labelled occurrences only."""
import json
from pathlib import Path

import reviewed_flan_20261118 as migration

SCOPE_PATH = Path(__file__).with_suffix(".json")
SCOPE = json.loads(SCOPE_PATH.read_bytes())
VALUES = SCOPE["assignments"]
if SCOPE["schema_version"] != 1 or SCOPE["version"] != "trap-two-20261220":
    raise ValueError("Unexpected spelling review")


def migrate_root_map(authority):
    return migration.migrate_root_map(authority, assignments=VALUES)


def migrate_csv(raw, *, assignments=VALUES):
    return migration.migrate_csv(raw, assignments=assignments)


def migrate_word_pairs(words, *, assignments=VALUES):
    # trap/an is a Trappist. Its first segment deliberately stays in Latin.
    plain = {key: pairs for key, pairs in words.items() if key != "trap/an"}
    result = migration.migrate_word_pairs(plain, assignments=assignments)
    if "trap/an" in words and words["trap/an"] != [["trap", "trap"], ["an", "员"]]:
        raise ValueError("Unexpected decomposition of trap/an")
    return {key: result.get(key, pairs) for key, pairs in words.items()}


def migrate_payload(payload, formatter, widths, *, assignments=VALUES):
    return migration.migrate_payload(payload, formatter, widths, assignments=assignments)


if __name__ == "__main__":
    migration.main(assignments=VALUES, scope_path=SCOPE_PATH, word_transform=migrate_word_pairs)

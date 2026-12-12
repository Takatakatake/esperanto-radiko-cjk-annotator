"""Apply the reviewed whole-root displays to local dictionary entries only.

The original fon/o/graf and magnet/o/fon forms retain their connecting vowels.
The phonetic sense of fon inside these words does not change independent @fon@.
"""
from functools import partial
import json
from pathlib import Path

import reviewed_flan_20261118 as migration

SCOPE_PATH = Path(__file__).with_suffix(".json")
SCOPE = json.loads(SCOPE_PATH.read_bytes())
VALUES = SCOPE["assignments"]
if SCOPE["schema_version"] != 1 or SCOPE["date"] != "2026-12-13" or set(VALUES) != {"fonograf", "magnetofon"}:
    raise ValueError("Unexpected assignment review")

migrate_root_map = partial(migration.migrate_root_map, assignments=VALUES)
migrate_csv = partial(migration.migrate_csv, assignments=VALUES)


def migrate_word_pairs(words, *, assignments=VALUES):
    return words


def migrate_payload(payload, formatter, widths, *, assignments=VALUES):
    # This revision applies only when @...@ explicitly selects the unbroken root.
    local = {k: v for k, v in payload.items() if "localized_string" in k}
    if len(local) != 1:
        raise ValueError("Expected exactly one explicit-root dictionary")
    return {**payload, **migration.migrate_payload(local, formatter, widths, assignments=assignments)}


if __name__ == "__main__":
    migration.main(assignments=VALUES, scope_path=SCOPE_PATH,
                   payload_transform=migrate_payload, word_transform=migrate_word_pairs)

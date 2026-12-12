"""Apply the reviewed engineer and saccharide displays to labelled roots."""
from functools import partial
import json
from pathlib import Path

import reviewed_flan_20261118 as migration

SCOPE_PATH = Path(__file__).with_suffix(".json")
scope = json.loads(SCOPE_PATH.read_bytes())
VALUES = scope["assignments"]
if scope["schema_version"] != 1 or scope["date"] != "2026-12-12":
    raise ValueError("Unexpected assignment review")

migrate_root_map = partial(migration.migrate_root_map, assignments=VALUES)
def migrate_word_pairs(words, *, assignments=VALUES):
    # The phrase dictionary stores the adjective ending with the next noun.
    result = migration.migrate_word_pairs(words, assignments=assignments)
    for label, display in result.get("civil/a inĝenier", []):
        if label == "a inĝenier" and display not in ("a 技ᴵ", "a 技师"):
            raise ValueError(f"Unexpected engineer phrase: {display!r}")
    for part in result.get("civil/a inĝenier", []):
        if part == ["a inĝenier", "a 技ᴵ"]:
            part[1] = "a 技师"
    return result


migrate_csv = partial(migration.migrate_csv, assignments=VALUES)
migrate_payload = partial(migration.migrate_payload, assignments=VALUES)

if __name__ == "__main__":
    migration.main(assignments=VALUES, scope_path=SCOPE_PATH, word_transform=migrate_word_pairs)

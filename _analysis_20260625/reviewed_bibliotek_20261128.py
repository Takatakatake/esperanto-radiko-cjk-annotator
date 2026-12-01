"""Apply the approved library spelling to its labelled roots and recorded phrase segments."""
from functools import partial
import json
from pathlib import Path

import reviewed_flan_20261118 as migration

SCOPE_PATH = Path(__file__).with_suffix(".json")
scope = json.loads(SCOPE_PATH.read_bytes())
VALUES = scope["assignments"]
if scope["schema_version"] != 1 or scope["date"] != "2026-11-28":
    raise ValueError("Unexpected assignment review")

# Two entries in word_kanji store the adjective ending and the next root in one segment.
WORD_ASSIGNMENTS = {
    **VALUES,
    "a bibliotek": {key: "a " + value for key, value in VALUES["bibliotek"].items()},
}

migrate_root_map = partial(migration.migrate_root_map, assignments=VALUES)
migrate_word_pairs = partial(migration.migrate_word_pairs, assignments=WORD_ASSIGNMENTS)
migrate_csv = partial(migration.migrate_csv, assignments=VALUES)
migrate_payload = partial(migration.migrate_payload, assignments=VALUES)

if __name__ == "__main__":
    migration.main(assignments=VALUES, scope_path=SCOPE_PATH, word_assignments=WORD_ASSIGNMENTS)

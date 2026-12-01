"""Apply the reviewed paragraph and equator displays to labelled assignment data."""
from functools import partial
import json
from pathlib import Path

import reviewed_flan_20261118 as migration

SCOPE_PATH = Path(__file__).with_suffix(".json")
VALUES = {"aline": {"before": "换行", "after": "段ᴬ"},
          "ekvator": {"before": "赤", "after": "赤道"}}
scope = json.loads(SCOPE_PATH.read_bytes())
if scope["schema_version"] != 1 or scope["assignments"] != VALUES:
    raise ValueError("Unexpected aline/ekvator assignment decision")

migrate_root_map = partial(migration.migrate_root_map, assignments=VALUES)
migrate_word_pairs = partial(migration.migrate_word_pairs, assignments=VALUES)
migrate_csv = partial(migration.migrate_csv, assignments=VALUES)
migrate_payload = partial(migration.migrate_payload, assignments=VALUES)

if __name__ == "__main__":
    migration.main(assignments=VALUES, scope_path=SCOPE_PATH)

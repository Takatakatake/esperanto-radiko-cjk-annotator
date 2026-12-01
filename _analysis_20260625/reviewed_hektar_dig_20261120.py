"""Apply the dike, jetty, Arctic fox, mountain pine, clementine and hectare assignments."""
from functools import partial
import json
from pathlib import Path

import reviewed_flan_20261118 as migration

SCOPE_PATH = Path(__file__).with_suffix(".json")
VALUES = {
    "dig": {
        "before": "拦",
        "after": "堤"
    },
    "ĝet": {
        "before": "堤",
        "after": "堤ᴳ̂"
    },
    "izatis": {
        "before": "兽ᴵ",
        "after": "狐ᴵ"
    },
    "mug": {
        "before": "木ᴹᵁ",
        "after": "松ᴹ"
    },
    "klementin": {
        "before": "木ᴷᴸᴱ",
        "after": "橘ᴷ"
    },
    "hektar": {
        "before": "公顷",
        "after": "百亩ᴴ"
    }
}
scope = json.loads(SCOPE_PATH.read_bytes())
if scope["schema_version"] != 1 or scope["assignments"] != VALUES:
    raise ValueError("Unexpected hectare and dike assignment decisions")

migrate_root_map = partial(migration.migrate_root_map, assignments=VALUES)
migrate_word_pairs = partial(migration.migrate_word_pairs, assignments=VALUES)
migrate_csv = partial(migration.migrate_csv, assignments=VALUES)
migrate_payload = partial(migration.migrate_payload, assignments=VALUES)

if __name__ == "__main__":
    migration.main(assignments=VALUES, scope_path=SCOPE_PATH)

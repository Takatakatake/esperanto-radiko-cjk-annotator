"""Apply the reviewed plant, bird and language assignments to labelled occurrences only."""
import json
from pathlib import Path

import reviewed_flan_20261118 as migration

SCOPE_PATH = Path(__file__).with_suffix(".json")
SCOPE = json.loads(SCOPE_PATH.read_bytes())
VALUES = SCOPE["assignments"]
if SCOPE["schema_version"] != 1 or SCOPE["version"] != "seed-twelve-20261221":
    raise ValueError("Unexpected spelling review")


def migrate_root_map(authority):
    return migration.migrate_root_map(authority, assignments=VALUES)


def migrate_csv(raw, *, assignments=VALUES):
    return migration.migrate_csv(raw, assignments=assignments)


def migrate_word_pairs(words, *, assignments=VALUES):
    # In e.g. person/a pronom/o the connecting adjective ending and
    # the following root share a label. Do not rewrite a literal Agrikultur
    # in the name of the UN agency or split the original pair.
    word_values = dict(assignments)
    for root in ("pronom", "agrikultur"):
        if root in assignments:
            word_values["a " + root] = {
                key: "a " + text for key, text in assignments[root].items()
            }
    return migration.migrate_word_pairs(words, assignments=word_values)


def migrate_payload(payload, formatter, widths, *, assignments=VALUES):
    return migration.migrate_payload(payload, formatter, widths, assignments=assignments)


if __name__ == "__main__":
    migration.main(assignments=VALUES, scope_path=SCOPE_PATH, word_transform=migrate_word_pairs)

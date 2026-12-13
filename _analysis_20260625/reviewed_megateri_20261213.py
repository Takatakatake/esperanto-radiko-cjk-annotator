"""Apply eight reviewed assignments and the lexical reading of anti/nomi."""
from functools import partial
import json
from pathlib import Path

import reviewed_flan_20261118 as migration

SCOPE_PATH = Path(__file__).with_suffix(".json")
SCOPE = json.loads(SCOPE_PATH.read_bytes())
VALUES = SCOPE["assignments"]
if SCOPE["schema_version"] != 1 or SCOPE["version"] != "megateri-20261213":
    raise ValueError("Unexpected assignment review")

migrate_root_map = partial(migration.migrate_root_map, assignments=VALUES)
migrate_csv = partial(migration.migrate_csv, assignments=VALUES)


def migrate_word_pairs(words, *, assignments=VALUES):
    updated = migration.migrate_word_pairs(words, assignments=assignments)
    approved = SCOPE["word_overrides"]["anti/nomi"]
    before = [["anti", "抗ᴬ"], ["nomi", "律ᴺ"]]
    if updated.get("anti/nomi") not in (before, approved):
        raise ValueError("Unexpected anti/nomi decomposition")
    updated["anti/nomi"] = [pair.copy() for pair in approved]
    return updated


def migrate_payload(payload, formatter, widths, *, assignments=VALUES):
    updated = migration.migrate_payload(payload, formatter, widths, assignments=assignments)
    for group, rows in updated.items():
        if "replacements_final_list" not in group:
            continue
        for row in rows:
            if row[0].lower() != "antinomi":
                continue
            matches = list(migration.RUBY.finditer(row[1]))
            roots = [migration.BREAK.sub("", match[2]) for match in matches]
            if [r.lower() for r in roots] != ["anti", "nomi"]:
                raise ValueError(f"Unexpected decomposition in {row[0]}: {row[1]}")
            anti, nomi = matches
            if anti[1] not in ("抗ᴬ", "反ᴬ") or nomi[1] != "律ᴺ":
                raise ValueError(f"Unexpected display in {row[0]}: {row[1]}")
            if anti[1] == "抗ᴬ":
                reading = formatter(roots[0], "反ᴬ", migration.FORMAT, widths)
                row[1] = row[1][:anti.start()] + reading + row[1][anti.end():]
    return updated


if __name__ == "__main__":
    migration.main(assignments=VALUES, scope_path=SCOPE_PATH,
                   payload_transform=migrate_payload, word_transform=migrate_word_pairs)


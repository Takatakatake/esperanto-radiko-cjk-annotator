"""Apply the three animal labels and the independent anode to the current edition."""

import json
from pathlib import Path

import reviewed_flan_20261118 as migration
from reviewed_las_assignment import FORMAT

SCOPE = Path(__file__).with_suffix(".json")
spec = json.loads(SCOPE.read_bytes())
VALUES = spec["assignments"]
ANODE = spec["additions"]["anod"]
GLOBAL = '全域替换用のリスト(列表)型配列(replacements_final_list)'
LOCAL = '局部文字替换用のリスト(列表)型配列(replacements_list_for_localized_string)'


def migrate_root_map(authority):
    values = migration.migrate_root_map(authority, assignments=VALUES)
    values["anod"] = ANODE
    return values


def migrate_word_pairs(words, *, assignments=VALUES):
    words = migration.migrate_word_pairs(words, assignments=assignments)
    words["anod"] = [["anod", ANODE]]
    return words


def migrate_csv(raw, *, assignments=VALUES):
    updated = migration.migrate_csv(raw, assignments=assignments)
    lines = updated.splitlines(keepends=True)
    for line in lines:
        if line.startswith(b"anod,"):
            if line.rstrip(b"\r\n") != ("anod," + ANODE).encode():
                raise ValueError("Unexpected anode assignment in root table")
            return updated
    index = next(i for i, line in enumerate(lines) if line.startswith(b"anodont,"))
    neighbor = lines[index]
    newline = neighbor[len(neighbor.rstrip(b"\r\n")):]
    lines.insert(index, ("anod," + ANODE).encode() + newline)
    return b"".join(lines)


def migrate_payload(payload, formatter, widths, *, assignments=VALUES):
    result = migration.migrate_payload(payload, formatter, widths, assignments=assignments)
    for group in (GLOBAL, LOCAL):
        rows = result[group]
        root_cases = ("anod", "ANOD", "Anod")
        root_rows = set()
        for row in rows:
            word = row[0]
            if word in root_cases:
                row[1] = formatter(word, ANODE, FORMAT, widths)
                root_rows.add(word)
            elif group == GLOBAL and word in ("anodo", "ANODO", "Anodo"):
                row[1] = formatter(word[:-1], ANODE, FORMAT, widths) + word[-1]
        if root_rows and root_rows != set(root_cases):
            raise ValueError("Partial set of spellings for the anode")
        # Keep all longer reviewed forms, including anodont, ahead of anod;
        # the explicit root must also win before its three-letter suffix nod.
        if root_rows:
            additions = [r for r in rows if r[0] in root_cases]
            rows[:] = [r for r in rows if r[0] not in root_cases]
        # The plural nodoj "knots" would otherwise consume anodoj from its
        # second letter. Anchor after independent anodont in both dictionaries.
        position = next(i for i, row in enumerate(rows) if row[0] == "Anodont") + 1
        if root_rows:
            rows[position:position] = additions
            continue
        delimiter = "$" if group == GLOBAL else "@"
        additions = []
        for spelling, number in zip(root_cases, (880151, 880152, 880153)):
            placeholder = f"{delimiter}{number}{delimiter}"
            additions.append([spelling, formatter(spelling, ANODE, FORMAT, widths), placeholder])
        tokens = {row[2] for row in additions}
        if any(row[2] in tokens for row in rows):
            raise ValueError("Anode placeholder already assigned")
        rows[position:position] = additions
    return result


if __name__ == "__main__":
    migration.main(assignments=VALUES, scope_path=SCOPE, payload_transform=migrate_payload,
                   word_transform=migrate_word_pairs, csv_transform=migrate_csv)


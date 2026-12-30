"""Use approved current identifiers by Esperanto label, preserving homographs."""
import json
import re
from pathlib import Path

import reviewed_flan_20261118 as migration
from reviewed_las_assignment import RUBY, BREAK

SCOPE_PATH = Path(__file__).with_suffix(".json")
SCOPE = json.loads(SCOPE_PATH.read_bytes())
VALUES = SCOPE["assignments"]
if SCOPE["version"] != "free114-20261229" or len(VALUES) != 113:
    raise ValueError("Unexpected identifier scope")

# These spellings were split on der (the plant), despite their existing
# name and cathedral glosses. They have no independent assigned display.
KEEP_SOURCE = re.compile(r"couderc|katederal(?:[oa]j?n?|en?)", re.I)


def migrate_root_map(authority):
    if not VALUES.keys() <= {migration.normalize_root(r) for r in authority}:
        raise ValueError("Incomplete current root authority")
    return {k: by_sense(k, v, VALUES) for k, v in authority.items()}


def migrate_csv(raw, *, assignments=VALUES):
    # Earlier migrations deliberately preserve singleton identifiers.
    # Here the approved changes include metapsiki and pakiderm themselves.
    seen = set()
    output = []
    for line in raw.decode("utf-8").splitlines(keepends=True):
        content = line.rstrip("\r\n")
        stem, _, value = content.partition(",")
        key = migration.normalize_root(stem)
        # Keep subsequent reassignments to palisandr and hidrokarit on replay.
        if ((key, value) in {("palisandr", "木ᴾᴰ"), ("hidrokarit", "草ᴴᴵ")}
                and key in assignments and key not in seen):
            seen.add(key)
        elif key in assignments:
            if key in seen or value not in assignments[key].values():
                raise ValueError(f"Unexpected CSV row: {content}")
            seen.add(key)
            line = stem + "," + assignments[key]["after"] + line[len(content):]
        output.append(line)
    if seen != assignments.keys():
        raise ValueError("Missing approved assignments in CSV")
    return "".join(output).encode("utf-8")


def by_sense(root, value, assignments):
    key = migration.normalize_root(root)
    if (key, value) in {("bi", "二ᴮ"), ("gordi", "Gordi"), ("psik", "Psik"),
                        ("palisandr", "木ᴾᴰ"), ("hidrokarit", "草ᴴᴵ")}:
        return value
    if key == "kalamakor":
        # App-only combined label. Only retain a hyphen when the input has one.
        pair = assignments["kalam"]
        if value == pair["before"] + "-草ᴬᴼ":
            return pair["after"] + "草ᴬᴼ"
    if key in assignments:
        pair = assignments[key]
        if value == pair["before"]:
            return pair["after"]
        if value != pair["after"]:
            raise ValueError(f"Unexpected identifier: {root}={value!r}")
    return value


def migrate_word_pairs(words, *, assignments=VALUES):
    def display(spelling, value):
        # Some multiword entries store a trailing stem after the last space.
        left, sep, root = spelling.rpartition(" ")
        if sep:
            prefix, gap, tail = value.rpartition(" ")
            if gap and root in assignments:
                return prefix + gap + by_sense(root, tail, assignments)
        return by_sense(spelling, value, assignments)
    return {word: [[r, display(r, v)] for r, v in pairs] for word, pairs in words.items()}


def migrate_payload(payload, formatter, widths, *, assignments=VALUES):
    def replace(m):
        spelling = BREAK.sub("", m[2])
        label = by_sense(spelling, m[1], assignments)
        if label == m[1]:
            return m[0]
        return formatter(spelling, label, migration.FORMAT, widths)

    out = {}
    for group, rows in payload.items():
        local = "localized_string" in group
        ordinary = "final_list" in group
        output = []
        for row in rows:
            key, value = row[:2]
            if ordinary and KEEP_SOURCE.fullmatch(key.strip()) and "木ᴰ<rt" in value:
                if RUBY.sub(lambda m: BREAK.sub("", m[2]), value) != key:
                    raise ValueError(f"Unexpected der segmentation: {row}")
                value = key
            elif local and key.lower() == "emu":
                # The explicit bird root already has this reading before -o.
                # Ordinary em+u and explicit @em@u remain available.
                value = formatter(key, assignments["emu"]["after"], migration.FORMAT, widths)
            else:
                value = RUBY.sub(replace, value)
            output.append([key, value, *row[2:]])
        out[group] = output
    return out


if __name__ == "__main__":
    migration.main(assignments=VALUES, scope_path=SCOPE_PATH, payload_transform=migrate_payload,
                   word_transform=migrate_word_pairs, csv_transform=migrate_csv)

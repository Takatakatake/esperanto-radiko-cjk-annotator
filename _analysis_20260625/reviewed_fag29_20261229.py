"""Reapply the approved 29 displays, preserving every annotated root and homonym."""
import csv
import json
from pathlib import Path

import reviewed_flan_20261118 as migration
from reviewed_las_assignment import BREAK, RUBY

SCOPE_PATH = Path(__file__).with_suffix('.json')
VALUES = json.loads(SCOPE_PATH.read_bytes())['assignments']

# Only the existing biological and medical readings have these labels.
# The beech (including sang/o/fag), bird, faĝ, glut and urin are distinct.
PARTS = {('fag', '吞'): '吞ᶠᴳ', ('uri', '尿'): '尿ᵁᴿ'}


def _display(spelling, label, assignments, *, parts=False):
    root = migration.normalize_root(spelling)
    if root in assignments:
        entry = assignments[root]
        if label not in (entry['before'], entry['after']):
            raise ValueError(f'Unexpected label for {spelling}: {label!r}')
        return entry['after']
    if parts:
        return PARTS.get((root, label), label)
    return label


def migrate_payload(payload, formatter, widths, *, assignments=VALUES):
    def update(match):
        spelling = BREAK.sub('', match[2])
        label = _display(spelling, match[1], assignments, parts=True)
        if label == match[1]:
            return match[0]
        return formatter(spelling, label, migration.FORMAT, widths)

    return {group: [[r[0], RUBY.sub(update, r[1]), *r[2:]] for r in rows]
            for group, rows in payload.items()}


def migrate_csv(raw, *, assignments=VALUES):
    # hektar supersedes a previous one-member identifier group.
    seen = set()
    result = []
    for line in raw.decode('utf8').splitlines(keepends=True):
        text = line.rstrip('\r\n')
        cells = next(csv.reader([text]), [])
        if cells and migration.normalize_root(cells[0]) in assignments:
            key = migration.normalize_root(cells[0])
            if key in seen or len(cells) != 2 or ','.join(cells) != text:
                raise ValueError(f'Unexpected assignment CSV row: {text}')
            seen.add(key)
            line = cells[0] + ',' + _display(*cells, assignments) + line[len(text):]
        result.append(line)
    if seen != assignments.keys():
        raise ValueError('Missing reviewed roots')
    return ''.join(result).encode('utf8')


def migrate_root_map(authority, *, assignments=VALUES):
    if not assignments.keys() <= {migration.normalize_root(r) for r in authority}:
        raise ValueError('Missing reviewed roots')
    return {r: _display(r, v, assignments) for r, v in authority.items()}


def migrate_word_pairs(words, *, assignments=VALUES):
    return {k: [[r, _display(r, v, assignments, parts=True)] for r, v in pairs]
            for k, pairs in words.items()}


if __name__ == '__main__':
    migration.main(assignments=VALUES, scope_path=SCOPE_PATH,
                   payload_transform=migrate_payload, word_transform=migrate_word_pairs,
                   csv_transform=migrate_csv)

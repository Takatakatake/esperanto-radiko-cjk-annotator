"""Apply only the reviewed 13 root-labelled Kanji display deltas.

This is also the final normalization stage for historical generation inputs.
Local forced analyses and homographic senses outside the closed scope survive.
"""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import subprocess
import sys

from reviewed_las_assignment import BREAK, RUBY, FORMAT, CSV_NAME, load_formatter, pure_payload, atomic_bytes

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SCOPE_PATH = HERE / 'reviewed_at_sync_20261017.json'
SCOPE = json.loads(SCOPE_PATH.read_text(encoding='utf-8'))
VALUES = {**SCOPE['new_assignments'], **SCOPE['stale_existing_roots']}
EXPECTED = {
    'strut': ('鸵鸟', '鸵'), 'sinergi': ('协同作用', '协同'), 'oliv': ('橄榄', '榄'),
    'limak': ('蜗牛', '螺ᴸ'), 'orkidit': ('兰炎', '丸炎'), 'orkidektomi': ('兰除', '丸除'),
    'orkidoterapi': ('兰疗', '丸疗'), 'testikit': ('丸炎', '丸炎ᵀ'), 'paniklit': ('圆锥炎', '脂炎'),
    'kuriterapi': ('廷疗', 'kuri疗'), 'litografi': ('石志', '石ᴸᵀ志ᴳ'),
    'fotolitografi': ('拍石志', '拍石ᴸᵀ志ᴳ'), 'kromolitografi': ('色石志', '色ᴷᴹ石ᴸᵀ志ᴳ'),
}
if SCOPE.get('schema_version') != 1 or {k: (v['before'], v['after']) for k, v in VALUES.items()} != EXPECTED:
    raise ValueError('Reviewed local synchronization scope changed')


def approved_value(root, value):
    # This historical review remains immutable; a later, fingerprinted
    # identifier-only review may already have supplied the current display.
    from reviewed_mirror_identifiers import is_current_reviewed_value
    if is_current_reviewed_value(root, value):
        return value
    before, after = EXPECTED[root]
    if value not in (before, after):
        raise ValueError(f'Unexpected reviewed assignment: {root}={value!r}')
    return after


def migrate_root_map(authority):
    result = dict(authority)
    for root in VALUES:
        if root not in result:
            raise ValueError(f'Missing reviewed root: {root}')
        result[root] = approved_value(root, result[root])
    return result


def migrate_word_pairs(words):
    return {key: [[root, approved_value(root, value)] if root in VALUES else list(pair)
                  for pair in pairs for root, value in [pair]] for key, pairs in words.items()}


def migrate_csv(raw):
    result, seen = [], set()
    for line in raw.decode('utf-8').splitlines(keepends=True):
        body = line.rstrip('\r\n'); ending = line[len(body):]
        row = next(csv.reader([body]), [])
        if row and row[0] in VALUES:
            root = row[0]
            if root in seen or len(row) != 2 or body != ','.join(row):
                raise ValueError(f'Unexpected reviewed CSV row: {body!r}')
            seen.add(root)
            line = root + ',' + approved_value(root, row[1]) + ending
        result.append(line)
    if seen != VALUES.keys():
        raise ValueError(f'Missing reviewed CSV roots: {sorted(VALUES.keys() - seen)}')
    return ''.join(result).encode('utf-8')


def migrate_payload(payload, formatter, widths):
    def replace(match):
        spelling = BREAK.sub('', match[2]); root = spelling.lower()
        if root not in VALUES:
            return match[0]
        value = match[1]
        if root == "kuriterapi":
            # The generic case expansion capitalizes Latin letters in both ruby layers.
            # This approved whole-root display keeps its Latin prefix lowercase.
            current = EXPECTED[root][1]
            if (spelling, value) in ((root.upper(), current.upper()), (root.capitalize(), current.capitalize())):
                value = current
        return formatter(spelling, approved_value(root, value), FORMAT, widths)
    return {group: [[row[0], RUBY.sub(replace, row[1]), *row[2:]] for row in rows]
            for group, rows in payload.items()}


def _bytes(value):
    return json.dumps(value, ensure_ascii=False).encode('utf-8')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument('--write', action='store_true'); action.add_argument('--check', action='store_true')
    parser.add_argument('--report', type=Path)
    args = parser.parse_args(argv)
    pending, details = [], []
    for language in ('JA', 'ZH', 'KO'):
        app = ROOT / f'Esperanto-Kanji-Ruby-{language}'
        formatter, widths = load_formatter(app)
        path = app / 'app_data/置換リスト_漢字.json'
        before = path.read_bytes(); data = json.loads(before)
        updated = migrate_payload(data, formatter, widths)
        if migrate_payload(updated, formatter, widths) != updated:
            raise AssertionError('Non-idempotent reviewed payload')
        pending.append((path, before, _bytes(updated)))
        details.append({'language': language, 'groups': {group: {'rows': len(rows),
                         'changed': sum(old != new for old, new in zip(rows, updated[group]))}
                         for group, rows in data.items()}})
        path = app / 'app_data' / CSV_NAME; raw = path.read_bytes()
        pending.append((path, raw, migrate_csv(raw)))
        if language == 'JA': expected_pure = _bytes(pure_payload(updated))
    path = HERE / 'out/kanji_root.csv'; raw = path.read_bytes()
    pending.append((path, raw, migrate_csv(raw)))
    path = HERE / 'out/word_kanji.json'; raw = path.read_bytes()
    pending.append((path, raw, _bytes(migrate_word_pairs(json.loads(raw)))))
    pure_path = ROOT / 'Esperanto-Kanji-Ruby-JA/app_data/置換リスト_漢字_純粋置換.json'
    pending.append((pure_path, pure_path.read_bytes(), expected_pure))
    changes = [path for path, before, after in pending if before != after]
    if args.check and changes:
        raise SystemExit('Reviewed local/root assignments stale: ' + ', '.join(path.relative_to(ROOT).as_posix() for path in changes))
    # Validate the complete pending set before the first deployed write.
    if args.write:
        for path, before, after in pending:
            if path != pure_path and before != after: atomic_bytes(path, after)
        subprocess.run([sys.executable, '-B', str(HERE / 'derive_pure_kanji.py')], check=True)
        if pure_path.read_bytes() != expected_pure: raise ValueError('Canonical pure derivation differs')
    report = {'scope_sha256': hashlib.sha256(SCOPE_PATH.read_bytes()).hexdigest(), 'write': args.write,
              'changed_files': len(changes), 'payloads': details,
              'files': [{'path': path.relative_to(ROOT).as_posix(), 'before_sha256': hashlib.sha256(before).hexdigest(),
                         'after_sha256': hashlib.sha256(after).hexdigest()} for path, before, after in pending]}
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'changed_files': len(changes), 'checked_files': len(pending)}))


if __name__ == '__main__': main()

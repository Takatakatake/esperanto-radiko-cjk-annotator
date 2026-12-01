"""Repair only six generated ven values per bundled Kanji/pure table.

The canonical assignment has always been ven=来. fix_kanji_2890.py formerly
rebuilt ven as interjection ve + accusative n after correct generation. Its
closed exception now prevents recurrence; this migration repairs old bundles.
It is maintenance tooling, never invoked for uploaded/custom dictionaries.
"""
import argparse
import copy
import gzip
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
GLOBAL = '全域替换用のリスト(列表)型配列(replacements_final_list)'
LOCAL = '局部文字替换用のリスト(列表)型配列(replacements_list_for_localized_string)'
FORMS = ('ven', 'VEN', 'Ven')
RUBY = re.compile(r'<ruby>(.*?)<rt[^>]*>(.*?)</rt></ruby>', re.S)


def encoded(value):
    return json.dumps(value, ensure_ascii=False).encode('utf-8')


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def rows_sha(rows):
    h = hashlib.sha256()
    for row in rows:
        h.update(encoded(row)); h.update(b'\n')
    return h.hexdigest()


def old_value(spelling, pure=False):
    suffix = 'N' if spelling.isupper() else 'n'
    return '哀ⱽ' + suffix if pure else (
        '<ruby>哀ⱽ<rt class="XXL_L">' + spelling[:-1] + '</rt></ruby>' + suffix)


def migrate(payload, pure=False):
    """Return a copy; keys/order/placeholders and all unlisted values survive."""
    anchors = {}
    for spelling in FORMS:
        ending = 'I' if spelling.isupper() else 'i'
        matches = [row for row in payload[GLOBAL] if row[0] == spelling + ending]
        if len(matches) != 1 or not matches[0][1].endswith(ending):
            raise ValueError('Missing unique correct veni anchor: ' + spelling)
        value = matches[0][1][:-1]
        if pure:
            valid = value == '来'
        else:
            parsed = RUBY.fullmatch(value)
            valid = parsed is not None and parsed[1] == '来' and parsed[2] == spelling
        if not valid:
            raise ValueError('Unexpected canonical ven anchor: ' + repr(value))
        anchors[spelling] = value
    result = {}; changes = []
    for group, rows in payload.items():
        seen = set(); updated = []
        for index, row in enumerate(rows):
            if group in (GLOBAL, LOCAL) and row[0] in FORMS:
                spelling = row[0]
                if spelling in seen:
                    raise ValueError('Duplicate ven key: ' + spelling)
                seen.add(spelling)
                if row[1] not in (old_value(spelling, pure), anchors[spelling]):
                    raise ValueError('Unreviewed ven value: ' + repr(row))
                new = [row[0], anchors[spelling], *row[2:]]
                if new != row:
                    changes.append({'group': group, 'index': index, 'before': row, 'after': new})
                updated.append(new)
            else:
                updated.append(list(row))
        if group in (GLOBAL, LOCAL) and seen != set(FORMS):
            raise ValueError('Missing ven case variants: ' + group)
        result[group] = updated
    return result, changes


def paths():
    for lang in ('JA', 'ZH', 'KO'):
        yield ROOT / f'Esperanto-Kanji-Ruby-{lang}/app_data/置換リスト_漢字.json', False
    yield ROOT / 'Esperanto-Kanji-Ruby-JA/app_data/置換リスト_漢字_純粋置換.json', True
    for lang in ('JA', 'ZH', 'KO'):
        yield ROOT / f'assignment_editions/legacy/{lang}/kanji.json.gz', False
    yield ROOT / 'assignment_editions/legacy/JA/pure.json.gz', True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--write', action='store_true')
    group.add_argument('--check', action='store_true')
    parser.add_argument('--report', type=Path)
    args = parser.parse_args()
    manifest_path = ROOT / 'assignment_editions/legacy/manifest.json'
    manifest = json.loads(manifest_path.read_bytes())
    repair_key = 'ven_generation_repair_20261114'
    repair = manifest.get(repair_key)
    if repair is None:
        repair = {'root': 'ven', 'canonical_display': '来', 'independent_ve': '哀ⱽ',
                  'reason': 'Repair the generation postprocessor mistaking ven for ve + n. Fixed legacy assignments and identifiers are unchanged.',
                  'forms': list(FORMS), 'groups': [GLOBAL, LOCAL],
                  'changed_values_per_file': 6, 'before_groups': {}}
        manifest[repair_key] = repair
    pending = []; details = []
    for path, pure in paths():
        raw = path.read_bytes()
        decoded = gzip.decompress(raw) if path.suffix == '.gz' else raw
        payload = json.loads(decoded)
        if encoded(payload) != decoded:
            raise ValueError('Unexpected JSON serialization: ' + str(path))
        updated, changes = migrate(payload, pure)
        if migrate(updated, pure)[1]:
            raise AssertionError('Non-idempotent ven repair')
        if len(changes) not in (0, 6):
            raise ValueError('Only all six values may be migrated')
        content = encoded(updated)
        packed = (gzip.compress(content, compresslevel=9, mtime=0)
                  if path.suffix == '.gz' and changes else content if changes else raw)
        rel = path.relative_to(ROOT).as_posix()
        pending.append((path, raw, packed))
        details.append({'path': rel, 'before_sha256': sha(raw), 'after_sha256': sha(packed),
                        'changed_values': len(changes), 'changes': changes})
        if path.suffix == '.gz':
            item = next(x for x in manifest['files'] if 'assignment_editions/' + x['path'] == rel)
            item.update(sha256=sha(packed), bytes=len(packed), decoded_sha256=sha(content), decoded_bytes=len(content))
            if 'groups' in item:
                history = repair['before_groups'].setdefault(item['path'], {})
                for key, rows in updated.items():
                    if key in (GLOBAL, LOCAL):
                        history.setdefault(key, copy.deepcopy(item['groups'][key]))
                        item['groups'][key]['decoded_rows_sha256'] = rows_sha(rows)
                        item['groups'][key]['changed'] = history[key]['changed'] + 3
    manifest['preserved_existing_differences']['inflection_or_forced_decomposition'] = 41
    manifest['policy'] = ('Fixed before the first las assignment change. Ten confirmed stale @ labels '
                          'and one confirmed ven generation defect are aligned to the same old canonical '
                          'table. Assignments, identifiers, rule keys/order/placeholders remain historical. '
                          'Current annotations and engine fixes are shared.')
    manifest_raw = (json.dumps(manifest, ensure_ascii=False, indent=2) + '\n').encode('utf-8')
    pending.append((manifest_path, manifest_path.read_bytes(), manifest_raw))
    changed_files = [str(p.relative_to(ROOT)) for p, old, new in pending if old != new]
    if args.write:
        for path, old, new in pending:
            if old != new:
                temp = path.with_name(path.name + '.ven-tmp')
                temp.write_bytes(new); temp.replace(path)
    elif changed_files:
        raise SystemExit('ven repair missing: ' + ', '.join(changed_files))
    report = {'passed': True, 'write': args.write, 'changed_files': changed_files,
              'changed_values': sum(x['changed_values'] for x in details), 'files': details,
              'legacy_manifest_sha256': sha(manifest_raw)}
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'changed_files': len(changed_files), 'changed_values': report['changed_values']}))


if __name__ == '__main__':
    main()

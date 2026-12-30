"""Root-labelled display migration for user-adopted flan assignment (2026-11-18).

No bare glyph replacements: only the reviewed root labels may move; every other root stays unchanged.
Learning annotations and all rule/decomposition keys are deliberately unchanged.
"""
import argparse,csv,gc,hashlib,json
from pathlib import Path
from reviewed_las_assignment import BREAK,RUBY,FORMAT,CSV_NAME,load_formatter,pure_payload,atomic_bytes

HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
SCOPE_PATH=HERE/'reviewed_flan_20261118.json'
SCOPE=json.loads(SCOPE_PATH.read_bytes())
VALUES={'flan': {'before': '蛋奶', 'after': '饼ᶠ'}}
PRESERVED_SENSES={}
ROOT_ONLY_DISPLAYS = {root: change['after'] for root, change in json.loads(
    (HERE / 'reviewed_singleton_identifiers_20261123.json').read_bytes()
)['assignments'].items()}
if SCOPE.get('schema_version')!=1 or SCOPE['assignments']!=VALUES:
    raise ValueError('Adopted approval scope changed')

def normalize_root(root):
    value=root.lower()
    for old,new in zip(('c^','g^','h^','j^','s^','u^'),'ĉĝĥĵŝŭ'):
        value=value.replace(old,new)
    return value

def is_current_reviewed_value(root,value):
    """Allow earlier review stages to preserve this exact later approval."""
    decision=VALUES.get(normalize_root(root))
    return decision is not None and value==decision['after']

def approved_value(root,value,allow_preserved_sense=False,*,assignments=VALUES):
    normalized=normalize_root(root)
    if allow_preserved_sense and value in PRESERVED_SENSES.get(normalized,set()):
        return value
    decision=assignments.get(normalized)
    if decision is None:return value
    if normalized in ROOT_ONLY_DISPLAYS and ROOT_ONLY_DISPLAYS[normalized] == value:
        return value
    # Replaying the cyclone review must keep the later contextual anti reading.
    if normalized == 'anticiklon' and decision['after'] == '抗ᴬ气旋' and value == '反ᴬ气旋':
        return value
    # Preserve precisely the three subsequent medical om spellings
    # when replaying the 19 and 30 December reviews.
    if (normalized, decision['after'], value) in (
            ('angiom', '脉ᴬᴺ瘤', '脉ᴬᴺ瘤ᴼᴹ'),
            ('granulom', '粒ᴳᴺ瘤', '粒ᴳᴺ瘤ᴼᴹ'),
            ('lipom', '脂ᴸᴵ瘤', '脂ᴸᴵ瘤ᴼᴹ')):
        return value
    # A later approval removes only the identifier on trigon.
    if (normalized == 'trigonometri' and value == '三角计ᴹᵀ'
            and decision['after'] in ('三角ᵀᴿ测ᴹᵀ', '三角ᵀᴿ计ᴹᵀ')):
        return value
    # The previous grouse review may be replayed after the measurement review.
    if normalized == 'trigonometri' and decision['after'] == '三角ᵀᴿ测ᴹᵀ' and value == '三角ᵀᴿ计ᴹᵀ':
        return value
    if value not in (decision['before'],decision['after']):
        raise ValueError(f'Unexpected approved assignment: {root}={value!r}')
    return decision['after']

def migrate_root_map(authority,*,assignments=VALUES):
    if not assignments.keys()<={normalize_root(r) for r in authority}:
        raise ValueError('Missing approved root authority')
    return {r:approved_value(r,v,assignments=assignments) for r,v in authority.items()}

def migrate_word_pairs(words,*,assignments=VALUES):
    result={}
    for word,pairs in words.items():
        updated=[]
        for r,v in pairs:
            display=approved_value(r,v,allow_preserved_sense=True,assignments=assignments)
            updated.append([r,display])
        result[word]=updated
    return result

def migrate_csv(raw,*,assignments=VALUES):
    result=[];seen=set()
    for line in raw.decode('utf-8').splitlines(keepends=True):
        body=line.rstrip('\r\n');ending=line[len(body):];row=next(csv.reader([body]),[])
        if row and normalize_root(row[0]) in assignments:
            key=normalize_root(row[0])
            if key in seen or len(row)!=2 or body!=','.join(row):
                raise ValueError('Unexpected assignment CSV row: '+body)
            seen.add(key);line=row[0]+','+approved_value(row[0],row[1],assignments=assignments)+ending
        result.append(line)
    if seen!=assignments.keys():raise ValueError('Missing approved adopted CSV row')
    return ''.join(result).encode('utf-8')

def migrate_payload(payload,formatter,widths,*,assignments=VALUES):
    result={}
    for group,rows in payload.items():
        updated=[]
        for row in rows:
            def replace(match):
                spelling=BREAK.sub('',match[2])
                if normalize_root(spelling) not in assignments:return match[0]
                display=approved_value(spelling,match[1],allow_preserved_sense=True,assignments=assignments)
                return match[0] if display==match[1] else formatter(spelling,display,FORMAT,widths)
            updated.append([row[0],RUBY.sub(replace,row[1]),*row[2:]])
        result[group]=updated
    return result

def encode(value):return json.dumps(value,ensure_ascii=False).encode('utf-8')

def main(argv=None,*,assignments=VALUES,scope_path=SCOPE_PATH,word_assignments=None,
         payload_transform=migrate_payload,word_transform=migrate_word_pairs,csv_transform=migrate_csv):
    if word_assignments is None:
        word_assignments = assignments
    parser=argparse.ArgumentParser(description=__doc__)
    action=parser.add_mutually_exclusive_group(required=True)
    action.add_argument('--write',action='store_true');action.add_argument('--check',action='store_true')
    parser.add_argument('--report',type=Path);args=parser.parse_args(argv)
    files=[];payloads=[]
    def update(path,raw,new):
        changed=raw!=new
        files.append({'path':path.relative_to(ROOT).as_posix(),'changed':changed,
            'before_sha256':hashlib.sha256(raw).hexdigest(),'after_sha256':hashlib.sha256(new).hexdigest()})
        if args.check and changed:raise ValueError('Adopted data stale: '+str(path))
        if args.write and changed:atomic_bytes(path,new)
    for lang in ('JA','ZH','KO'):
        app=ROOT/f'Esperanto-Kanji-Ruby-{lang}';formatter,widths=load_formatter(app)
        path=app/'app_data/置換リスト_漢字.json';raw=path.read_bytes();before=json.loads(raw)
        after=payload_transform(before,formatter,widths,assignments=assignments)
        payloads.append({'language':lang,'groups':{g:{'rows':len(v),'changed':sum(a!=b for a,b in zip(v,after[g]))} for g,v in before.items()}})
        update(path,raw,encode(after))
        if lang=='JA':
            path=app/'app_data/置換リスト_漢字_純粋置換.json'
            update(path,path.read_bytes(),encode(pure_payload(after)))
        path=app/'app_data'/CSV_NAME;raw=path.read_bytes();update(path,raw,csv_transform(raw,assignments=assignments))
        del before,after,raw;gc.collect()
    path=HERE/'out/kanji_root.csv';raw=path.read_bytes();update(path,raw,csv_transform(raw,assignments=assignments))
    path=HERE/'out/word_kanji.json';raw=path.read_bytes();update(path,raw,encode(word_transform(json.loads(raw),assignments=word_assignments)))
    report={'write':args.write,'scope_sha256':hashlib.sha256(scope_path.read_bytes()).hexdigest(),
            'changed_files':sum(f['changed'] for f in files),'files':files,'payloads':payloads}
    if args.report:args.report.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')
    print({'changed_files':report['changed_files'],'checked_files':len(files)},flush=True)
if __name__=='__main__':main()

"""Apply the approved dot/greft meanings and shared-character identifiers displays while preserving existing rule boundaries."""
import argparse,csv,hashlib,json,subprocess,sys
from pathlib import Path
from reviewed_dot_greft_annotations import migrate_annotation_payload,migrate_word_annotations,migrate_annotation_csv,CSV_LANG
from reviewed_las_assignment import BREAK,RUBY,FORMAT,CSV_NAME,load_formatter,pure_payload,atomic_bytes

HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
SCOPE_PATH=HERE/'reviewed_dot_greft_20261018.json'
SCOPE=json.loads(SCOPE_PATH.read_text(encoding='utf-8'))
VALUES={'greft': {'before': '嫁接', 'after': '移植'}, 'dot': {'before': '嫁妆', 'after': '妆'}, 'tualet': {'before': '妆', 'after': '妆ᵀ'}}
if SCOPE.get('schema_version')!=1 or SCOPE['assignments']!=VALUES:
    raise ValueError('Reviewed dot/greft meanings and shared-character identifiers assignment scope changed')

def normalize_root(root):
    return root.lower()

def approved_value(root,value):
    key=normalize_root(root)
    if key not in VALUES:return value
    decision=VALUES[key]
    if value not in (decision['before'],decision['after']):
        raise ValueError(f'Unexpected reviewed assignment: {root}={value!r}')
    return decision['after']

def migrate_root_map(authority):
    if not VALUES.keys()<={normalize_root(r) for r in authority}:raise ValueError('Missing reviewed assignment authority')
    return {r:approved_value(r,v) for r,v in authority.items()}

def migrate_word_pairs(words):
    return {word:[[r,approved_value(r,v)] for r,v in pairs] for word,pairs in words.items()}

def migrate_csv(raw):
    result=[];seen=set()
    for line in raw.decode('utf-8').splitlines(keepends=True):
        body=line.rstrip('\r\n');ending=line[len(body):];row=next(csv.reader([body]),[])
        if row and row[0] in VALUES:
            if row[0] in seen or len(row)!=2 or body!=','.join(row):
                raise ValueError('Unexpected reviewed CSV row: '+body)
            seen.add(row[0]);line=row[0]+','+approved_value(row[0],row[1])+ending
        result.append(line)
    if seen!=VALUES.keys():raise ValueError('Missing reviewed assignment CSV row')
    return ''.join(result).encode('utf-8')

def migrate_payload(payload,formatter,widths):
    result={}
    for group,rows in payload.items():
        updated=[]
        for row in rows:
            def replace(match):
                spelling=BREAK.sub('',match[2])
                if normalize_root(spelling) not in VALUES:return match[0]
                display=approved_value(spelling,match[1])
                if display==match[1]:return match[0]
                return formatter(spelling,display,FORMAT,widths)
            updated.append([row[0],RUBY.sub(replace,row[1]),*row[2:]])
        result[group]=updated
    return result

def encode(value):return json.dumps(value,ensure_ascii=False).encode('utf-8')

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    action=parser.add_mutually_exclusive_group(required=True)
    action.add_argument('--write',action='store_true');action.add_argument('--check',action='store_true')
    parser.add_argument('--report',type=Path);args=parser.parse_args(argv)
    pending=[];details=[]
    for lang in ('JA','ZH','KO'):
        app=ROOT/f'Esperanto-Kanji-Ruby-{lang}';formatter,widths=load_formatter(app)
        path=app/'app_data/置換リスト_漢字.json';raw=path.read_bytes();before=json.loads(raw)
        after=migrate_payload(before,formatter,widths)
        if migrate_payload(after,formatter,widths)!=after:raise AssertionError('Non-idempotent migration')
        pending.append((path,raw,encode(after)))
        details.append({'language':lang,'groups':{g:{'rows':len(rows),'changed':sum(a!=b for a,b in zip(rows,after[g]))} for g,rows in before.items()}})
        path=app/'app_data'/CSV_NAME;raw=path.read_bytes();pending.append((path,raw,migrate_csv(raw)))
        if lang=='JA':expected_pure=encode(pure_payload(after))
        path=app/'app_data/置換リスト_ルビ.json';raw=path.read_bytes();before_anno=json.loads(raw)
        after_anno=migrate_annotation_payload(before_anno,lang,formatter,widths)
        assert migrate_annotation_payload(after_anno,lang,formatter,widths)==after_anno
        pending.append((path,raw,encode(after_anno)))
        details.append({'language':lang,'kind':'annotation','groups':{g:{'rows':len(rows),'changed':sum(a!=b for a,b in zip(rows,after_anno[g]))} for g,rows in before_anno.items()}})
        path=app/'app_data/word_anno.json';raw=path.read_bytes();pending.append((path,raw,encode(migrate_word_annotations(json.loads(raw),lang))))
        for name,csvlang in CSV_LANG.items():
            path=app/'app_data'/name
            if path.exists():
                raw=path.read_bytes();pending.append((path,raw,migrate_annotation_csv(raw,csvlang)))
    path=HERE/'out/kanji_root.csv';raw=path.read_bytes();pending.append((path,raw,migrate_csv(raw)))
    path=HERE/'out/word_kanji.json';raw=path.read_bytes();pending.append((path,raw,encode(migrate_word_pairs(json.loads(raw)))))
    for lang in ('ja','zh','ko'):
        path=HERE/f'out/word_anno_{lang}.json';raw=path.read_bytes();pending.append((path,raw,encode(migrate_word_annotations(json.loads(raw),lang))))
        path=HERE/f'out/anno_root_{lang}.csv';raw=path.read_bytes();pending.append((path,raw,migrate_annotation_csv(raw,lang)))
    pure=ROOT/'Esperanto-Kanji-Ruby-JA/app_data/置換リスト_漢字_純粋置換.json'
    pending.append((pure,pure.read_bytes(),expected_pure))
    changed=[p for p,b,a in pending if b!=a]
    if args.check and changed:raise SystemExit('Reviewed assignment stale: '+', '.join(str(p.relative_to(ROOT)) for p in changed))
    if args.write:
        for path,before,after in pending:
            if path!=pure and before!=after:atomic_bytes(path,after)
        subprocess.run([sys.executable,'-B',str(HERE/'derive_pure_kanji.py')],check=True)
        if pure.read_bytes()!=expected_pure:raise ValueError('Pure derivation differs')
    report={'scope_sha256':hashlib.sha256(SCOPE_PATH.read_bytes()).hexdigest(),'write':args.write,
            'changed_files':len(changed),'payloads':details,
            'files':[{'path':p.relative_to(ROOT).as_posix(),'before_sha256':hashlib.sha256(b).hexdigest(),'after_sha256':hashlib.sha256(a).hexdigest()} for p,b,a in pending]}
    if args.report:args.report.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'changed_files':len(changed),'checked_files':len(pending)}))
if __name__=='__main__':main()

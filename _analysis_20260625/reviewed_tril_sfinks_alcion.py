"""Root-labelled display migration for tril, sfinks and alcion user-adopted 2026-10-21 assignments.

No bare glyph replacements: only the named roots and the alced identifier follow-up may move.
Learning annotations and all rule/decomposition keys are deliberately unchanged.
"""
import argparse,csv,gc,hashlib,json
from pathlib import Path
from reviewed_las_assignment import BREAK,RUBY,FORMAT,CSV_NAME,load_formatter,pure_payload,atomic_bytes

HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
SCOPE_PATH=HERE/'reviewed_tril_sfinks_alcion_20261021.json'
SCOPE=json.loads(SCOPE_PATH.read_bytes())
VALUES={'tril': {'before': '颤歌', 'after': '颤音'}, 'sfinks': {'before': '狮面', 'after': '人面狮'}, 'alcion': {'before': '翠鸟', 'after': '鸟ᴬᴸ'}, 'alced': {'before': '鸟ᴬᴸ', 'after': '鸟ᴬᴰ'}}
if SCOPE.get('schema_version')!=1 or SCOPE['assignments']!=VALUES:
    raise ValueError('Tril/sfinks/alcion approval scope changed')

def normalize_root(root):
    return root.lower().replace('u^','ŭ')

def is_current_reviewed_value(root,value):
    """Allow earlier review stages to preserve this exact later approval."""
    decision=VALUES.get(normalize_root(root))
    return decision is not None and value==decision['after']

def approved_value(root,value):
    decision=VALUES.get(normalize_root(root))
    if decision is None:return value
    if value not in (decision['before'],decision['after']):
        raise ValueError(f'Unexpected approved assignment: {root}={value!r}')
    return decision['after']

def migrate_root_map(authority):
    if not VALUES.keys()<={normalize_root(r) for r in authority}:
        raise ValueError('Missing approved root authority')
    return {r:approved_value(r,v) for r,v in authority.items()}

def migrate_word_pairs(words):
    return {word:[[r,approved_value(r,v)] for r,v in pairs] for word,pairs in words.items()}

def migrate_csv(raw):
    result=[];seen=set()
    for line in raw.decode('utf-8').splitlines(keepends=True):
        body=line.rstrip('\r\n');ending=line[len(body):];row=next(csv.reader([body]),[])
        if row and normalize_root(row[0]) in VALUES:
            key=normalize_root(row[0])
            if key in seen or len(row)!=2 or body!=','.join(row):
                raise ValueError('Unexpected assignment CSV row: '+body)
            seen.add(key);line=row[0]+','+approved_value(row[0],row[1])+ending
        result.append(line)
    if seen!=VALUES.keys():raise ValueError('Missing tril/sfinks/alcion CSV row')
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
                return match[0] if display==match[1] else formatter(spelling,display,FORMAT,widths)
            updated.append([row[0],RUBY.sub(replace,row[1]),*row[2:]])
        result[group]=updated
    return result

def encode(value):return json.dumps(value,ensure_ascii=False).encode('utf-8')

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    action=parser.add_mutually_exclusive_group(required=True)
    action.add_argument('--write',action='store_true');action.add_argument('--check',action='store_true')
    parser.add_argument('--report',type=Path);args=parser.parse_args(argv)
    files=[];payloads=[]
    def update(path,raw,new):
        changed=raw!=new
        files.append({'path':path.relative_to(ROOT).as_posix(),'changed':changed,
            'before_sha256':hashlib.sha256(raw).hexdigest(),'after_sha256':hashlib.sha256(new).hexdigest()})
        if args.check and changed:raise ValueError('Tril/sfinks/alcion data stale: '+str(path))
        if args.write and changed:atomic_bytes(path,new)
    for lang in ('JA','ZH','KO'):
        app=ROOT/f'Esperanto-Kanji-Ruby-{lang}';formatter,widths=load_formatter(app)
        path=app/'app_data/置換リスト_漢字.json';raw=path.read_bytes();before=json.loads(raw)
        after=migrate_payload(before,formatter,widths)
        payloads.append({'language':lang,'groups':{g:{'rows':len(v),'changed':sum(a!=b for a,b in zip(v,after[g]))} for g,v in before.items()}})
        update(path,raw,encode(after))
        if lang=='JA':
            path=app/'app_data/置換リスト_漢字_純粋置換.json'
            update(path,path.read_bytes(),encode(pure_payload(after)))
        path=app/'app_data'/CSV_NAME;raw=path.read_bytes();update(path,raw,migrate_csv(raw))
        del before,after,raw;gc.collect()
    path=HERE/'out/kanji_root.csv';raw=path.read_bytes();update(path,raw,migrate_csv(raw))
    path=HERE/'out/word_kanji.json';raw=path.read_bytes();update(path,raw,encode(migrate_word_pairs(json.loads(raw))))
    report={'write':args.write,'scope_sha256':hashlib.sha256(SCOPE_PATH.read_bytes()).hexdigest(),
            'changed_files':sum(f['changed'] for f in files),'files':files,'payloads':payloads}
    if args.report:args.report.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')
    print({'changed_files':report['changed_files'],'checked_files':len(files)},flush=True)
if __name__=='__main__':main()

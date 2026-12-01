"""Keep the adopted Chinese elegi gloss consistent without changing boundaries.

Only the exact elegi label moves from 挽歌 to 哀歌. Both denote an elegy;
哀歌 also covers non-funeral mourning. JA/KO and other senses are unchanged.
"""
import argparse,csv,gc,hashlib,json
from pathlib import Path
from reviewed_las_assignment import BREAK,RUBY,load_formatter,atomic_bytes
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
RUBY_FORMAT='HTML格式_Ruby文字_大小调整'

def reviewed_meaning(root,value,language):
    if language.upper()!='ZH' or root.lower()!='elegi':return value
    if value not in ('挽歌','哀歌'):raise ValueError(f'Unexpected elegi gloss: {value!r}')
    return '哀歌'

def migrate_word_annotations(words,language):
    return {key:[[r,reviewed_meaning(r,v,language)] for r,v in pairs] for key,pairs in words.items()}

def migrate_annotation_payload(payload,language,formatter,widths):
    result={}
    for group,rows in payload.items():
        updated=[]
        for row in rows:
            def replace(match):
                spelling=BREAK.sub('',match[1]);root=spelling.lower()
                if language.upper()!='ZH' or root!='elegi':return match[0]
                plain=BREAK.sub('',match[2]);value=reviewed_meaning(root,plain,language)
                return match[0] if value==plain else formatter(spelling,value,RUBY_FORMAT,widths)
            updated.append([row[0],RUBY.sub(replace,row[1]),*row[2:]])
        result[group]=updated
    return result

def migrate_annotation_csv(raw,language):
    result=[];seen=0
    for line in raw.decode('utf-8').splitlines(keepends=True):
        body=line.rstrip('\r\n');ending=line[len(body):];row=next(csv.reader([body]),[])
        if row and row[0]=='elegi':
            if len(row)!=2 or body!=','.join(row):raise ValueError('Unexpected elegi annotation CSV')
            seen+=1;line=row[0]+','+reviewed_meaning(row[0],row[1],language)+ending
        result.append(line)
    if seen!=1:raise ValueError('Missing/duplicate elegi annotation CSV row')
    return ''.join(result).encode('utf-8')

def encode(value):return json.dumps(value,ensure_ascii=False).encode('utf-8')

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    action=parser.add_mutually_exclusive_group(required=True)
    action.add_argument('--write',action='store_true');action.add_argument('--check',action='store_true')
    parser.add_argument('--report',type=Path);args=parser.parse_args(argv)
    files=[];pending=[]
    def prepare(path,new):
        raw=path.read_bytes();changed=raw!=new
        files.append({'path':path.relative_to(ROOT).as_posix(),'changed':changed,'before_sha256':hashlib.sha256(raw).hexdigest(),'after_sha256':hashlib.sha256(new).hexdigest()})
        if args.check and changed:raise ValueError('Elegi annotation stale: '+str(path))
        if args.write and changed:pending.append((path,new))
    app=ROOT/'Esperanto-Kanji-Ruby-ZH';data=app/'app_data'
    formatter,widths=load_formatter(app)
    path=data/'置換リスト_ルビ.json';before=json.loads(path.read_bytes())
    after=migrate_annotation_payload(before,'ZH',formatter,widths)
    changed_rows=sum(a!=b for g,rows in before.items() for a,b in zip(rows,after[g]))
    prepare(path,encode(after));del before,after;gc.collect()
    for path in (HERE/'out/word_anno_zh.json',data/'word_anno.json'):
        prepare(path,encode(migrate_word_annotations(json.loads(path.read_bytes()),'ZH')))
    for path in (HERE/'out/anno_root_zh.csv',data/'世界语词根-中文注释对应列表.csv'):
        prepare(path,migrate_annotation_csv(path.read_bytes(),'ZH'))
    for path,new in pending:atomic_bytes(path,new)
    report={'write':args.write,'changed_files':sum(f['changed'] for f in files),'changed_rows':changed_rows,'files':files}
    if args.report:args.report.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')
    print({'changed_files':report['changed_files'],'changed_rows':changed_rows,'checked_files':len(files)},flush=True)
if __name__=='__main__':main()

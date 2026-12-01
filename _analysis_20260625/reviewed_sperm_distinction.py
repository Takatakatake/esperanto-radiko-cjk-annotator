"""Reviewed sperm-cell/semen distinction; preserve unrelated meanings and segmentation."""
import argparse,csv,hashlib,json,subprocess,sys
from pathlib import Path
from reviewed_las_assignment import BREAK,RUBY,FORMAT,CSV_NAME,load_formatter,pure_payload,atomic_bytes
from reviewed_sperm_distinction_annotations import (migrate_annotation_payload,migrate_word_annotations,migrate_annotation_csv,CSV_LANG)
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
SCOPE_PATH=HERE/'reviewed_sperm_distinction_20261018.json'
SCOPE=json.loads(SCOPE_PATH.read_text(encoding='utf-8'))
VALUES={'spermat':{'before':'精ˢ','after':'精子'},'spermati':{'before':'精ˢᴵ','after':'精子ˢᴵ'},'spermatocit':{'before':'精ˢ胞ᶜᴵ','after':'精子胞ᶜᴵ'},'spermatofit':{'before':'精ˢ植ᶠ','after':'精子植ᶠ'},'spermatogenez':{'before':'精ˢ源ᴳ','after':'精子源ᴳ'},'spermatozo':{'before':None,'after':'精子ˢᶻ'},'silf':{'before':'精ˢᴸ','after':'精ˢ'}}
if SCOPE.get('schema_version')!=1 or SCOPE['assignments']!=VALUES:raise ValueError('Reviewed sperm distinction scope changed')
GLOBAL='全域替换用のリスト(列表)型配列(replacements_final_list)'
LOCAL='局部文字替换用のリスト(列表)型配列(replacements_list_for_localized_string)'
def approved_value(root,value):
 root=root.lower()
 if root not in VALUES:return value
 v=VALUES[root];allowed=(v['before'],v['after'])
 if root=='spermatozo':allowed+=(root,)
 if value not in allowed:raise ValueError(f'Unreviewed sperm distinction: {root}={value!r}')
 return v['after']
def is_current_reviewed_value(root,value):
 return root.lower() in VALUES and value==VALUES[root.lower()]['after']
def migrate_root_map(authority):
 if not (VALUES.keys()-{'spermatozo'})<=authority.keys():raise ValueError('Missing reviewed root')
 result={r:approved_value(r,v) for r,v in authority.items()}
 result['spermatozo']=approved_value('spermatozo',result.get('spermatozo'))
 return result
def migrate_word_pairs(words):
 result={w:[[r,approved_value(r,v)] for r,v in pairs] for w,pairs in words.items()}
 for r in ('spermat','spermatozo'):
  expected=[[r,VALUES[r]['after']]]
  if r in result and result[r]!=expected:raise ValueError('Unreviewed whole root decomposition: '+r)
  result[r]=expected
 return result
def migrate_csv(raw):
 result=[];seen=set();text=raw.decode('utf-8')
 for line in text.splitlines(keepends=True):
  body=line.rstrip('\r\n');ending=line[len(body):];row=next(csv.reader([body]),[])
  if row and row[0] in VALUES:
   if row[0] in seen or len(row)!=2 or body!=','.join(row):raise ValueError('Unexpected reviewed CSV row')
   seen.add(row[0]);line=row[0]+','+approved_value(row[0],row[1])+ending
  result.append(line)
 if not (VALUES.keys()-{'spermatozo'})<=seen:raise ValueError('Missing reviewed CSV root')
 if 'spermatozo' not in seen:
  ending='\r\n' if '\r\n' in text else '\n'
  if result and not result[-1].endswith(('\r','\n')):result[-1]+=ending
  result.append('spermatozo,精子ˢᶻ'+ending)
 return ''.join(result).encode('utf-8')
def add_reviewed_anchor(payload,group,root,display,formatter,widths,prefix):
 """Add only missing reviewed root anchors, before shorter matching prefixes.

 Existing rows keep every relative position and placeholder. Longer identities
 (including spermatid/spermatogoni) remain before the new spermat fallback.
 """
 forms=(root,root.upper(),root.title());rows=payload[group];add=[]
 used={r[2] for rr in payload.values() for r in rr}
 owned=[r for r in rows if r[0] in forms and prefix in r[2]]
 if owned:
  rows[:]=[r for r in rows if r not in owned]
  add.extend(owned)
 for i,spelling in enumerate(forms):
  found=[r for r in rows if r[0]==spelling]
  if len(found)>1:raise ValueError('Duplicate root anchor: '+spelling)
  if found or any(r[0]==spelling for r in owned):continue
  marker='$' if group==GLOBAL else '@'
  token=f'{marker}{prefix}{i}{marker}'
  if token in used:raise ValueError('Reviewed placeholder collision')
  add.append([spelling,formatter(spelling,display,FORMAT,widths),token]);used.add(token)
 if add:
  # Declined shorter roots (e.g. matojn inside spermatojn) also precede the
  # bare sperm rule. The reviewed root must precede those overlapping rules.
  forms_for_order=[root+tail for tail in ('','o','on','oj','ojn','a','an','aj','ajn','e','i','as','is','os','us','u')]
  def overlaps(row):
   key=row[0].lower()
   if not key or len(key)>=len(root):return False
   return any(key in word for word in forms_for_order) if group==GLOBAL else root.startswith(key)
  at=next((i for i,r in enumerate(rows) if overlaps(r)),None)
  if at is None:raise ValueError('Missing shorter-root insertion anchor: '+root)
  rows[at:at]=add
def migrate_payload(payload,formatter,widths):
 result={}
 for group,rows in payload.items():
  updated=[]
  for row in rows:
   def visit(m):
    spelling=BREAK.sub('',m[2]);root=spelling.lower()
    if root not in VALUES:return m[0]
    value=approved_value(root,m[1])
    return m[0] if value==m[1] else formatter(spelling,value,FORMAT,widths)
   value=RUBY.sub(visit,row[1])
   if row[0].lower() in ('spermatozo','spermat'):
    wanted=formatter(row[0],VALUES[row[0].lower()]['after'],FORMAT,widths)
    if value not in (row[0],wanted):raise ValueError('Unreviewed root anchor: '+str(row))
    value=wanted
   updated.append([row[0],value,*row[2:]])
  result[group]=updated
 for spelling in ('spermatozo','SPERMATOZO','Spermatozo'):
  if len([r for r in result[GLOBAL] if r[0]==spelling])!=1:raise ValueError('Missing spermatozo global identity')
 add_reviewed_anchor(result,GLOBAL,'spermat','精子',formatter,widths,'R20261018SG')
 add_reviewed_anchor(result,LOCAL,'spermatozo','精子ˢᶻ',formatter,widths,'R20261018SL')
 return result
def encode(value):return json.dumps(value,ensure_ascii=False).encode('utf-8')
def main(argv=None):
 p=argparse.ArgumentParser(description=__doc__);g=p.add_mutually_exclusive_group(required=True)
 g.add_argument('--write',action='store_true');g.add_argument('--check',action='store_true');p.add_argument('--report',type=Path);a=p.parse_args(argv)
 pending=[];details=[]
 for lang in ('JA','ZH','KO'):
  app=ROOT/f'Esperanto-Kanji-Ruby-{lang}';formatter,widths=load_formatter(app)
  for name,fn in (('置換リスト_漢字.json',lambda x:migrate_payload(x,formatter,widths)),('置換リスト_ルビ.json',lambda x:migrate_annotation_payload(x,lang,formatter,widths))):
   path=app/'app_data'/name;raw=path.read_bytes();before=json.loads(raw);after=fn(before)
   if fn(after)!=after:raise AssertionError('Non-idempotent '+name)
   pending.append((path,raw,encode(after)))
   counts={}
   for key,rows in before.items():
    bykey={(r[0],r[2]):r for r in after[key]}
    counts[key]={'before':len(rows),'after':len(after[key]),'existing_changed':sum(r!=bykey[(r[0],r[2])] for r in rows)}
   details.append({'language':lang,'file':name,'groups':counts})
   if lang=='JA' and name=='置換リスト_漢字.json':expected_pure=encode(pure_payload(after))
  path=app/'app_data'/CSV_NAME;raw=path.read_bytes();pending.append((path,raw,migrate_csv(raw)))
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
 pure=ROOT/'Esperanto-Kanji-Ruby-JA/app_data/置換リスト_漢字_純粋置換.json';pending.append((pure,pure.read_bytes(),expected_pure))
 changed=[str(p.relative_to(ROOT)) for p,b,v in pending if b!=v]
 if a.check and changed:raise SystemExit('Sperm distinction stale: '+', '.join(changed))
 if a.write:
  for path,before,after in pending:
   if path!=pure and before!=after:atomic_bytes(path,after)
  subprocess.run([sys.executable,'-B',str(HERE/'derive_pure_kanji.py')],check=True)
  if pure.read_bytes()!=expected_pure:raise ValueError('Pure derivation differs')
 report={'scope_sha256':hashlib.sha256(SCOPE_PATH.read_bytes()).hexdigest(),'write':a.write,'changed_files':len(changed),'payloads':details,'files':[{'path':str(p.relative_to(ROOT)).replace('\\','/'),'before_sha256':hashlib.sha256(b).hexdigest(),'after_sha256':hashlib.sha256(v).hexdigest()} for p,b,v in pending]}
 if a.report:a.report.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
 print(json.dumps({'changed_files':len(changed),'checked_files':len(pending)}))
if __name__=='__main__':main()

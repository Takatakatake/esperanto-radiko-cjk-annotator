"""Preserve dot's property/endowment and greft's plant/tissue meanings."""
import csv,re
from reviewed_las_assignment import BREAK,RUBY
RUBY_FORMAT='HTML格式_Ruby文字_大小调整'
CSV_LANG={'エスペラント語根-日本語訳ルビ対応リスト.csv':'JA','世界语词根-中文注释对应列表.csv':'ZH','에스페란토 어근-한국어 번역 루비 대응 목록.csv':'KO'}
OLD={'JA':{'dot':'持参金','greft':'移植'},'ZH':{'dot':'嫁妆','greft':'嫁接'},'KO':{'dot':'지참금','greft':'이식'}}
NEW={
 'JA':{'dot':'持参金・婚姻財産／（転義）資質などを与える','greft':'接ぎ木／組織・器官の移植','endow':'資質などを与える','medical':'組織・器官の移植','plant':'接ぎ木'},
 'ZH':{'dot':'嫁妆、婚姻财产／（转义）赋予资质等','greft':'嫁接／组织、器官移植','endow':'赋予资质等','medical':'组织、器官移植','plant':'嫁接'},
 'KO':{'dot':'지참금·혼인 재산／（비유）자질 등을 부여하다','greft':'접목／조직·기관 이식','endow':'자질 등을 부여하다','medical':'조직·기관 이식','plant':'접목'},
}

def expected(root,language,context):
 root=root.lower();lang=language.upper();key=context.replace('/','').strip().lower()
 if root=='dot':return NEW[lang]['endow'] if 'naturdot' in key else NEW[lang]['dot']
 if root=='greft':
  if 'korgreft' in key:return NEW[lang]['medical']
  if 'burĝongreft' in key or 'greftobaz' in key:return NEW[lang]['plant']
  return NEW[lang]['greft']
 raise ValueError('Unknown reviewed annotation root: '+root)

def reviewed_meaning(root,value,language,context):
 root=root.lower();lang=language.upper()
 if root not in OLD[lang]:return value
 wanted=expected(root,lang,context)
 if value not in (OLD[lang][root],wanted):raise ValueError(f'Unexpected dot/greft gloss: {root}={value!r} in {context}')
 return wanted

def migrate_word_annotations(words,language):
 return {key:[[r,reviewed_meaning(r,v,language,key)] for r,v in pairs] for key,pairs in words.items()}

def migrate_annotation_payload(payload,language,formatter,widths):
 result={}
 for group,rows in payload.items():
  updated=[]
  for row in rows:
   def visit(m):
    spelling=BREAK.sub('',m[1]);root=spelling.lower()
    if root not in OLD[language.upper()]:return m[0]
    plain=BREAK.sub('',m[2]);value=reviewed_meaning(root,plain,language,row[0])
    return m[0] if value==plain else formatter(spelling,value,RUBY_FORMAT,widths)
   updated.append([row[0],RUBY.sub(visit,row[1]),*row[2:]])
  result[group]=updated
 return result

def migrate_annotation_csv(raw,language):
 lang=language.upper();result=[];seen=set()
 for line in raw.decode('utf-8').splitlines(keepends=True):
  body=line.rstrip('\r\n');ending=line[len(body):];row=next(csv.reader([body]),[])
  if row and row[0] in OLD[lang]:
   if row[0] in seen or len(row)!=2 or body!=','.join(row):raise ValueError('Unexpected reviewed annotation CSV row')
   seen.add(row[0]);line=row[0]+','+reviewed_meaning(row[0],row[1],lang,row[0])+ending
  result.append(line)
 return ''.join(result).encode('utf-8')

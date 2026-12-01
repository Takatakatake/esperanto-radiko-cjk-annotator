"""Preserve the three reviewed lexical meanings in complete annotation pieces.

The source spelling, segmentation, linking vowels, suffix glosses, placeholders,
and every non-target annotation stay unchanged. Independent expected glosses
are asserted by test_nostalgi_onk_fortres_assignments.py.
"""
import csv,re
RUBY=re.compile(r'<ruby>(.*?)<rt[^>]*>(.*?)</rt></ruby>',re.S)
BREAK=re.compile(r'<br\s*/?>',re.I)
RUBY_FORMAT='HTML格式_Ruby文字_大小调整'
CSV_LANG={'エスペラント語根-日本語訳ルビ対応リスト.csv':'JA','世界语词根-中文注释对应列表.csv':'ZH','에스페란토 어근-한국어 번역 루비 대응 목록.csv':'KO'}
NEW={
 'JA':{'nostalgi':'郷愁・懐かしさや憧れに伴う悲しさ','onk':'腫瘍（特に悪性）','fortres':'大規模で堅固な要塞'},
 'ZH':{'nostalgi':'思乡、怀旧或渴望引起的悲伤','onk':'肿瘤（尤指恶性）','fortres':'大型坚固要塞'},
 'KO':{'nostalgi':'향수·그리움·갈망의 슬픔','onk':'종양（특히 악성）','fortres':'크고 견고한 요새'},
}
OLD={
 'JA':{'nostalgi':{'郷愁'},'onk':{'腫瘍'},'fortres':{'要塞'}},
 'ZH':{'nostalgi':{'乡愁','怀旧'},'onk':{'肿瘤'},'fortres':{'堡垒'}},
 'KO':{'nostalgi':{'향수','향수(鄕愁)'},'onk':{'종양'},'fortres':{'요새'}},
}
def plain(text):return re.sub(r'<[^>]*>','',text)
def gloss(language,root,value):
 language=language.upper();root=root.lower();value=BREAK.sub('',value)
 if root not in NEW[language]:return value
 if value not in OLD[language][root]|{NEW[language][root]}:
  raise ValueError(f'Unreviewed annotation: {language}/{root}={value!r}')
 return NEW[language][root]
def migrate_annotation_payload(payload,language,formatter,widths):
 result={}
 for group,rows in payload.items():
  updated=[]
  for row in rows:
   def visit(match):
    spelling=plain(match[1]);root=spelling.lower()
    if root not in NEW[language.upper()]:return match[0]
    meaning=gloss(language,root,match[2])
    if meaning==BREAK.sub('',match[2]):return match[0]
    return formatter(spelling,meaning,RUBY_FORMAT,widths)
   updated.append([row[0],RUBY.sub(visit,row[1]),*row[2:]])
  result[group]=updated
 return result
def migrate_word_annotations(words,language):
 return {word:[[piece,gloss(language,piece,value) if piece.lower() in NEW[language.upper()] else value] for piece,value in pairs] for word,pairs in words.items()}
def migrate_annotation_csv(raw,language):
 result=[];seen=set()
 for line in raw.decode('utf-8').splitlines(keepends=True):
  body=line.rstrip('\r\n');ending=line[len(body):];row=next(csv.reader([body]),[])
  if row and row[0] in NEW[language.upper()]:
   if row[0] in seen or len(row)!=2 or body!=','.join(row):raise ValueError('Unexpected reviewed annotation CSV row')
   seen.add(row[0]);line=row[0]+','+gloss(language,row[0],row[1])+ending
  result.append(line)
 if not seen:raise ValueError('No reviewed annotation roots in language CSV')
 return ''.join(result).encode('utf-8')

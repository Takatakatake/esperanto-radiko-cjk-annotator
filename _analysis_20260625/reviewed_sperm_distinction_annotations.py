"""Context-specific reviewed semen/cell/seed annotations; never replace text globally."""
import csv,re
RUBY=re.compile(r'<ruby>(.*?)<rt[^>]*>(.*?)</rt></ruby>',re.S)
BREAK=re.compile(r'<br\s*/?>',re.I)
RUBY_FORMAT='HTML格式_Ruby文字_大小调整'
CSV_LANG={'エスペラント語根-日本語訳ルビ対応リスト.csv':'JA','世界语词根-中文注释对应列表.csv':'ZH','에스페란토 어근-한국어 번역 루비 대응 목록.csv':'KO'}
NEW={
 'JA':{'sperm':'精液','spermat':'精子／種子（複合語要素）','spermati':'植物の不動性生殖細胞'},
 'ZH':{'sperm':'精液','spermat':'精子／种子（复合词成分）','spermati':'植物的不动生殖细胞'},
 'KO':{'sperm':'정액','spermat':'정자／종자（복합어 요소）','spermati':'식물의 비운동성 생식세포'},
}
OLD={'JA':{'sperm':{'精子','精液','[生]精液','種子'},'spermat':{'精子'},'spermati':{'精子'}},'ZH':{'sperm':{'精子','精液','种子'},'spermat':{'精子'},'spermati':{'精胞'}},'KO':{'sperm':{'정자','정액','씨','종자'},'spermat':{'정자'},'spermati':{'정자'}}}
SEED={'JA':'種子','ZH':'种子','KO':'씨'}
WHOLE={'JA':{'spermatocit':'精母細胞','spermatogenez':'精子形成'},'ZH':{'spermatocit':'精母细胞','spermatogenez':'精子形成'},'KO':{'spermatocit':'정모세포','spermatogenez':'정자 형성'}}
SPERM_GENERAL={'sperm','spermo','sperma','spermon','spermoj','spermojn','sperman','spermaj','spermajn','spermuj','spermelĵet','spermodukt','spermosak','spermotubet'}
def plain(s):return re.sub('<[^>]*>','',s)
def gloss(lang,root,value,context=None):
 lang=lang.upper();root=root.lower();value=BREAK.sub('',value)
 if root not in NEW[lang]:return value
 if value not in OLD[lang][root]|{NEW[lang][root]}:raise ValueError(f'Unreviewed annotation {lang}/{context}/{root}={value!r}')
 word=(context or root).lower().replace('/','').strip()
 if root=='sperm':
  if word in ('endosperm','perisperm'):return SEED[lang]
  if word=='spermicid':return value # spermicide attacks cells; retain the correct cell sense.
  if word not in SPERM_GENERAL:raise ValueError('Unreviewed sperm context: '+word)
  if value in ('精液','[生]精液','정액'):return value
  return NEW[lang][root]
 if root=='spermat' and word in ('spermatocit','spermatogenez'):return value
 return NEW[lang][root]
def migrate_annotation_payload(payload,lang,formatter,widths,add_new_anchor=True):
 lang=lang.upper();result={}
 for group,rows in payload.items():
  updated=[]
  for row in rows:
   def visit(m):
    spelling=plain(m[1]);root=spelling.lower()
    if root not in NEW[lang]:return m[0]
    value=gloss(lang,root,m[2],row[0])
    if value==BREAK.sub('',m[2]):return m[0]
    return formatter(spelling,value,RUBY_FORMAT,widths)
   updated.append([row[0],RUBY.sub(visit,row[1]),*row[2:]])
  result[group]=updated
 # The independently approved spermat unit must also exist in normal annotation.
 from reviewed_sperm_distinction import GLOBAL,LOCAL,add_reviewed_anchor
 # add_reviewed_anchor accepts the Hanzi formatter contract; bind Ruby mode here.
 def render(spelling,display,_fmt,w):return formatter(spelling,display,RUBY_FORMAT,w)
 if add_new_anchor:add_reviewed_anchor(result,GLOBAL,'spermat',NEW[lang]['spermat'],render,widths,'R20261018SA')
 if add_new_anchor:
  # @ compound probes retain their original spermat/o/component boundaries.
  # The ordinary cit root still means quote; only this cell context is changed.
  for index,root in enumerate(('spermatocit','spermatogenez')):
   component='cit' if root.endswith('cit') else 'genez'
   cell={'JA':'精子','ZH':'精子','KO':'정자'}[lang]
   tail=({'JA':'細胞','ZH':'细胞','KO':'세포'} if component=='cit' else {'JA':'発生','ZH':'发生','KO':'발생'})[lang]
   additions=[];rows=result[LOCAL]
   for case,word in enumerate((root,root.upper(),root.title())):
    value=formatter(word[:7],cell,RUBY_FORMAT,widths)+word[7]+formatter(word[8:],tail,RUBY_FORMAT,widths)
    found=[r for r in rows if r[0]==word]
    if len(found)>1:raise ValueError('Duplicate contextual root')
    if found:
     row=found[0];allowed=formatter(word,WHOLE[lang][root],RUBY_FORMAT,widths)
     if row[1] not in (value,allowed):raise ValueError('Unexpected contextual compound annotation')
     row[1]=value
    else:
     token=f'@R20261018SC{index}{case}@'
     if any(r[2]==token for rr in result.values() for r in rr):raise ValueError('Context placeholder collision')
     additions.append([word,value,token])
   if additions:
    at=next((i for i,r in enumerate(rows) if r[0].lower()=='spermat'),None)
    if at is None:raise ValueError('Missing spermat local context anchor')
    rows[at:at]=additions
 else:
  # Historical pinned stages precede this review. Defer the newly introduced
  # source anchors to the final migration, retaining their older key counts.
  result[GLOBAL]=[r for r in result[GLOBAL] if r[0].lower()!='spermat']
  for r in result[LOCAL]:
   if r[0].lower() in WHOLE[lang]:
    if r[1]!=formatter(r[0],WHOLE[lang][r[0].lower()],RUBY_FORMAT,widths):raise ValueError('Unexpected early contextual source')
  result[LOCAL]=[r for r in result[LOCAL] if r[0].lower() not in WHOLE[lang]]
 return result
def migrate_word_annotations(words,lang):
 lang=lang.upper()
 result={w:[[r,gloss(lang,r,v,w) if r.lower() in NEW[lang] else v] for r,v in pairs] for w,pairs in words.items()}
 expected=[['spermat',NEW[lang]['spermat']]]
 if 'spermat' in result and result['spermat']!=expected:raise ValueError('Unexpected spermat annotation decomposition')
 result['spermat']=expected
 return result
def migrate_annotation_csv(raw,lang):
 lang=lang.upper();result=[];seen=set();whole_seen=set()
 for line in raw.decode('utf-8').splitlines(keepends=True):
  body=line.rstrip('\r\n');ending=line[len(body):];row=next(csv.reader([body]),[])
  if row and row[0] in NEW[lang]:
   if row[0] in seen or len(row)!=2 or body!=','.join(row):raise ValueError('Unexpected annotation CSV')
   seen.add(row[0]);line=row[0]+','+gloss(lang,row[0],row[1])+ending
  if row and row[0] in WHOLE[lang]:
   if len(row)!=2 or row[0] in whole_seen or row[1]!=WHOLE[lang][row[0]]:raise ValueError('Unreviewed whole annotation row')
   whole_seen.add(row[0])
  result.append(line)
 if not seen:raise ValueError('Missing sperm annotation row')
 if 'spermat' in seen:
  ending='\r\n' if b'\r\n' in raw else '\n'
  for root,meaning in WHOLE[lang].items():
   if root not in whole_seen:result.append(root+','+meaning+ending)
 return ''.join(result).encode('utf-8')

"""Keep fraj's egg-mass sense explicit without turning verbal contexts into nouns.

Only complete fraj ruby pieces / word-annotation pairs are touched. Existing
source spelling, segmentation, suffix ruby, rule order and placeholders remain.
The root CSV and explicit @/manual roots show the lexical noun sense; ordinary
verbal suffixes and ad/participle/causative contexts retain the spawning sense.
"""
import csv,re

RUBY=re.compile(r'<ruby>(.*?)<rt[^>]*>(.*?)</rt></ruby>',re.S)
BREAK=re.compile(r'<br\s*/?>',re.I)
RUBY_FORMAT='HTML格式_Ruby文字_大小调整'
LOCAL='局部文字替换用のリスト(列表)型配列(replacements_list_for_localized_string)'
NOUN={'JA':'魚・カエルなどの卵の集まり','ZH':'鱼、蛙等的卵块','KO':'물고기·개구리 등의 알 덩어리'}
VERB={'JA':'産卵する','ZH':'产卵','KO':'산란하다'}
OLD={'JA':{'産卵する','[生]卵塊'},'ZH':{'卵','卵块'},'KO':{'알','알 덩어리'}}
CSV_LANG={'エスペラント語根-日本語訳ルビ対応リスト.csv':'JA','世界语词根-中文注释对应列表.csv':'ZH','에스페란토 어근-한국어 번역 루비 대응 목록.csv':'KO'}
VERBAL_PREFIXES=('ad','ant','int','ont','at','it','ot','ig','iĝ')
VERBAL_ENDINGS={'as','is','os','us','i','u'}

def plain(text):
    return re.sub(r'<[^>]*>','',text)

def original(text):
    return plain(RUBY.sub(lambda m:plain(m[1]),text))

def is_verbal_tail(tail):
    tail=tail.lower().strip()
    return tail in VERBAL_ENDINGS or tail.startswith(VERBAL_PREFIXES)

def gloss(language,old,*,verbal=False):
    language=language.upper();old=BREAK.sub('',old)
    if old not in OLD[language]|{NOUN[language],VERB[language]}:
        raise ValueError(f'Unreviewed fraj annotation in {language}: {old!r}')
    return (VERB if verbal else NOUN)[language]

def migrate_annotation_payload(payload,language,formatter,widths):
    result={}
    for group,rows in payload.items():
        updated=[]
        for row in rows:
            def visit(match):
                spelling=plain(match[1])
                if spelling.lower()!='fraj':return match[0]
                tail=original(row[1][match.end():])
                meaning=gloss(language,match[2],verbal=group!=LOCAL and is_verbal_tail(tail))
                if meaning==BREAK.sub('',match[2]):return match[0]
                return formatter(spelling,meaning,RUBY_FORMAT,widths)
            updated.append([row[0],RUBY.sub(visit,row[1]),*row[2:]])
        result[group]=updated
    return result

def migrate_word_annotations(words,language):
    result={}
    for word,pairs in words.items():
        updated=[]
        for i,(piece,value) in enumerate(pairs):
            if piece.lower()=='fraj':
                tail=''.join(p for p,v in pairs[i+1:])
                value=gloss(language,value,verbal=is_verbal_tail(tail))
            updated.append([piece,value])
        result[word]=updated
    return result

def migrate_annotation_csv(raw,language):
    result=[];seen=0
    for line in raw.decode('utf-8').splitlines(keepends=True):
        body=line.rstrip('\r\n');ending=line[len(body):];row=next(csv.reader([body]),[])
        if row and row[0]=='fraj':
            if len(row)!=2 or body!=','.join(row):raise ValueError('Unexpected fraj annotation CSV row')
            seen+=1
            line='fraj,'+gloss(language,row[1])+ending
        result.append(line)
    if seen!=1:raise ValueError(f'Expected one fraj annotation CSV row, got {seen}')
    return ''.join(result).encode('utf-8')

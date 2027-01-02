"""Portable guards for the approved 71-row manual dictionary completion.

The fixture records each edition separately. Removing the added rows must
reproduce every original CSV byte, after reversing explicitly approved later
current assignments only. Fixed legacy bytes remain untouched.
"""
from pathlib import Path
import argparse, csv, gc, hashlib, html, importlib.util, io, json, logging, re
import sys, unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
FIXTURE = Path(__file__).with_name('manual_csv_71_completion.json')
FIXTURE_SHA = '0185a5567250a28591b783cf203fec7a73d996c3d924576e3eb02090486bcfce'
raw = FIXTURE.read_bytes()
if hashlib.sha256(raw).hexdigest() != FIXTURE_SHA:
    raise ValueError('Reviewed manual CSV scope changed')
SCOPE = json.loads(raw)
ADDED = {r['root']: r for r in SCOPE['added_rows']}
# This later review changes the current manual addition only. Preserve the
# original signed 71-row fixture and its legacy expectation.
assert ADDED['antheli']['current'] == '抗ᴬᴺ日ᴴᴱ'
ADDED['antheli'] = dict(ADDED['antheli'], current='反ᴬ日ᴴᴱ')
assert ADDED['biplan']['current'] == '二ᴮ划'
ADDED['biplan'] = dict(ADDED['biplan'], current='二ᴮ翼')
assert ADDED['naftil']['current'] == '原油基'
ADDED['naftil'] = dict(ADDED['naftil'], current='原油基ᴵ')
assert ADDED['vulkaniz']['current'] == '硫ⱽ化'
ADDED['vulkaniz'] = dict(ADDED['vulkaniz'], current='硫化')
assert ADDED['salikilat']['current'] == '柳基盐ᴬ'
ADDED['salikilat'] = dict(ADDED['salikilat'], current='柳基ᴵ盐ᴬ')
assert ADDED['butilhidroksi']['current'] == '丁基水ᴴ氧'
ADDED['butilhidroksi'] = dict(ADDED['butilhidroksi'], current='丁基ᴵ水ᴴ氧')
assert ADDED['dimetoksi']['current'] == '二甲氧'
ADDED['dimetoksi'] = dict(ADDED['dimetoksi'], current='二ᴰᴵ甲ᴹᴱ氧')
assert ADDED['dietil']['current'] == '二乙基'
ADDED['dietil'] = dict(ADDED['dietil'], current='二ᴰᴵ乙ᴱᵀ基ᴵ')
assert ADDED['endoskopi']['current'] == '内ᴱᴰ镜ˢᴷᴱᴵ'
ADDED['endoskopi'] = dict(ADDED['endoskopi'], current='内ᴱᴰ镜ˢᴷi')
assert ADDED['mikroskopi']['current'] == '微镜ˢᴷᴹᴵ'
ADDED['mikroskopi'] = dict(ADDED['mikroskopi'], current='微镜ˢᴷi')
assert ADDED['neornit']['current'] == '新鸟ᴼ'
ADDED['neornit'] = dict(ADDED['neornit'], current='新ᴺᴱ鸟ᴼ')
REPORT = {'csv': [], 'manual': [], 'runtime': [], 'metadata': []}
FORMATS = {'pure':'替换后文字列のみ(仅)保留(简单替换)',
           'kanji':'HTML格式_Ruby文字_大小调整_汉字替换',
           'ruby':'HTML格式_Ruby文字_大小调整'}
logging.disable(logging.WARNING)

def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module

def norm(value):
    for old, new in zip(('c^','g^','h^','j^','s^','u^','C^','G^','H^','J^','S^','U^'), 'ĉĝĥĵŝŭĈĜĤĴŜŬ'):
        value = value.replace(old, new)
    return value

def mapping(raw):
    rows = list(csv.reader(io.StringIO(raw.decode('utf-8-sig'))))
    if not all(len(r) == 2 and r[0] and r[1] for r in rows):
        raise ValueError('Invalid CSV row')
    result = {norm(r[0]):r[1] for r in rows}
    if len(result) != len(rows):
        raise ValueError('Duplicate normalized root')
    return result


# Later explicitly approved current-edition changes are reversed only for the
# historical byte-preservation check; the frozen legacy is never normalized.
LATER_CURRENT_ASSIGNMENTS = {
    'narval': ('鲸ᴺ', '一角鲸'),
    'apterig': ('鸟ᴬᴾ', '无ᴬ翅ᴾᴳ'),
    'profilakt': ('防ᴾᴿ', '防ᴾᶠ'),
    'profilaktik': ('防ᴾᶠ', '防ᴾᶠ学ᴵ'),
    'civiliz': ('教ᶜ', '民ᶜ化'),
    'generator': ('发电ᴳ', '生ᴳᴿ具ᴬ'),
    'interpol': ('插ᴵᵀ', '间插ᴾ'),
    'filantrop': ('博爱者', '爱ᶠ人ᴬ'),
    'filantropi': ('博爱', '爱ᶠ人ᴬi'),
    'graviol': ('果ᴳᴸ', '果ᴳᴿ'),
    'kladoni': ('菌ᴷᴰ', '菌ᴷᴸ'),
    'plasmopar': ('菌ᴾᴹ', '菌ᴾᴸ'),
    'iksod': ('虫ᴵᴰ', '虫ᴵᴷ'),
    'flebotom': ('虫ᶠᴮ', '虫ᶠᴸ'),
    'eleagn': ('木ᴱᴬ', '木ᴱᴸ'),
    'hemerokal': ('草ᴴᴱᴹ', '花ᴴ'),
    'hemerokalid': ('草ᴴᴱᴹᴱ', '花ᴴᴰ'),
    'tetragoni': ('草ᵀᴳ', '四ᵀᴬ角ᴳ'),
    'zantoksil': ('木ᶻᴺ', '黄木ᴷ'),
    'santal': ('木ˢᴬᴺ', '木ˢᵀ'),
    'kalitrik': ('草ᴷᴬᴸᴵ', '草ᴷᴷ'),
    'krokiz': ('草ᴷᴷ', '草ᴷᶻ'),
    'superstiĉ': ('迷', '迷信'),
    'zelot': ('迷ᶻ', '迷'),
    'fenikur': ('鸟ᶠᴺ', '红尾'),
    'permeabl': ('穿ᴾᴿ', '透ᴾ'),
    'perfor': ('穿ᴾᶠ', '穿ᴾᴿ'),
    'centaŭri': ('草ᶜᵁ̆', '草ᶜᴺ'),
    'litosperm': ('草ᴸᴿ', '石ᴸᵀ种ˢᴿ'),
    'menisperm': ('草ᴹᴾ', '月种ˢᴿ'),
    'melampir': ('草ᴹᴹ', '草ᴹᴾ'),
    'sapind': ('木ˢᴰ', '皂树'),
    'ksifi': ('鱼ᴷˢ', '剑鱼'),
    'stratiot': ('草ˢᵀᴿ', '草ˢᴼ'),
    'strelici': ('草ˢᵀᴿᴱ', '草ˢᵀᴿ'),
    'sarkom': ('肉瘤', '肉瘤ᴼᴹ'),
    'ksantom': ('黄瘤', '黄瘤ᴼᴹ'),
    'hesperid': ('草ᴴᴰ', '草ᴴᴾ'),
    'hidrastid': ('草ᴴᴵ', '草ᴴᴰ'),
    'hormin': ('草ᴴᴼᴿ', '草ᴴᴼ'),
    'cinar': ('草ᶜᴺ', '菊ᶜᴵ'),
    'saponari': ('草ˢᴼ', '皂草'),
    'ornitorink': ('鸟ᴼ嘴', '鸟ᴼ嘴ᴿ'),
    'sialogen': ('唾生ᴳ', '唾ˢᴵ生ᴳ'),
    'endosmoz': ('内渗', '内ᴱᴰ渗'),
    'citrat': ('柑盐ᴬ', '柑ᶜᴵ盐ᴬ'),
    'eŭroparlament': ('欧议', '欧议会'),
    'adenom': ('腺ᴬ瘤', '腺ᴬ瘤ᴼᴹ'),
    'epiteliom': ('上皮瘤', '上皮瘤ᴼᴹ'),
    'fibrom': ('纤瘤', '纤瘤ᴼᴹ'),
    'kondrom': ('软骨ᴷᴺ瘤', '软骨ᴷᴺ瘤ᴼᴹ'),
    'melanom': ('黑ᴹ瘤', '黑ᴹ瘤ᴼᴹ'),
    'miom': ('肌瘤', '肌瘤ᴼᴹ'),
    'neŭrom': ('神经ᴺᵁ̆瘤', '神经ᴺᵁ̆瘤ᴼᴹ'),
    'ostom': ('骨瘤', '骨瘤ᴼᴹ'),
    'papilom': ('乳头瘤', '乳头瘤ᴼᴹ'),
    'teratom': ('畸瘤', '畸瘤ᴼᴹ'),
    'provincialism': ('省主义', '省ᴾ主义'),
    'hipurid': ('草ᴴᴾ', '马ᴴ尾'),
    'lipoliz': ('脂解ᴸ', '脂ᴸᴵ解ᴸ'),
    'lipoprotein': ('脂蛋白', '脂ᴸᴵ蛋白'),
    'lipom': ('脂瘤', '脂ᴸᴵ瘤ᴼᴹ'),
    'kardiografi': ('心记', '心ᴷᴰ记ᴳi'),
    'lingvistik': ('学ᴸᴺ', '语学ᴵ'),
    'interlingvistik': ('间学ᴸᴺ', '间语学ᴵ'),
    'hematoksil': ('木ᴴᵀ', '血ᴴᵀ木ᴷ'),
    'eritroksil': ('木ᴱᴷ', '红ᴱ木ᴷ'),
    'podokarp': ('木ᴾᴰ', '足ᴾᴼ果'),
    'latimeri': ('鱼ᴸᵀ', '矛尾鱼ᴸ'),
    'artokarp': ('木ᴬᴾ', '面包果'),
    'hortensi': ('木ᴴᴼ', '木ᴴᵀ'),
    'eŭkalipt': ('木ᴱᵀ', '木ᴱᴷ'),
    'bakteriofag': ('菌ᴮ吞', '菌ᴮ吞ᶠᴳ'),
    'fagocit': ('吞胞ᶜᴵ', '吞ᶠᴳ胞ᶜᴵ'),
    'antropofag': ('人ᴬ吞', '人ᴬ吞ᶠᴳ'),
    'makrofag': ('宏ᴹ吞', '宏ᴹ吞ᶠᴳ'),
    'fototipi': ('拍型ᶠᴵ', '拍型i'),
    'elektrotipi': ('电型ᴱᴵ', '电型i'),
    'anuri': ('无ᴬ尿', '无ᴬ尿ᵁᴿ'),
    'albuminuri': ('白蛋白尿', '白蛋白尿ᵁᴿ'),
    'azoturi': ('氮ᴬ尿', '氮ᴬ尿ᵁᴿ'),
    'fosfaturi': ('磷盐ᴬ尿', '磷盐ᴬ尿ᵁᴿ'),
    'glukuri': ('糖ᴳᴸ尿', '糖ᴳᴸ尿ᵁᴿ'),
    'glukozuri': ('糖ᴳ尿', '糖ᴳ尿ᵁᴿ'),
    'anatomi': ('剖ᴬᴵ', '剖i'),
    'demagogi': ('煽动ᴰᴵ', '煽动i'),
    'difeomorfi': ('微分同胚ᴰᴵ', '微分同胚i'),
    'filozofi': ('哲ᶠᴵ', '哲i'),
    'homoteti': ('位似ᴴᴵ', '位似i'),
    'homotopi': ('同伦ᴴᴵ', '同伦i'),
    'kirurgi': ('外科ᴷᴵ', '外科i'),
    'pedagogi': ('教ᴾᴵ', '教ᴾi'),
    'neŭrokirurgi': ('神经ᴺᵁ̆外科', '神经ᴺᵁ̆外科i'),
    'fotograf': ('照', '拍记ᴳ'),
    'ilumin': ('照ᴵ', '照'),
    'ditionat': ('二硫', '二ᴰᴵ硫ᵀ'),
    'tetrationat': ('四硫', '四ᵀᴬ硫ᵀ'),
    'aneroid': ('无液', '无ᴬ液'),
    'hipodrom': ('马道ᴰ', '马ᴴ道ᴰ'),
    'hipogrif': ('马狮鹰', '马ᴴ狮鹰'),
    'hipokaŝtan': ('马栗', '马ᴴ栗'),
    'hipopotam': ('马河ᴾ', '马ᴴ河ᴾ'),
    'trigon': ('三角ᵀᴿ', '三角'),
    'heliograf': ('日光镜', '日ᴴ记ᴳ'),
    'heliografi': ('日光信', '日ᴴ志ᴳ'),
    'mizantrop': ('厌人', '厌人ᴬ'),
    'dinornit': ('恐鸟', '恐鸟ᴼ'),
    'epiornit': ('隆鸟', '隆鸟ᴼ'),
    'hesperornit': ('黄昏鸟', '黄昏鸟ᴼ'),
    'alotrop': ('异形', '异ᴬᴸ形'),
    'anter': ('药ᴬᴺ', '药ᴬ'),
    'prokur': ('代ᴾᴷ', '代ᴾ'),
    'telegram': ('报ᵀᴹ', '报ᵀ'),
    'tragik': ('悲ᵀᴷ', '悲ᵀ'),
    'bi': ('生ᴮᴵ', '生ᴮ'),
    'psik': ('心ᴾˢ', '心ᴾ'),
    'kilo': ('千ᴷᴵ', '千ᴷ'),
    'femin': ('女ᶠᴱ', '女ᶠ'),
    'fonet': ('音ᶠᴼ', '音ᶠ'),
    'foni': ('声ᶠᴵ', '声ᶠ'),
    'cerkari': ('虫ᶜᴿ', '虫ᶜ'),
    'dazipod': ('兽ᴰᶻ', '兽ᴰ'),
    'demodeks': ('虫ᴰᴹ', '虫ᴰ'),
    'duri': ('木ᴰᵁ', '木ᴰ'),
    'eki': ('草ᴱᴷᴵ', '草ᴱᴵ'),
    'ekidn': ('兽ᴱᴰ', '兽ᴱ'),
    'emu': ('鸟ᴱᴹ', '鸟ᴱ'),
    'floks': ('草ᶠᴷ', '草ᶠ'),
    'foradendr': ('木ᶠᴰ', '木ᶠ'),
    'galag': ('猴ᴳᴸ', '猴ᴳ'),
    'genot': ('兽ᴳᴺ', '兽ᴳ'),
    'gordi': ('虫ᴳᴿ', '虫ᴳ'),
    'hikori': ('木ᴴᴷ', '木ᴴ'),
    'kampanul': ('草ᴷᴬᴹᴾ', '草ᴷᴬᴹ'),
    'kandid': ('菌ᴷᴺ', '菌ᴷ'),
    'karpen': ('木ᴷᴬᴿᴾ', '木ᴷᴬᴿ'),
    'kaskaril': ('木ᴷᴬˢᴷ', '木ᴷᴬˢ'),
    'katalp': ('木ᴷᴬᵀ', '木ᴷᴾ'),
    'kenomel': ('木ᴷᴱᴺ', '木ᴷᴱ'),
    'klerodendr': ('木ᴷᴸᴱᴿ', '木ᴷᴸᴱ'),
    'koendu': ('兽ᴷᴰ', '兽ᴷ'),
    'lecide': ('菌ᴸᶜ', '菌ᴸ'),
    'lobeli': ('草ᴸᴼᴮ', '草ᴸᴸ'),
    'mant': ('虫ᴹᴺ', '虫ᴹ'),
    'marmoz': ('兽ᴹᴿ', '兽ᴹ'),
    'meli': ('木ᴹᴱᴸ', '木ᴹᴱ'),
    'okapi': ('兽ᴼᴷ', '兽ᴼ'),
    'oksiur': ('虫ᴼᴷ', '虫ᴼ'),
    'parmeli': ('菌ᴾᴿ', '菌ᴾ'),
    'procion': ('兽ᴾᴿ', '兽ᴾ'),
    'rokcel': ('菌ᴿᴷ', '菌ᴿ'),
    'sansevier': ('草ˢᴬᴺ', '草ˢˢ'),
    'simarub': ('木ˢᴹ', '木ˢ'),
    'tam': ('草ᵀᴹ', '草ᵀ'),
    'tipul': ('虫ᵀᴾ', '虫ᵀ'),
    'zigofil': ('草ᶻᴳ', '草ᶻ'),
    'kalam': ('木ᴷᴬᴸᴬ', '木ᴷᴬ'),
    'aleŭrit': ('木ᴬᴸᴱ', '木ᴬᴱ'),
    'arenari': ('草ᴬᴿᴱ', '草ᴬᴱ'),
    'filant': ('草ᶠᴵᴸ', '草ᶠᴵ'),
    'heliantem': ('草ᴴᴱᴸ', '草ᴴᴬ'),
    'helode': ('草ᴴᴱᴸᴼ', '草ᴴᴱᴸ'),
    'hiperik': ('草ᴴᴵᴾ', '草ᴴᴱ'),
    'kurl': ('鸟ᴷᵁᴿ', '鸟ᴷᵁ'),
    'miozot': ('草ᴹᴵᴼ', '草ᴹᴵ'),
    'miroksil': ('木ᴹᴵᴿ', '木ᴹᴵ'),
    'palisandr': ('木ᴾᴬᴸ', '木ᴾᴰ'),
    'ptilonorink': ('鸟ᴾᵀᴵ', '鸟ᴾᴺ'),
    'pulsatil': ('草ᴾᵁᴸ', '草ᴾᴵ'),
    'seriol': ('鱼ˢᴱᴿ', '鱼ˢᴱ'),
    'kvasi': ('木ᴷᴬ', '木ᴷˢ'),
    'alatern': ('木ᴬᴱ', '木ᴬᵀ'),
    'antiar': ('木ᴬᵀ', '木ᴬᴺ'),
    'armeri': ('草ᴬᴱ', '草ᴬᴹ'),
    'arum': ('草ᴬᴹ', '草ᴬᴿ'),
    'fikari': ('草ᶠᴵ', '草ᶠᴷ'),
    'hidrokarit': ('草ᴴᴬ', '草ᴴᴵ'),
    'helikoni': ('草ᴴᴱ', '草ᴴᴷ'),
    'kuruk': ('鸟ᴷᵁ', '鸟ᴷᴿ'),
    'mirabil': ('草ᴹᴵ', '草ᴹᴸ'),
    'miristik': ('木ᴹᴵ', '木ᴹᵀ'),
    'mangostan': ('木ᴹᵀ', '木ᴹˢ'),
    'pirakant': ('木ᴾᴬ', '火ᴾ刺ᴬ'),
    'pilokarp': ('木ᴾᴷ', '木ᴾᴿ'),
    'pronel': ('鸟ᴾᴺ', '鸟ᴾᴿ'),
    'paroniki': ('草ᴾᴵ', '草ᴾᴬ'),
    'patienc': ('草ᴾᴬ', '草ᴾᶜ'),
    'sterled': ('鱼ˢᴱ', '鱼ˢᴸ'),
    'salvelen': ('鱼ˢᴸ', '鱼ˢⱽ'),
    'biontologi': ('生ᴮᴵ在ᴼ学ᴸᴳ', '生ᴮ在ᴼ学ᴸᴳ'),
    'aerobi': ('气生ᴮᴵ', '气生ᴮ'),
    'psikolog': ('心ᴾˢ学家', '心ᴾ学家'),
    'psikopat': ('心ᴾˢ病ᴾᴬ', '心ᴾ病ᴾᴬ'),
    'psikopati': ('心ᴾˢ病ᴾ', '心ᴾ病ᴾ'),
    'psikoz': ('心ᴾˢ症ᴼ', '心ᴾ症ᴼ'),
    'kilobajt': ('千ᴷᴵ字节', '千ᴷ字节'),
    'kilobit': ('千ᴷᴵ位ᴮ', '千ᴷ位ᴮ'),
    'kilocikl': ('千ᴷᴵ环ᶜ', '千ᴷ环ᶜ'),
    'kilolitr': ('千ᴷᴵ升', '千ᴷ升'),
    'kilopod': ('千ᴷᴵ足ᴾᴼ', '千ᴷ足ᴾᴼ'),
    'kilogram': ('千ᴷᴵ克', '千ᴷ克'),
    'kilovat': ('千ᴷᴵ瓦ⱽ', '千ᴷ瓦ⱽ'),
    'feminist': ('女ᶠᴱ家', '女ᶠ家'),
    'fonetism': ('音ᶠᴼ主义', '音ᶠ主义'),
    'fonetist': ('音ᶠᴼ家', '音ᶠ家'),
    'oksiuricid': ('虫ᴼᴷ杀', '虫ᴼ杀'),
    'endokrin': ('内分泌', '内ᴱᴰ分泌'),
    'endokrinolog': ('内分泌学家', '内ᴱᴰ分泌学家'),
    'endokrinologi': ('内分泌学ᴸᴳ', '内ᴱᴰ分泌学ᴸᴳ'),
    'celenter': ('腔肠', '腔肠ᴱ'),
    'piore': ('脓漏', '脓ᴾᴵ漏'),
    'radiofoni': ('射ᴿ声ᶠᴼᴿᴵ', '射ᴿ声ᶠᴼi'),
    'stereofoni': ('立体声ᶠᴼˢᴵ', '立体声ᶠᴼi'),
    'bronkoskopi': ('支ᴮ镜ˢᴷᴮᴵ', '支ᴮ镜ˢᴷi'),
    'ezofagoskopi': ('食管镜ˢᴷᴱᴵ', '食管镜ˢᴷi'),
    'faringoskopi': ('咽镜ˢᴷᶠᴵ', '咽镜ˢᴷi'),
    'gastroskopi': ('胃ᴳ镜ˢᴷᴳᴵ', '胃ᴳ镜ˢᴷi'),
    'oftalmoskopi': ('目ᴼᶠ镜ˢᴷᴼᴵ', '目ᴼᶠ镜ˢᴷi'),
    'otoskopi': ('耳ᴼᵀ镜ˢᴷᴼᴵ', '耳ᴼᵀ镜ˢᴷi'),
    'rektumoskopi': ('直肠镜ˢᴷᴿᴵ', '直肠镜ˢᴷi'),
    'spektroskopi': ('谱镜ˢᴷˢᴵ', '谱镜ˢᴷi'),
    'stereoskopi': ('立体镜ˢᴷˢᴵ', '立体镜ˢᴷi'),
    'stomatoskopi': ('口ˢ镜ˢᴷˢᴵ', '口ˢ镜ˢᴷi'),
    'stroboskopi': ('闪ˢ镜ˢᴷˢᴵ', '闪ˢ镜ˢᴷi'),
    'hiperestezi': ('超感ᴱᴴᴵ', '超感ᴱi'),
    'ekvizet': ('问荆', '马ᴱ尾'),
    'anastigmat': ('无散光', '无ᴬ散光'),
    'psikiatr': ('心医', '心ᴾ医'),
    'psikiatri': ('心医ᴾᴵ', '心ᴾ医i'),
    'teozof': ('神智', '神ᵀ智'),
    'dakriocist': ('泪囊', '泪囊ᶜ'),
    'dakriocistit': ('泪囊炎ᵀ', '泪囊ᶜ炎ᵀ'),
    'telefoni': ('远声', '远声ᶠᴼi'),
    'dodekafoni': ('十二声', '十二声ᶠᴼi'),
    'bibliofili': ('经爱', '经爱ᶠi'),
    'organizaci': ('器化', '器ᴼ化'),
    'dikro': ('二色', '二ᴰᴵ色'),
    'polikro': ('多色ᴾᴼ', '多ᴾ色'),
    'iktiosaŭr': ('鱼龙', '鱼ᴵᴷ龙'),
    'iĥtiosaŭr': ('鱼龙ᴵᴴ̂', '鱼ᴵᴴ̂龙'),
    'dekalog': ('十ᴰᴬ戒ᴸ', '十ᴰᴬ戒'),
    'magneton': ('磁子', '磁子ᴼ'),
    'uratemi': ('尿酸盐血', '尿酸盐血ᴱ'),
    'fibrinogen': ('纤蛋白生', '纤蛋白生ᴳ'),
    'taoism': ('道主义', '道ᵀ主义'),
    'taoist': ('道家', '道ᵀ家'),
    'metodik': ('法ᴹᴷ', '法ᴹ学ᴵ'),
    'metoksi': ('甲氧', '甲ᴹᴱ氧'),
    'etoksi': ('乙氧', '乙ᴱᵀ氧'),
    'eritropoezin': ('红生素', '红ᴱ生ᴾ素'),
    'hermafrodit': ('两ᴴ性ᴬᶠ', '两性'),
    'metodologi': ('方法学', '法ᴹ学ᴸᴳ'),
    'ontologi': ('存在学', '在ᴼ学ᴸᴳ'),
    'leŭkemi': ('白血病', '白ᴸᴱ血ᴱ病'),
    'gaŭr': ('兽ᴳ', '牛ᴳ'),
    'heteronomi': ('他律', '他律ᴺ'),
    'anemi': ('贫血', '贫血ᴱ'),
    'notakant': ('刺背', '背刺ᴬ'),
    'dafn': ('瑞香', '木ᴰᶠ'),
    'guf': ('鸟ᴳᶠ', '枭ᴳ'),
    'flog': ('木ᶠ', '棕ᶠᴸ'),
    'biceps': ('二头肌', '二ᴮ头肌'),
    'diod': ('二极管', '二ᴰᴵ极管'),
    'mikoz': ('菌症', '菌ᴹ症ᴼ'),
    'konioz': ('尘症', '尘症ᴼ'),
    'pneŭmonokonioz': ('肺ᴾᴺ尘症', '肺ᴾᴺ尘症ᴼ'),
    'plural': ('复数', '复ᴾᴸ'),
    'gnidi': ('草ᴳᴺ', '木ᴳᴵ'),
    'birg': ('虾ᴮ', '蟹ᴮ'),
    'raflezi': ('草ᴿᶠ', '花ᴿ'),
    'kamemor': ('草ᴷᴬᴹ', '果ᴷᴹ'),
    'simfalang': ('猴ˢᴹ', '猿ˢᶠ'),
    'gibon': ('猴ᴳ', '猿ᴳ'),
    'kondor': ('鸟ᴷᴼ', '秃鹰ᴷᴺ'),
    'katart': ('鸟ᴷᴬ', '秃鹰ᴷ'),
    'formiat': ('形盐ᴬ', '蚁盐ᴬ'),
    'formiil': ('形基ᴵ', '蚁基ᴵ'),
    'tonk': ('木ᵀᴺ', '豆ᵀᴺ'),
    'elektrodinamism': ('电力主义', '电力ᴰᴵ主义'),
    'neologismem': ('新话主义倾', '新ᴺᴱ话ᴸ主义倾'),
    'aŭstralopitek': ('猴ᴬᵁ̆', '南猿'),
    'neologism': ('新ᴺᴸ', '新ᴺᴱ话ᴸ主义'),
    'heve': ('木ᴴ', '胶ᴴ'),
    'sfinglipid': ('天蛾脂ᴸᴾ', '蛾ˢ脂ᴸᴾ'),
    'koturn': ('鸟ᴷᴼᵀ', '野鸡ᴷ'),
    'pronom': ('代ᴾ', '代名'),
    'unison': ('同ᵁ', '同声'),
    'cinamom': ('木ᶜᴺ', '桂ᶜ'),
    'agrikultur': ('农ᴬᴷ', '农耕'),
    'anagir': ('木ᴬᴺ', '豆ᴬᴳ'),
    'sarak': ('木ˢᴿ', '豆ˢᴿ'),
    'robini': ('木ᴿᴵ', '豆ᴿ'),
    'strig': ('猫头鹰', '枭'),
    'otus': ('猫头鹰ᴼ', '枭ᴼ'),
    'noktu': ('猫头鹰ᴺ', '枭ᴺ'),
    'nikte': ('鸟ᴺᴷ', '枭ᴺᴷ'),
    'simpati': ('亲ˢ', '共ˢ情'),
    'pterokarp': ('木ᴾᴱ', '翅果'),
    'dipterokarp': ('木ᴰᵀ', '二ᴰᴵ翅果'),
    'tragant': ('草ᵀ', '胶ᵀ'),
    'monokl': ('镜ᴹ', '单镜'),
    'binokl': ('镜ᴮ', '二ᴮ镜'),
    'kopaifer': ('木ᴷᴼᴾ', '豆ᴷᴾ'),
    'karagan': ('木ᴷᴬᴿ', '豆ᴷᴳ'),
    'himene': ('木ᴴᴹ', '豆ᴴᴹ'),
    'delonik': ('木ᴰᴷ', '豆ᴰᴸ'),
    'eritren': ('木ᴱᴺ', '豆ᴱ'),
    'sofor': ('木ˢᶠ', '豆ˢᶠ'),
    'kopaiv': ('木ᴷᴾ', '脂ᴷⱽ'),
    'spam': ('垃圾', '废ˢ'),
    'trap': ('草ᵀᴾ', '菱ᵀ'),
    'baŝo': ('草ᴮˢ̂', '蕉ᴮˢ̂'),
    'kokolit': ('颗石', '粒石ᴸᵀ'),
    'anakardi': ('木ᴬᴺᴬᴷ', '腰果ᴬᴺ'),
    'baŭhini': ('木ᴮᵁ̆', '豆ᴮ'),
    'der': ('木ᴰ', '豆ᴰᴿ'),
    'nucifrag': ('鸟ᴺᶜ', '鸦ᴺ'),
    'perisore': ('鸟ᴾˢ', '鸦ᴾ'),
    'pirokorak': ('鸟ᴾᴵ', '鸦ᴾᴷ'),
    'krakt': ('鸟ᴷᴿᴬ', '鸦ᴷᴷ'),
    'kameciparis': ('木ᴷᴬᴹᴱ', '柏ᴷᴹ'),
    'gastronomi': ('烹ᴳ', '胃ᴳ学ᴺ'),
    'goliat': ('虫ᴳᴸ', '甲ᴳᴸ'),
    'partenocis': ('草ᴾᴬᴿᵀ', '葡ᴾ'),
    'mirmeleon': ('虫ᴹᴿ', '蚁狮'),
    'litops': ('草ᴸˢ', '生石花'),
    'ceratoni': ('木ᶜᴱ', '角豆ᶜ'),
    'mangifer': ('木ᴹᶠ', '芒果ᴹᶠ'),
    'kreks': ('鸟ᴷˢ', '秧鸡ᴷ'),
    'porfiri': ('鸟ᴾᴼ', '秧鸡ᴾ'),
    'focen': ('兽ᶠ', '海豚ᶠ'),
    'ortografi': ('拼', '直ᴼ志ᴳ'),
    'parget': ('拼ᴾ', '拼'),
    'ikneŭmon': ('虫ᴵᴷ', '蜂ᴵ'),
    'granulom': ('粒瘤', '粒ᴳᴺ瘤ᴼᴹ'),
    'angiom': ('血管瘤', '脉ᴬᴺ瘤ᴼᴹ'),
    'bonvol': ('愿ᴮ', '良愿'),
    'kakofoni': ('噪ᴷ', '劣ᴷ声ᶠᴼ'),
    'ŝtern': ('鸟ˢ̂', '鸥ˢ̂'),
    'cirkaet': ('鸟ᶜᵀ', '鹰ᶜᵀ'),
    'cirku': ('鸟ᶜᵁ', '鹰ᶜ'),
    'anaerobi': ('无气生', '无ᴬ气生ᴮ'),
    'arkiteŭt': ('贝ᴬᴿ', '鱼ᴬᴷ'),
    'kokotraŭst': ('鸟ᴷᴷ', '雀ᴷᴷ'),
    'gip': ('鸟ᴳᴾ', '鹰ᴳᴾ'),
    'brunfelsi': ('木ᴮᶠ', '茄ᴮᴿ'),
    'cestr': ('木ᶜˢ', '茄ᶜ'),
    'meteorism': ('陨主义', '鼓肠'),
    'kuret': ('刮匙', '刮勺'),
    'manometr': ('压计', '压ᴹᴺ计ᴹ'),
    'air': ('草ᴬᴿ', '禾ᴬᴿ'),
    'amofil': ('草ᴬᶠ', '禾ᴬᴹ'),
    'andropogon': ('草ᴬᴺᴰ', '禾ᴬᴰ'),
    'antoksant': ('草ᴬᴺᵀᴼ', '禾ᴬᴺ'),
    'cinodont': ('草ᶜᴰ', '禾ᶜᴺ'),
    'egilop': ('草ᴱᴳ', '禾ᴱ'),
    'elitrigi': ('草ᴱᴵ', '禾ᴱᴸ'),
    'falar': ('草ᶠᴬ', '禾ᶠᴬ'),
    'falarid': ('草ᶠᴰ', '禾ᶠᴿ'),
    'hordelim': ('草ᴴᴼ', '禾ᴴᴿ'),
    'kalamagrostid': ('草ᴷᴳ', '禾ᴷ'),
    'loli': ('草ᴸᴸ', '禾ᴸᴸ'),
    'molini': ('草ᴹᴸ', '禾ᴹ'),
    'sesleri': ('草ˢˢ', '禾ˢ'),
    'bromus': ('草ᴮˢ', '禾ᴮ'),
    'daktilis': ('草ᴰˢ', '禾ᴰᴷ'),
    'festuk': ('草ᶠᴱ', '禾ᶠˢ'),
    'fle': ('草ᶠ', '禾ᶠ'),
    'miskant': ('草ᴹᴷ', '禾ᴹᴷ'),
    'misĥant': ('草ᴹˢ', '禾ᴹˢ'),
    'ze': ('草ᶻ', '禾ᶻ'),
    'fonon': ('声子', '声ᶠᴼ子ᴼ'),
    'idiotism': ('愚ᴵ主义', '习语'),
    'krek': ('鸟ᴷᴿ', '鸭ᴷᴷ'),
    'mezon': ('中子', '中子ᴼ'),
    'neŭtron': ('中子ᴺ', '中ᴺᴱ子ᴼ'),
    'nukleon': ('核子', '核ᴺ子ᴼ'),
    'anti': ('抗ᴬ', '反ᴬᴺ'),
    'antibiotik': ('抗ᴬ生ᴮᴼ布ᵀᴷ', '反ᴬᴺ生ᴮᴼ素'),
    'antigen': ('抗ᴬ原ᴳ', '反ᴬᴺ原ᴳ'),
    'antikorp': ('抗ᴬ体', '反ᴬᴺ体'),
    'antitoksin': ('抗ᴬ毒ᵀᴺ', '反ᴬᴺ毒ᵀᴺ'),
    'antiseps': ('抗ᴬ腐ˢ', '反ᴬᴺ腐ˢ'),
    'digitari': ('草ᴰᴳ', '禾ᴰ'),
    'holk': ('草ᴴᴷ', '禾ᴴ'),
    'cinozur': ('草ᶜᶻ', '禾ᶜ'),
    'lige': ('草ᴸᴳ', '禾ᴸ'),
    'alopekur': ('草ᴬᴸᴼᴾ', '禾ᴬᴸ'),
    'mirmekofag': ('兽ᴹ', '蚁吞ᶠᴳ'),
    'haliker': ('兽ᴴᴸ', '海豹ᴴ'),
    'haliĥer': ('兽ᴴᴴ̂', '海豹ᴴᴴ̂'),
    'kiti': ('鸟ᴷᵀ', '鸥ᴷ'),
    'karduel': ('鸟ᴷᴰ', '雀ᴷᴰ'),
    'serin': ('鸟ˢᴿ', '雀ˢ'),
    'elani': ('鸟ᴱ', '鹰ᴱ'),
    'aeroplan': ('气划', '气翼'),
    'hidroplan': ('水ᴴ划', '水ᴴ翼'),
    'hidroaeroplan': ('水ᴴ气划', '水ᴴ气翼'),
    'alektor': ('鸟ᴬᴿ', '野鸡ᴬ'),
    'sekvoj': ('木ˢᴱᴷ', '杉ˢ'),
    'pirul': ('鸟ᴾᴿ', '雀ᴾᵁ'),
    'neofron': ('鸟ᴺᶠ', '鹰ᴺᶠ'),
    'pinikol': ('鸟ᴾᴷ', '松雀'),
    'monoplan': ('单划', '单翼'),
    'deltoid': ('三角洲似ᴼ', '三角似ᴼ'),
    'lolig': ('贝ᴸᴸ', '鱼ᴸᴸ'),
    'telekopi': ('远复', '远复ᴷ'),
    'ip': ('虫ᴵᴾ', '甲ᴵ'),
    'kantarid': ('虫ᴷᴺ', '甲ᴷᴺ'),
    'proton': ('质子子', '质子子ᴼ'),
    'elektron': ('电子', '电子ᴼ'),
    'foton': ('光子', '光ᶠ子ᴼ'),
    'taban': ('虫ᵀᴮ', '蝇ᵀ'),
    'perdrik': ('鸟ᴾᴰ', '野鸡ᴾᴿ'),
    'frankolin': ('鸟ᶠᴷ', '野鸡ᶠᴿ'),
    'tetraon': ('鸟ᵀᵀ', '松鸡'),
    'indikator': ('指ᴵᵀ', '指ᴵ具ᴬ'),
    'naŭtik': ('航ᴺᵁ̆', '航ᴺᴬ学ᴵ'),
    'alcelaf': ('兽ᴬᴸ', '羚ᴬᴸ'),
    'boselaf': ('兽ᴮᴸ', '羚ᴮ'),
    'tragelaf': ('兽ᵀᴳ', '羚ᵀ'),
    'brakin': ('虫ᴮᴿ', '甲ᴮᴷ'),
    'braĥin': ('虫ᴮᴴ̂', '甲ᴮᴴ̂'),
    'melo': ('虫ᴹ', '甲ᴹᴼ'),
    'dietik': ('节ᴰᴷ', '节学ᴵ'),
    'antifon': ('抗ᴬ声ᶠᴼ', '反ᴬᴺ声ᶠᴼ'),
    'leptinotars': ('虫ᴸᴺ', '甲ᴸᴾ'),
    'dendrolag': ('兽ᴰᴰ', '袋鼠ᴰ'),
    'biologi': ('生ᴮ', '生ᴮᴼ学ᴸᴳ'),
    'geografi': ('地ᴳᴳ', '地ᴳ志ᴳ'),
    'psikologi': ('心ᴾ', '心ᴾ学ᴸᴳ'),
    'zoologi': ('兽ᶻᴸ', '兽ᶻ学ᴸᴳ'),
    'ekologi': ('态ᴱ', '境ᴱ学ᴸᴳ'),
    'antipati': ('抗ᴬ情', '反ᴬᴺ情'),
    'cefalaspid': ('头甲', '头ᶜ甲'),
    'cefalaspidomorf': ('头甲形ᴹ', '头ᶜ甲形ᴹ'),
    'piral': ('虫ᴾᴿ', '蛾ᴾ'),
    'rafi': ('木ᴿᶠ', '棕ᴿᶠ'),
    'topinambur': ('菊ᵀᴺ', '菊芋'),
    'marsupial': ('兽ᴹˢ', '袋ᴹᴸ'),
    'koal': ('兽ᴷᴸ', '袋ᴷᴸ'),
    'falanger': ('兽ᶠᴸ', '袋ᶠ'),
    'kironekt': ('兽ᴷᵀ', '袋ᴷ'),
    'ĥironekt': ('兽ᴴ̂', '袋ᴴ̂'),
    'kaŭpoks': ('痘ᴷ', '牛痘'),
    'paleozoik': ('古生', '古ᴾ生'),
    'antistrof': ('抗ᴬ节ˢᵀ', '反ᴬᴺ节ˢᵀ'),
    'ikon': ('圣像', '像ᴵ'),
    'grapfrukt': ('果ᴳᴿ', '柑ᴳ'),
    'pampelmus': ('果ᴾ', '柑ᴾ'),
    'komedi': ('剧ᴷ', '喜剧'),
    'tragedi': ('悲ᵀ', '悲剧'),
    'ikonografi': ('圣像志ᴳ', '像ᴵ志ᴳ'),
    'ikonoklast': ('圣像屑', '像ᴵ屑'),
    'ikonologi': ('圣像学ᴸᴳ', '像ᴵ学ᴸᴳ'),
    'ikonoskop': ('圣像镜ˢᴷ', '像ᴵ镜ˢᴷ'),
    'ikonostaz': ('圣像滞ˢᶻ', '像ᴵ滞ˢᶻ'),
    'efedr': ('木ᴱᶠ', '麻黄'),
    'pteraspid': ('翼甲', '翅甲'),
    'pteraspidmorf': ('翼甲形ᴹ', '翅甲形ᴹ'),
    'geometr': ('地ᴳ测ᴹᴱ', '地ᴳ计ᴹ'),
    'perimetr': ('围ᴾ测ᴹᴱ', '围ᴾ计ᴹ'),
    'diametr': ('通ᴰ测ᴹᴱ', '通ᴰ计ᴹ'),
    'metrologi': ('米学ᴸᴳ', '计ᴹ学ᴸᴳ'),
    'izometr': ('等ᴵ米', '等ᴵ计ᴹ'),
    'metri': ('测ᴹᵀ', '计ᴹᵀ'),
    'adaptometri': ('适ᴬ测ᴹᵀ', '适ᴬ计ᴹᵀ'),
    'aerometri': ('气测ᴹᵀ', '气计ᴹᵀ'),
    'alkalometri': ('碱ᴬ测ᴹᵀ', '碱ᴬ计ᴹᵀ'),
    'altometri': ('高测ᴹᵀ', '高计ᴹᵀ'),
    'hipsometri': ('高ᴴ测ᴹᵀ', '高ᴴ计ᴹᵀ'),
    'anemometri': ('风ᴬ测ᴹᵀ', '风ᴬ计ᴹᵀ'),
    'antropometri': ('人ᴬ测ᴹᵀ', '人ᴬ计ᴹᵀ'),
    'batometri': ('深ᴮ测ᴹᵀ', '深ᴮ计ᴹᵀ'),
    'biometri': ('生ᴮᴼ测ᴹᵀ', '生ᴮᴼ计ᴹᵀ'),
    'ciklometri': ('环ᶜ测ᴹᵀ', '环ᶜ计ᴹᵀ'),
    'densometri': ('密测ᴹᵀ', '密计ᴹᵀ'),
    'fonometri': ('声ᶠᴼ测ᴹᵀ', '声ᶠᴼ计ᴹᵀ'),
    'fotometri': ('光ᶠ测ᴹᵀ', '光ᶠ计ᴹᵀ'),
    'geometri': ('地ᴳ测ᴹᵀ', '地ᴳ计ᴹᵀ'),
    'goniometri': ('角ᴳ测ᴹᵀ', '角ᴳ计ᴹᵀ'),
    'gravimetri': ('重ᴳ测ᴹᵀ', '重ᴳ计ᴹᵀ'),
    'gravitometri': ('引ᴳ测ᴹᵀ', '引ᴳ计ᴹᵀ'),
    'hidrometri': ('水ᴴ测ᴹᵀ', '水ᴴ计ᴹᵀ'),
    'higrometri': ('湿ᴴᴳ测ᴹᵀ', '湿ᴴᴳ计ᴹᵀ'),
    'interferometri': ('涉ᴵ测ᴹᵀ', '涉ᴵ计ᴹᵀ'),
    'izometri': ('等ᴵ测ᴹᵀ', '等ᴵ计ᴹᵀ'),
    'jodometri': ('碘测ᴹᵀ', '碘计ᴹᵀ'),
    'kolormetri': ('色测ᴹᵀ', '色计ᴹᵀ'),
    'kolorometri': ('色测ᴹᵀᴷᴼ', '色计ᴹᵀᴷᴼ'),
    'kraniometri': ('颅测ᴹᵀ', '颅计ᴹᵀ'),
    'kriometri': ('冻测ᴹᵀ', '冻计ᴹᵀ'),
    'kronometri': ('时ᴷ测ᴹᵀ', '时ᴷ计ᴹᵀ'),
    'optometri': ('视ᴼ测ᴹᵀ', '视ᴼ计ᴹᵀ'),
    'pelvometri': ('盆测ᴹᵀ', '盆计ᴹᵀ'),
    'planimetri': ('平ᴾ测ᴹᵀ', '平ᴾ计ᴹᵀ'),
    'sakarometri': ('蔗测ᴹᵀ', '蔗计ᴹᵀ'),
    'sensometri': ('感ˢˢ测ᴹᵀ', '感ˢˢ计ᴹᵀ'),
    'spektrometri': ('谱测ᴹᵀ', '谱计ᴹᵀ'),
    'spirometri': ('息测ᴹᵀ', '息计ᴹᵀ'),
    'stekiometri': ('配比测ᴹᵀ', '配比计ᴹᵀ'),
    'stereometri': ('立体测ᴹᵀ', '立体计ᴹᵀ'),
    'telemetri': ('远测ᴹᵀ', '远计ᴹᵀ'),
    'tensimetri': ('压ᵀ测ᴹᵀ', '压ᵀ计ᴹᵀ'),
    'termometri': ('热ᵀ测ᴹᵀ', '热ᵀ计ᴹᵀ'),
    'trigonometri': ('三角', '三角计ᴹᵀ'),
    'petrol': ('油ᴾ', '岩ᴾ油'),
    'ideologi': ('观ᴵ', '意学ᴸᴳ'),
    'fortunel': ('木ᶠᴿ', '柑ᶠ'),
    'manihot': ('草ᴹᴴ', '薯ᴹᴴ'),
    'paleolitik': ('古ᴾ石ᴸᵀ学ᴵ', '古ᴾ石ᴸᵀ纪'),
    'mezolitik': ('中石ᴸᵀ学ᴵ', '中石ᴸᵀ纪'),
    'neolitik': ('新ᴺᴱ石ᴸᵀ学ᴵ', '新ᴺᴱ石ᴸᵀ纪'),
    'epipaleolitik': ('后ᴱ古ᴾ石ᴸᵀ学ᴵ', '后ᴱ古ᴾ石ᴸᵀ纪'),
    'poliplektr': ('鸟ᴾᴼᴸ', '野鸡ᴾ'),
    'bonazi': ('鸟ᴮᶻ', '野鸡'),
    'tetra': ('野鸡', '野鸡ᵀ'),
    'sekvojadendr': ('木ˢᴶ', '巨杉'),
    'pterodaktil': ('龙ᴾᴰ', '翅指ᴰ'),
    'glaĉer': ('冰川', '冰河'),
    'fenik': ('木ᶠᴺ', '棕ᶠ'),
    'metroksil': ('木ᴹᴱ', '棕ᴹ'),
    'lori': ('鸟ᴸᴿ', '鹦ᴸ'),
    'merĝ': ('鸟ᴹᴿ', '鸭ᴹ'),
    'ljam': ('兽ᴸᴶ', '驼ᴸ'),
    'venad': ('兽ⱽᴺ', '鹿ⱽ'),
    'gvanak': ('兽ᴳⱽ', '驼ᴳ'),
    'kladik': ('支学', '支ᴷ学ᴵ'),
    'akumulator': ('蓄电', '累具ᴬ'),
    'geotermik': ('地热学', '地ᴳ热ᵀ学ᴵ'),
    'sinonimik': ('共名学', '共ˢ名ᴼ学ᴵ'),
    'epigrafik': ('表记学', '表ᴱ记ᴳ学ᴵ'),
    'tadorn': ('鸟ᵀᴰ', '鸭ᵀ'),
    'somateri': ('鸟ˢᴹ', '鸭ˢ'),
    'melopsitak': ('鸟ᴹᴸ', '鹦ᴹ'),
    'akantias': ('鱼ᴬᴷ', '鲨ᴬ'),
    'falen': ('虫ᶠᴸ', '蛾ᶠ'),
    'zigen': ('虫ᶻ', '蛾ᶻ'),
    'kopris': ('虫ᴷᴾ', '甲ᴷᴾ'),
    'saturni': ('虫ˢᵀ', '蛾ˢᵀ'),
    'cicindel': ('虫ᶜᶜ', '甲ᶜᶜ'),
    'nekrofor': ('虫ᴺᴷ', '甲ᴺ'),
    'termoreguligil': ('热规使具', '热ᵀ规使具'),
    'termometr': ('计ᵀ', '热ᵀ计ᴹ'),
    'safran': ('藏红花', '西红花'),
    'fonetik': ('音ᶠ', '音ᶠ学ᴵ'),
    'latir': ('香豌豆', '豆ᴸᵀ'),
    'polikromi': ('彩ᴾ', '多ᴾ色ᴷᴵ'),
    'feminism': ('女ᶠ', '女ᶠ主义'),
    'astronomi': ('天ᴬ', '星ᴬ学ᴺ'),
    'marki': ('疆', '边区'),
    'oniks': ('玛瑙', '玉ᴼ'),
    'lukt': ('搏', '斗'),
    'megateri': ('兽ᴹᴳ', '巨ᴹᴱ兽ᵀ'),
    'lamn': ('鱼ᴸᴹ', '鲨ᴸ'),
    'telegraf': ('报ᵀ', '远记ᴳ'),
    'anobi': ('虫ᴬᴺ', '甲ᴬ'),
    'karab': ('虫ᴷᴮ', '甲ᴷᴮ'),
    'elafr': ('虫ᴱᶠ', '甲ᴱ'),
    'veŝt': ('坎', '衣ⱽˢ̂'),
    'antinomi': ('抗ᴬ律ᴺ', '反ᴬᴺ律ᴺ'),
    'biont': ('生ᴮᴵ将', '生ᴮ在ᴼ'),
    'verbezen': ('草ⱽᶻ', '菊ⱽᶻ'),
    'kokcinel': ('虫ᴷᶜ', '甲ᴷᴷ'),
    'geotrup': ('虫ᴳ', '甲ᴳ'),
    'dromi': ('虾ᴰᴿ', '蟹ᴰ'),
    'triceratop': ('龙ᵀ', '三角龙'),
    'muskarden': ('鼠ᴹᴿ', '睡鼠ᴹ'),
    'anodont': ('贝ᴬ', '蚌ᴬ'),
    'ŝpat': ('耕ˢ̂', '锹'),
    'cece': ('虫ᶜ', '蝇ᶜ'),
    'glosin': ('虫ᴳᴺ', '蝇ᴳ'),
    'vukeri': ('虫ⱽᴷ', '丝虫ⱽ'),
    'paleont': ('古ᴾᴺ', '古ᴾ在ᴼ'),
    'paleontolog': ('古ᴾᴺ学家', '古ᴾ在ᴼ学家'),
    'paleontologi': ('古ᴾᴺ学ᴸᴳ', '古ᴾ在ᴼ学ᴸᴳ'),
    'holoste': ('硬骨', '全ᴴ骨'),
    'onkocerk': ('盘尾', '丝虫ᴼ'),
    'skafark': ('贝ˢ', '赤贝'),
    'mazam': ('兽ᴹᶻ', '鹿ᴹ'),
    'gvemul': ('兽ᴳᴹ', '鹿ᴳ'),
    'blastocer': ('兽ᴮˢ', '鹿ᴮ'),
    'barbaden': ('西番莲', '蔓ᴮ'),
    'dikotom': ('叉ᴰ', '二ᴰᴷ切ᵀᴼ'),
    'inĝenier': ('技ᴵ', '技师'),
    'sakarid': ('糖ˢᴰ', '蔗子'),
    'tenebri': ('虫ᵀᴺ', '甲ᵀ'),
    'cerambik': ('虫ᶜᴹ', '甲ᶜᴿ'),
    'drozofil': ('虫ᴰᶻ', '蝇ᴰ'),
    'tang': ('颠', '摇ᵀ'),
    'beladon': ('颠ᴮ', '茄ᴮ'),
    'atrop': ('颠ᴬ', '茄ᴬᵀ'),
    'antipartikl': ('抗ᴬ粒ᴾ', '反ᴬᴺ粒ᴾ'),
    'antikorpuskl': ('抗ᴬ粒ᴷ', '反ᴬᴺ粒ᴷ'),
    'antineŭtrin': ('抗ᴬ中微子', '反ᴬᴺ中微子'),
    'antitez': ('抗ᴬ题ᵀᶻ', '反ᴬᴺ题ᵀᶻ'),
    'antipod': ('抗ᴬ足ᴾᴼ', '反ᴬᴺ足ᴾᴼ'),
    'antiproton': ('抗ᴬ质子子ᴼ', '反ᴬᴺ质子子ᴼ'),
    'kredit': ('贷', '信受'),
    'trilobit': ('三叶ᴸ受', '三叶ᴸ虫'),
    'fonograf': ('声ᶠ', '声ᶠᴼ记ᴳ'),
    'magnetofon': ('磁ᴹᶠ', '磁声ᶠᴼ'),
    'serval': ('兽ˢ', '猫ˢ'),
    'pudu': ('兽ᴾ', '鹿ᴾ'),
    'ojstr': ('虫ᴼ', '蝇ᴼ'),
    'anod': (None, '阳ᴬ'),
    'antifraz': ('抗ᴬ句', '反ᴬᴺ句'),
    'hemion': ('马ᴴ', '驴ᴴ'),
    'kulan': ('马ᴷ', '驴ᴷᴸ'),
    'sorp': ('木ˢ', '果ˢᴿ'),
    'okrom': ('木ᴼᴷ', '轻木'),
    'orikterop': ('兽ᴼᵀ', '土豚'),
    'orikteropod': ('兽ᴼᴰ', '土豚ᴼᴰ'),
    'pulmonari': ('草ᴾᵁᴸᴹ', '肺草'),
    'linĉ': ('刑ᴸ', '私刑'),
    'ksestobi': ('虫ᴷˢ', '甲ᴷˢ'),
    'taksodi': ('木ᵀᴷ', '杉ᵀ'),
    'smilodont': ('兽ˢᴹ', '刃齿虎'),
    'parlament': ('议ᴾᴸ', '议会'),
    'krizomel': ('虫ᴷᴿ', '叶甲'),
    'orangutan': ('猴ᴼ', '猩ᴼ'),
    'orangutang': ('猴ᴼᴳ', '猩ᴼᴳ'),
    'cetoni': ('虫ᶜᵀ', '甲ᶜ'),
    'ditisk': ('虫ᴰ', '甲ᴰ'),
    'dermest': ('虫ᴰᴿ', '甲ᴰᴿ'),
    'buprest': ('虫ᴮᵀ', '甲ᴮᴿ'),
    'blapt': ('虫ᴮᴾ', '甲ᴮᴾ'),
    'temperament': ('禀', '气质'),
    'harpal': ('虫ᴴ', '甲ᴴ'),
    'spatang': ('虫ˢᴾ', '海胆ˢ'),
    'tortrik': ('虫ᵀᵀ', '蛾ᵀᴿ'),
    'kalosom': ('虫ᴷᴸ', '甲ᴷᴹ'),
    'cimbopogon': ('草ᶜᴮ', '香茅ᶜᴹ'),
    'spalir': ('系ˢᴾ', '列ˢᴾ'),
    'katokal': ('虫ᴷᵀ', '蛾ᴷ'),
    'kamerops': ('木ᴷᴬᴹ', '棕ᴷ'),
    'ele': ('木ᴱᴸ', '油棕'),
    'veter': ('气ⱽ', '天气'),
    'kriptomeri': ('木ᴷᴿᴵ', '杉ᴷ'),
    'kubeb': ('木ᴷᴱ', '椒ᴷ'),
    'bagatel': ('琐', '小事'),
    'ciklon': ('旋ᶜ', '气旋'),
    'kairin': ('鸟ᴷᴺ', '鸭ᴷᴬ'),
    'haliaet': ('鸟ᴴᴸ', '海雕'),
    'anticiklon': ('抗ᴬ旋ᶜ', '反ᴬᴺ气旋'),
    'truf': ('菌ᵀ', '茸ᵀ'),
    'agarik': ('菌ᴬᴳ', '茸'),
    'helvel': ('菌ᴴᴸ', '茸ᴴᴸ'),
    'hidn': ('菌ᴴ', '茸ᴴ'),
    'micen': ('菌ᴹᴺ', '茸ᴹ'),
    'astre': ('菌ᴬ', '茸ᴬ'),
    'klatr': ('菌ᴷ', '茸ᴷ'),
    'peziz': ('菌ᴾ', '茸ᴾ'),
    'plute': ('菌ᴾᴸ', '茸ᴾᴸ'),
    'rusul': ('菌ᴿ', '茸ᴿ'),
    'foliot': ('菌ᶠᴸ', '茸ᶠ'),
    'geastr': ('菌ᴳ', '茸ᴳ'),
    'inocib': ('菌ᴵ', '茸ᴵ'),
    'kolibi': ('菌ᴷᴮ', '茸ᴷᴮ'),
    'kopren': ('菌ᴷᴾ', '茸ᴷᴾ'),
    'lakari': ('菌ᴸ', '茸ᴸ'),
    'lepiot': ('菌ᴸᴾ', '茸ᴸᴾ'),
    'lepist': ('菌ᴸˢ', '茸ᴸˢ'),
    'meruli': ('菌ᴹᴸ', '茸ᴹᴸ'),
    'paksil': ('菌ᴾᴷ', '茸ᴾᴷ'),
    'tremel': ('菌ᵀᴹ', '茸ᵀᴹ'),
    'boviste': ('菌ᴮⱽ', '茸ᴮⱽ'),
    'entolom': ('菌ᴱᴺ', '茸ᴱ'),
    'hifolom': ('菌ᴴᶠ', '茸ᴴᶠ'),
    'klavari': ('菌ᴷⱽ', '茸ᴷⱽ'),
    'kortici': ('菌ᴷᴿ', '茸ᴷᴿ'),
    'laktari': ('菌ᴸᴿ', '茸ᴸᴿ'),
    'marasmi': ('菌ᴹˢ', '茸ᴹˢ'),
    'pleŭrot': ('菌ᴾᵁ̆', '茸ᴾᵁ̆'),
    'polipor': ('菌ᴾᴾ', '茸ᴾᴾ'),
    'armilari': ('菌ᴬᴿ', '茸ᴬᴿ'),
    'fistulin': ('菌ᶠᵀ', '茸ᶠᵀ'),
    'giromitr': ('菌ᴳᴿ', '茸ᴳᴿ'),
    'higrocib': ('菌ᴴᴳ', '茸ᴴᴳ'),
    'higrofor': ('菌ᴴᴿ', '茸ᴴᴿ'),
    'klitocib': ('菌ᴷᴸ', '茸ᴷᴸ'),
    'kraterel': ('菌ᴷᵀ', '茸ᴷᵀ'),
    'likoperd': ('菌ᴸᴷ', '茸ᴸᴷ'),
    'strofari': ('菌ˢᵀ', '茸ˢ'),
    'trikolom': ('菌ᵀᴷ', '茸ᵀᴷ'),
    'ĉampinjon': ('菌ᶜ̂', '茸ᶜ̂'),
    'kortinari': ('菌ᴷᴼ', '茸ᴷᴼ'),
    'volvariel': ('菌ⱽᴸ', '茸ⱽ'),
    'ŝitak': ('菌ˢ̂', '茸ˢ̂'),
    'morkel': ('菌ᴹᴷ', '茸ᴹᴷ'),
    'macutak': ('菌ᴹᵀ', '松茸'),
    'bolet': ('菇', '茸ᴮ'),
    'kantarel': ('鸡油菌', '茸ᴷᴺ'),
    'amanit': ('鹅膏', '茸ᴬᴹ'),
    'instinkt': ('本', '本能'),
    'piĵam': ('睡ᴾ', '睡衣'),
    'molekul': ('分ᴹᴸ', '分子'),
    'martagon': ('草ᴹᴳ', '百合ᴹ'),
    'tine': ('虫ᵀ', '蛾ᵀ'),
    'hospital': ('医ᴴ', '医院'),
    'dioskore': ('草ᴰᴿ', '薯ᴰ'),
    'sfing': ('天蛾', '蛾ˢ'),
    'akeronti': ('虫ᴬᴵ', '蛾ᴬ'),
    'aĥeronti': ('虫ᴬᴴ̂', '蛾ᴬᴴ̂'),
    'atropos': ('虫ᴬᴾ', '蛾ᴬᵀ'),
    'eglanteri': ('草ᴱᴬ', '玫ᴱ'),
    'ocelot': ('兽ᴼᶜ', '猫ᴼ'),
    'skvaten': ('鱼ˢⱽ', '鲨ˢᵀ'),
    'larici': ('木ᴸᴿ', '松ᴸ'),
    'pterop': ('兽ᴾᵀ', '蝠ᴾᵀ'),
    'valabi': ('兽ⱽᴸ', '袋鼠ⱽ'),
    'filatel': ('邮ᶠ', '集邮'),
    'filateli': ('邮ᶠᴵ', '集邮ᶠᴵ'),
    'centimetr': ('厘ᶜᴹ', '厘米'),
    'mikoriz': ('菌ᴹᶻ', '菌ᴹ根ᴿᶻ'),
    'ding': ('兽ᴰ', '犬ᴰᴺ'),
    'teleskop': ('镜ᵀ', '远镜ˢᴷ'),
    'kiang': ('兽ᴷ', '驴ᴷ'),
    'balot': ('票ᴮᴬ', '投票'),
    'bantam': ('鸟ᴮᴺ', '鸡ᴮ'),
    'vanes': ('虫ⱽᴺ', '蝶ⱽ'),
    'pumik': ('磨ᴾᴹ', '浮石'),
    'kilometr': ('千ᴷ', '千ᴷ米'),
    'milimetr': ('毫ᴹᴹ', '毫米'),
    'pinastr': ('木ᴾᴿ', '松ᴾˢ'),
    'pipistrel': ('兽ᴾᴾ', '蝠ᴾ'),
    'ligatur': ('结扎', '结ᴸᵀ'),
    # 2026-11-01 adopted labels and their identifier-only collision owners.
    'karot': ("胡萝卜", "参ᴷ"),
    'panak': ("草ᴾᴺ", "参ᴾ"),
    'ginseng': ("草ᴳᴳ", "参ᴳ"),
    'karoten': ("萝卜素", "参ᴷ素"),
    'instig': ("唆", "促ᴵ"),
    'elegi': ("挽歌", "哀歌"),
    'delic': ("珍", "悦ᴰ"),
    'delekt': ("悦ᴰ", "悦ᴰᴷ"),
    'pense': ("草ᴾˢ", "草ᴾᴺ"),
    'psilofit': ("草ᴾᶠ", "草ᴾˢ"),
    'pasiflor': ("草ᴾᴬˢ", "草ᴾᶠ"),
    # 2026-11-02 approved display changes; no frozen legacy edits.
    'eŭfori': ("欣快", "快ᴱ"),
    'sofism': ("诡辩", "伪辩"),
    # Later adopted hibisk representative character; frozen legacy is unchanged.
    'hibisk': ("芙蓉", "芙"),
    # Four later user-adopted labels; fixed legacy remains unchanged.
    'slum': ('贫窟', '贫区'),
    'mastik': ('腻子', '胶ᴹ'),
    'ekspektor': ('咳痰', '咳出'),
    'kokle': ('耳蜗', '耳螺'),
    # Three later user-adopted labels; fixed legacy remains unchanged.
    'arbitr': ('擅', '任ᴬᴿ'),
    'eklektik': ('折衷', '折中'),
    'kalejdoskop': ('万花筒', '万花镜'),
    # Five later user-adopted labels; fixed legacy remains unchanged.
    'streb': ('奋', '努ˢ'),
    'vind': ('裹', '包ⱽ'),
    'steg': ('撑', '支ˢ'),
    'fotel': ('扶椅', '肘椅'),
    'deprim': ('沮丧', '消沉'),
    # Three later user-adopted labels; fixed legacy remains unchanged.
    'kompuls': ('逼', '迫ᴷ'),
    'langvor': ('倦', '疲ᴸᴺ'),
    'setl': ('居', '住ˢ'),
    # Later user-adopted infest label; fixed legacy remains unchanged.
    'infest': ('患', '侵ᴵᶠ'),
    # Later user-adopted frog label; fixed legacy remains unchanged.
    'frog': ('辙叉', '轨叉'),
    # 2026-11-08 explicitly adopted labels; fixed legacy remains unchanged.
    'mitoz': ('等分', '丝分'),
    'kariokinez': ('等分ᴷ', '丝分ᴷ'),
    'ambl': ('踱', '对侧步'),
    'spekulativ': ('猜ˢ', '思辨'),
    'invit': ('邀', '招'),
    'vermiĉel': ('粉丝', '细面'),
    'pivot': ('旋ᴾ', '轴ᴾ'),
    'piruet': ('旋ᴾᴿ', '旋ᴾ'),
    'admir': ('佩', '赏'),
    'aprez': ('赏', '赏ᴬᴾ'),
    'inteligent': ('聪', '智ᴵᴳ'),
    'inund': ('淹', '洪'),
    'diluv': ('洪', '洪ᴰ'),
    'masaĝ': ('摩', '揉ᴹ'),
    'paŭz': ('歇', '停ᴾ'),
    'gajn': ('赢', '获ᴳ'),
    'sor': ('腾', '升ˢ'),
    'sakristi': ('圣器', '圣器室'),
    'sambuk': ('接骨', '接骨木'),
    'svarm': ('拥', '群ˢ'),
    'beton': ('混凝', '混凝土'),
    'ego': ('吾', '我ᴱ'),
    'egoist': ('己ᴱ', '我ᴱ家'),
    'rekrut': ('征募', '新兵'),
    'grenat': ('石榴', '榴石'),
    'ŝaŭm': ('沫', '泡'),
    'ampol': ('泡', '泡ᴬ'),
    'kvorum': ('足数', '够数'),
    'desegn': ('绘', '描ᴰ'),
    'piktur': ('描ᴾᴷ', '绘'),
    'flan': ('蛋奶', '饼ᶠ'),
    'aline': ('换行', '段ᴬ'),
    'ekvator': ('赤', '赤道'),
    'halofit': ('草ᴴᶠ', '盐ᴴ植ᶠ'),
    'deodar': ('木ᴰᴰ', '雪松ᴰ'),
    'duk': ('公爵', '爵ᴰ'),
    'dig': ('拦', '堤'),
    'ĝet': ('堤', '堤ᴳ̂'),
    'izatis': ('兽ᴵ', '狐ᴵ'),
    'mug': ('木ᴹᵁ', '松ᴹ'),
    'klementin': ('木ᴷᴸᴱ', '橘ᴷ'),
    'hektar': ('公顷', '百ᴴ亩'),
    'korsak': ('兽ᴷˢ', '狐ᴷ'),
    'hematit': ('矿ᴴ', '赤铁矿'),
    'kolokazi': ('草ᴷᶻ', '芋'),
    'kolokasi': ('草ᴷᴼᴸ', '芋ᴷˢ'),
    'orcin': ('兽ᴼᴿ', '虎鲸ᴼᶜ'),
    'grosulari': ('木ᴳˢ', '醋栗ᴳᴸ'),
    'unci': ('兽ᵁᶜ', '豹ᵁ'),
    'fenikopter': ('鸟ᶠᴾ', '火烈鸟ᶠᴺ'),
    'polen': ('粉ᴾᴺ', '花粉'),
    'otari': ('兽ᴼ', '海狮'),
    'pakiderm': ('兽ᴾᴷ', '厚皮ᴰ'),
    'polenolog': ('粉ᴾᴺ学家', '花粉学家'),
    'polenologi': ('粉ᴾᴺ学ᴸᴳ', '花粉学ᴸᴳ'),
    'polenoz': ('粉ᴾᴺ症ᴼ', '花粉症ᴼ'),
    'impertinent': ('放肆', '无礼'),
    'supermarkt': ('市ˢ', '超市'),
    'manat': ('兽ᴹᴬ', '海牛'),
    'dugong': ('兽ᴰᴳ', '海牛ᴰ'),
    'rosmar': ('海豹ᴿ', '海象'),
    'universitat': ('学ᵁ', '大学'),
    'boac': ('鹿ᴮ', '驯鹿ᴮ'),
    'karibu': ('兽ᴷᴿ', '驯鹿ᴷ'),
    'apotek': ('药ᴬ', '药店'),
    'banjan': ('木ᴮᴺ', '榕ᴮ'),
    'kari': ('蛀牙', '虫牙'),
    'dafodil': ('草ᴰᶠ', '水仙ᴰ'),
    'aplaŭd': ('鼓ᴬ', '拍手'),
    'satelit': ('星ˢᵀ', '卫星'),
    'licen': ('虫ᴸᶜ', '蝶ᴸᶜ'),
    'bibliotek': ('库ᴮ', '书库'),
    'kastane': ('木ᴷᴬˢ', '栗ᴷˢ'),
    'hipermetrop': ('远ᴴ', '远视'),
    'kalson': ('裤ᴷ', '内裤'),
    'streptopeli': ('鸟ˢᴱ', '鸽ˢ'),
    'malus': ('木ᴹˢ', '苹ᴹ'),
    'gosipi': ('草ᴳˢ', '棉ᴳ'),
    'karcin': ('虾ᴷᶜ', '蟹ᴷᶜ'),
    'ekv': ('兽ᴱ', '马ᴱ'),
    'pecaj': ('草ᴾᶜ', '白菜'),
    'elektrod': ('极ᴱᴸ', '电极'),
    'tazet': ('草ᵀᶻ', '水仙ᵀ'),
    'makaon': ('虫ᴹᴷ', '蝶ᴹ'),
    'turbot': ('鱼ᵀᴮ', '比目鱼ᵀ'),
    'uter': ('宫ᵁ', '子宫'),
    'pirus': ('木ᴾᴵ', '梨ᴾˢ'),
    'eklezi': ('教ᴱ', '教会'),
    'uterit': ('宫ᵁ炎ᵀ', '子宫炎ᵀ'),
    'legend': ('传ᴸ', '读须'),
    'kupres': ('木ᴷˢ', '柏ᴷ'),
    'desmod': ('兽ᴰˢ', '蝠ᴰ'),
    'stakis': ('草ˢᵀᴬ', '水苏ˢˢ'),
    'kolibr': ('鸟ᴷᴮ', '蜂鸟'),
    'unaŭ': ('兽ᵁ', '树懒ᵁ'),
    'mebl': ('具ᴹ', '家具'),
    'pumili': ('木ᴾᴹ', '松ᴾᴹ'),
    'labrusk': ('草ᴸᴮ', '葡ᴸ'),
    'kontralt': ('女低', '女低音'),
    'robur': ('木ᴿᴮ', '橡ᴿ'),
    'aŭrikulari': ('菌ᴬᵁ̆', '木耳'),
    'futbal': ('球ᶠ', '足球'),
    'negund': ('木ᴺᴳ', '枫ᴺ'),
    'citron': ('果ᶜ', '柠ᶜ'),
    'strob': ('木ˢᵀ', '松ˢ'),
    'miceli': ('菌ᴹᴱ', '菌丝体'),
    'bradip': ('兽ᴮᴿ', '树懒ᴮ'),
    'antarkt': ('南ᴬ', '反ᴬ极ᴬ'),
    'karton': ('板ᴷ', '纸板'),
    'kanin': ('齿ᴷ', '犬齿'),
    'tanka': ('歌ᵀ', '短歌'),
    'tenis': ('网ᵀ', '网球'),
    'koriz': ('炎ᴷᴿ', '鼻炎'),
    'knot': ('结ᴷᵀ', '节ᴷ'),
    'farmaci': ('药ᶠᶜ', '药学'),
    'eksterm': ('歼', '灭ᴱᴷ'),
    'tripanosom': ('原兽ᵀ', '原兽'),
    'deism': ('神主义ᴰ', '神主义'),
    'deist': ('神家ᴰ', '神家'),
    'dodekaedr': ('十二面ᴱᴰ', '十二面ᴱ'),
    'kseroftalmi': ('干ᴷ目ᴼᶠᴷ', '干ᴷ目ᴼᶠ'),
    'metapsiki': ('超ᴹ心ᴾˢᴹ', '超ᴹ心ᴾ'),
    'pedofili': ('童ᴾ爱ᶠᴾ', '童ᴾ爱ᶠ'),
    'polifoni': ('多ᴾ声ᶠᴼᴾ', '多ᴾ声ᶠᴼ'),
    'polipodi': ('多ᴾ足ᴾᴼᴾ', '多ᴾ足ᴾᴼ'),
}

def historical_current_bytes(raw):
    restored, seen = [], set()
    for line in raw.splitlines(keepends=True):
        body = line.rstrip(b'\r\n'); ending = line[len(body):]
        cells = next(csv.reader([body.decode('utf-8-sig')]))
        root = norm(cells[0])
        if root in LATER_CURRENT_ASSIGNMENTS:
            old, new = LATER_CURRENT_ASSIGNMENTS[root]
            if root in seen or body.decode('utf-8') != root + ',' + new:
                raise ValueError('Unexpected later assignment row: ' + root)
            seen.add(root)
            if old is None:
                continue  # This independent root was added after the historical baseline.
            line = (root + ',' + old).encode('utf-8') + ending
        restored.append(line)
    if seen != set(LATER_CURRENT_ASSIGNMENTS):
        raise ValueError('Missing later approved current assignment')
    return b''.join(restored)

def strip_ruby(value):
    return re.sub(r'</?ruby>', '', re.sub(r'<rt[^>]*>.*?</rt>', '', value, flags=re.S))

def visible(value):
    return html.unescape(re.sub('<[^>]*>', '', strip_ruby(value))).replace('\xa0', ' ')

def original(value):
    value = re.sub(r'<ruby>(.*?)<rt[^>]*>(.*?)</rt></ruby>', lambda m:m[2], value, flags=re.S)
    return html.unescape(re.sub('<[^>]*>', '', value)).replace('\xa0', ' ')

class ManualCsv71Tests(unittest.TestCase):
    def test_01_exact_append_language_consistency_and_legacy_authority(self):
        self.assertEqual(len(ADDED), 71)
        maps = {}
        for item in SCOPE['files']:
            raw = (ROOT/item['relative_path']).read_bytes()
            rows = mapping(raw)
            retained, appended = [], []
            for line in raw.splitlines(keepends=True):
                root = norm(next(csv.reader([line.decode('utf-8-sig')]))[0])
                (appended if root in ADDED else retained).append(line)
            retained_bytes = b''.join(retained)
            before = historical_current_bytes(retained_bytes) if item['edition'] == 'current' else retained_bytes
            self.assertEqual(len(before), item['before_bytes'])
            self.assertEqual(hashlib.sha256(before).hexdigest(), item['before_sha256'])
            self.assertTrue(raw.startswith(retained_bytes))
            self.assertEqual(len(appended), 71)
            self.assertEqual(len(rows), item['authority_rows'] + (1 if item['edition'] == 'current' else 0))
            self.assertEqual(mapping(b''.join(appended)), {r:v[item['edition']] for r,v in ADDED.items()})
            maps[item['edition'], item['lang']] = rows
            REPORT['csv'].append({'edition':item['edition'], 'language':item['lang'],
                                  'rows':len(rows), 'original_bytes_reconstructed':True,
                                  'later_approved_current_changes_reversed':list(LATER_CURRENT_ASSIGNMENTS) if item['edition']=='current' else []})
        for edition in ('current', 'legacy'):
            self.assertEqual(maps[edition,'JA'], maps[edition,'ZH'])
            self.assertEqual(maps[edition,'JA'], maps[edition,'KO'])
        legacy = ROOT/'assignment_editions/legacy'
        authority = {}
        for row in csv.reader(io.StringIO((legacy/'_kanji_map_master.tsv').read_text('utf-8-sig')), delimiter='\t'):
            if len(row) >= 3 and row[1] and row[2]:
                root = norm(row[1].strip())
                authority[root] = root if row[2] == '未対応' else row[2]
        for row in csv.DictReader(io.StringIO((legacy/'_identifier_sidecar.tsv').read_text('utf-8-sig')), delimiter='\t'):
            if row['disp'] != '未対応':
                authority[norm(row['root'])] = row['disp']
        self.assertEqual(maps['legacy','JA'], authority)
        for root in ('prioritat', 'spermatozo'):
            self.assertNotIn(root, authority)
        self.assertEqual({r for r,v in ADDED.items() if v['current'] != v['legacy']}, {'endoskopi','mikroskopi','antheli','biplan','naftil','vulkaniz','salikilat','butilhidroksi','dimetoksi','dietil','neornit'})

    def test_02_every_added_root_manual_preview_variants_and_stored_decomposition(self):
        for lang in ('JA','ZH','KO'):
            app = ROOT/f'Esperanto-Kanji-Ruby-{lang}'
            ov = load(app/'esp_overlay_module.py', 'csv71_manual_'+lang)
            data = str(app/'app_data')
            prior = {}
            for edition in ('legacy','current'):
                for root, values in ADDED.items():
                    decomp = root+'/o'
                    segments = ov.segment_glosses(decomp, data, edition)
                    correction = ov.build_correction(decomp, data, edition)
                    self.assertEqual(visible(segments[0][2]), values[edition])
                    self.assertEqual(correction['decomp'], decomp)
                    self.assertEqual(correction['word'], root+'o')
                    for word, rendered in correction['kanji']:
                        self.assertEqual(original(rendered), word)
                        self.assertEqual(visible(rendered), (values[edition] + 'o').upper() if word.isupper() else values[edition] + 'o')
                    if edition == 'legacy':
                        prior[root] = correction
                    else:
                        self.assertEqual(prior[root]['ruby'], correction['ruby'])
                    REPORT['manual'].append({'language':lang,'edition':edition,'root':root,**correction})
                # Session/backup entries are regenerated using the selected edition.
                stored = [{'word':'endoskopio','decomp':'endoskopi/o','kanji':[['endoskopio','OLD']]}]
                with patch.object(ov, 'load_corrections', return_value=stored):
                    entries = ov.load_overlay_entries(data, 'kanji', edition)
                self.assertEqual(dict((r[0],r[1]) for r in entries)['endoskopio'],
                                 ov.build_correction('endoskopi/o',data,edition)['kanji'][0][1])
                self.assertEqual(stored[0]['decomp'], 'endoskopi/o')

    def test_03_normal_at_annotations_and_custom_rules_keep_existing_behavior(self):
        expected = {(r['language'],r['edition'],r['mode'],r['input']):r['output']
                    for r in SCOPE['normal_expected']}
        inputs = SCOPE['normal_inputs']
        for lang in ('JA','ZH','KO'):
            app = ROOT/f'Esperanto-Kanji-Ruby-{lang}';data = app/'app_data'
            rt = load(app/'esp_text_replacement_module.py','csv71_rt_'+lang)
            ov = load(app/'esp_overlay_module.py','csv71_runtime_overlay_'+lang)
            ed = load(app/'esp_assignment_edition.py','csv71_ed_'+lang)
            ps = rt.import_placeholders(str(data/'placeholders_skip.txt'))
            pl = rt.import_placeholders(str(data/'placeholders_localcapture.txt'))
            for edition in ('current','legacy'):
                for mode, fmt in FORMATS.items():
                    gg, gl, g2 = ed.load_lists(data, mode, edition)
                    om = 'kanji' if mode == 'pure' else mode
                    overlay = ov.load_overlay_entries(str(data), om, edition)
                    if mode == 'pure': overlay = [[a,strip_ruby(b),c] for a,b,c in overlay]
                    gg = ov.merge_overlay(gg, overlay)
                    def render(text, rules):
                        return rt.orchestrate_comprehensive_esperanto_text_replacement(
                            text,ps,gl,pl,rules,g2,fmt,reviewed_local_decompositions=True)
                    parts = [x.strip() for x in render(' ◆ '.join(inputs),gg).split('◆')]
                    self.assertEqual(len(parts),len(inputs))
                    groups = {}
                    outputs = dict(zip(inputs,parts))
                    for word, value in zip(inputs,parts):
                        auto = ov.auto_overlay_entries(value,str(data),om,edition)
                        if mode == 'pure': auto = [[a,strip_ruby(b),c] for a,b,c in auto]
                        if auto: groups.setdefault(json.dumps(auto,ensure_ascii=False),[]).append(word)
                    for encoded, words in groups.items():
                        values = [x.strip() for x in render(' ◆ '.join(words),ov.merge_overlay(gg,json.loads(encoded))).split('◆')]
                        outputs.update(zip(words,values))
                    for word,value in outputs.items():
                        self.assertEqual(value,expected[lang,edition,mode,word],(lang,edition,mode,word))
                        REPORT['runtime'].append({'language':lang,'edition':edition,'mode':mode,'input':word,'output':value})
                    ed._load_lists_cached.clear();del gg,gl,g2;gc.collect()
            # Arbitrary uploaded tables retain their own mapping and local rules.
            out = rt.orchestrate_comprehensive_esperanto_text_replacement(
                'aerosolo @aerosol@o',ps,[['aerosol','LOCAL','@990000@']],pl,
                [['aerosolo','CUSTOM','$990000$']],[],FORMATS['pure'],reviewed_local_decompositions=False)
            self.assertEqual(out,'CUSTOM LOCALo')

    def test_04_cache_refresh_metadata_edition_mode_and_download_identity(self):
        for lang in ('JA','ZH','KO'):
            app=ROOT/f'Esperanto-Kanji-Ruby-{lang}';data=app/'app_data'
            ed=load(app/'esp_assignment_edition.py','csv71_metadata_'+lang)
            ov=load(app/'esp_overlay_module.py','csv71_cache_'+lang)
            signatures={}
            with patch.object(ed.st,'session_state',{}):
                for edition in ('current','legacy'):
                    options={'mode':'kanji','format':FORMATS['kanji'],'letters':'circumflex'}
                    meta=ed.result_metadata(data,edition,render_options=options)
                    signatures[edition]=meta['signature']
                    self.assertTrue(ed.result_matches(meta,data,edition,render_options=options))
                    self.assertFalse(ed.result_matches(meta,data,'legacy' if edition=='current' else 'current',render_options=options))
                    self.assertFalse(ed.result_matches(meta,data,edition,render_options={**options,'mode':'ruby'}))
                    self.assertIn(edition,ed.download_filename('result',meta,'html'))
                    self.assertIn(meta['signature'],ed.html_download_metadata(meta))
                    # A stale pre-completion cache entry cannot conceal newly appended rows.
                    path=ed.resolve_path(data,'kanji_csv',edition)
                    widths=data/'char_widths.json';ws=widths.stat();stamp=path.stat()
                    key=(str(path.resolve()),ov.KANJI_FMT,edition)
                    ov._ROOT_DICT_CACHE[key]=((stamp.st_mtime_ns,stamp.st_size-1,ws.st_mtime_ns,ws.st_size),{})
                    refreshed=ov._build_root_dict(str(data),ov.KANJI_CSV,ov.KANJI_FMT,edition)
                    self.assertEqual(visible(refreshed['endoskopi']),ADDED['endoskopi'][edition])
                    REPORT['metadata'].append({'language':lang,'edition':edition,'signature':meta['signature'],'cache_refreshed':True})
                self.assertNotEqual(signatures['current'],signatures['legacy'])
                custom=ed.result_metadata(data,'current','custom-bytes',{'mode':'pure'})
                self.assertIsNone(custom['edition_id'])
                self.assertEqual(custom['source_id'],'custom_json')

if __name__ == '__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--report',type=Path);args=parser.parse_args()
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(ManualCsv71Tests))
    if args.report:
        args.report.write_text(json.dumps({'passed':result.wasSuccessful(),'tests':result.testsRun,**REPORT},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    raise SystemExit(0 if result.wasSuccessful() else 1)

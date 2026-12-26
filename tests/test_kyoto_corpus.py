"""Regression probes. Only individual forms and synthetic phrases are needed."""
from pathlib import Path
import importlib.util
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "Esperanto-Kanji-Ruby-JA"
DATA = APP / "app_data"
EXPECTED = """
opozici/aj opozici/ajn person/nom/ojn pli/jar/iĝ/i team/an/ojn
traduk/team/an/ojn vort/uz/on amas antaŭ/ek/o aper/dat/o
ap/o aristokrat/in/o aristotel/an/ojn arme/ec/ig/it/aj arĥont/ojn
atest/ant/ojn atest/int/ojn azud/o aŭskult/o/vizit/oj aŭskult/o/vizit/ojn
aŭskult/o/vizit/on bird/ov/o dekstr/em/ul/oj direkt/iĝ/ant/an domajn/o
ekskurs/an/oj eksonim/a eksonim/on ekster/mov/ad/aj emoĝi/a
emoĝi/o emoĝi/oj emoĝi/ojn emoĝi/on fantom/aĵ/oj
filozofi/ajn filozofi/on frit/it/aĵ/oj glu/riz/ajn gvid/end/aj
inter/etn/a inter/etn/aj japan/in/o karaok/ej/o kod/ar/o
koleg/in/oj kon/il/on kontraŭ/kvir/ec/on kore/e kore/lingv/aj
kore/lingv/ajn land/ar/on mal/fid/ind/a manĉoŭku/an mult/ec/o
ne/material/a numer/ar/o pael/on pik/ec/o pitagor/an/ojn
platon/ist/ojn plur/kultur/ism/o posten/akir/ad/o posten/akir/ajn pov/ant/aj
protagonism/a pur/eg/an real/ig/il/o regul/ar/ojn ri/n
rub/o saĝ/eg/a sen/de/ten/ec/o sidnej/an/o skan/aĵ/oj
spion/il/oj tekno/muzik/o valenci/an/oj vid/ebl/ec/o ŝtat/ec/o
Land/ar/o Land/ar/on Emoci/eg/o Ekran/kapt/o Filozofi/on
Opozici/aj Uni/a inter/mond/a jutub/kanal/oj Gem/o/log/oj
Tekno Niĝer/io NIĜER/IO niĝer/ia filozof/ioj
Manĉu/land/o Manĝur/io MANĈOŬKU/O Manĉoŭku/o Manĉoŭku/on
Manĉoŭkŭ/o Manĉoŭkŭ/on Manĝoŭkŭ/o Sinĉin/o Ŝinkin/o
Kvantung/a Guomindang/o Haloven/o Haloven/on haloven/a
Portharkort/o Lukian/o Samosat/o Apulej/o Antisten/o
""".split()
TAG = re.compile(r'<ruby[^>]*>(.*?)<rt[^>]*>(.*?)</rt></ruby>', re.S)


def load(filename):
    spec = importlib.util.spec_from_file_location("_kyoto_" + filename, APP / (filename + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class KyotoWords(unittest.TestCase):
    def test_local_scan_in_workers(self):
        for lang in ("JA", "ZH", "KO"):
            path = ROOT / ("Esperanto-Kanji-Ruby-" + lang) / "esp_text_replacement_module.py"
            spec = importlib.util.spec_from_file_location("_worker_" + lang, path)
            worker = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(worker)
            args = ([], [("vin", "酒", "$1001$")], ["@101@"], [], [],
                    "HTML格式_Ruby文字_大小调整_汉字替换", True, "current")
            text, scan = worker.process_segment(["@vin@"], *args, capture_autofix=True)
            self.assertIn("酒", text, lang)
            self.assertNotIn("酒", scan, lang)
            self.assertEqual(text, worker.process_segment(["@vin@"], *args))

    def test_marker_lookalikes(self):
        app = load("esp_text_replacement_module")
        for text in ("@RADİO@@ETER@OJN", "@sın@@prezent@ojn", "@testo kaj tranſportadon@"):
            matches = app._at_enclosed_matches(text)
            overrides = {}
            result = app._local_noun_context(
                text, matches, overrides, [], "HTML格式_Ruby文字_大小调整", str)
            self.assertEqual(result, matches)
            self.assertEqual(overrides, {})

    def test_boundaries(self):
        app = load("esp_text_replacement_module")
        expected = {w.replace("/", ""): w for w in EXPECTED}
        self.assertEqual(len(expected), 115)
        self.assertEqual({k: "/".join(filter(None, parts)) for k, parts in app._KYOTO_PARTS.items()
                          if k not in app._KYOTO_FOREIGN}, expected)
        self.assertTrue(all(app._KYOTO_PARTS[word] == (word,) for word in app._KYOTO_FOREIGN))
        line = "mi amas vin amas-movado rubo rubo-reciklejo rin aŭskultas rin emoĝion2. xapo apog"
        matches, _ = app._kyoto_words(line, [], "")
        self.assertEqual([m[1] for m in matches], ["amas", "rubo", "rin", "emoĝion"])

    def test_bundled_modes(self):
        sys.path.insert(0, str(APP))
        self.addCleanup(sys.path.remove, str(APP))
        app = load("esp_text_replacement_module")
        ed = load("esp_assignment_edition")
        ov = load("esp_overlay_module")
        # A hyphenated fragment can also go through stranded-letter repair.
        # The accusative must not turn into the fractional suffix there.
        for word, decomposition in (("selekton", "selekt/o/n"), ("senhavon", "sen/hav/o/n")):
            self.assertEqual(ov.autofix_decomp(word, str(DATA), "current"), decomposition)
            candidate = ov.build_correction(decomposition, str(DATA), "current")
            for mode in ("kanji", "ruby"):
                self.assertTrue(dict(candidate[mode])[word].endswith("on"))
        skip = app.import_placeholders(str(DATA / "placeholders_skip.txt"))
        local = app.import_placeholders(str(DATA / "placeholders_localcapture.txt"))
        words = [s.replace("/", "") for s in EXPECTED]
        lines = [{"rin": "aŭskultas rin", "amas": "amas-movado",
                  "rubo": "rubo-reciklejo"}.get(w, w) for w in words]
        lines += ["Mi amas vin.", "butana acido kaj butana kulturo.", "butananoj",
                  "butana", "Butano", "butono", "rinoangulo", "@team@@an@ojn",
                  "%teamanojn%", "Green", "Pegasus", "emoĝion2.", "sene", "@rin@", "nenie", "@sen@e", "%sene%",
                  "Landaron", "Opoziciaj", "Ekrankapto", "Unia", "intermonda",
                  "Filozofion", "Emociego", "Gemologoj", "Niĝerio", "Harvard",
                  "Manĉoŭkuo", "Hiro", "Hiroko", "Spotify", "jutubkanaloj", "https://example.org/lingvo",
                  "https://example.org/@kaj@/cx/%20?q=lando"]
        inflected = {
            "%pasportojn%": "pasportojn",
            "@arab@on": "arabon",
            "@grek@on": "grekon",
            "@meningit@on": "脑膜炎ᵀon",
            "@nitrat@ojn": "氮盐ᴬojn",
            "@pasportojn@": "护照ojn",
            "@ripoz@@ej@ojn": "休所ojn",
            "@tereftalat@ojn": "tereftalatojn",
            "SPICISTON": "香家ON",
            "alfrontadon": "向前ᶠ行on",
            "araboj": "araboj",
            "arabojn": "arabojn",
            "arabon": "arabon",
            "decembrojn": "十二月ojn",
            "direktorojn": "导ᴰojn",
            "ekhaltis": "始停is",
            "ekzekutadon": "执行on",
            "etulinoj": "小者女oj",
            "etulinojn": "小者女ojn",
            "etulinon": "小者女on",
            "gotikojn": "gotikojn",
            "grekon": "grekon",
            "interezojn": "利ᴵojn",
            "klasano": "级员o",
            "klasanoj": "级员oj",
            "klasanojn": "级员ojn",
            "klasanon": "级员on",
            "laboradojn": "劳行ojn",
            "meningitoj": "脑膜炎ᵀoj",
            "meningitojn": "脑膜炎ᵀojn",
            "meningiton": "脑膜炎ᵀon",
            "nitratoj": "氮盐ᴬoj",
            "nitratojn": "氮盐ᴬojn",
            "nitraton": "氮盐ᴬon",
            "opozicioj": "对ᴼoj",
            "opoziciojn": "对ᴼojn",
            "opozicion": "对ᴼon",
            "pasportojn": "护照ojn",
            "patrineto": "父女小o",
            "realismojn": "实主义ojn",
            "ripozejojn": "休所ojn",
            "salatojn": "salatojn",
            "sam-klasano": "同-级员o",
            "sam-klasanoj": "同-级员oj",
            "solidarojn": "团ˢojn",
            "spiciston": "香家on",
            "subirojn": "下往ojn",
            "supervivadon": "上ˢᴾ活行on",
            "teatraĵeton": "剧物小on",
            "tereftalatoj": "tereftalatoj",
            "tereftalatojn": "tereftalatojn",
            "tereftalaton": "tereftalaton",
            "atributoj": "归ᴬᵀoj",
            "atributojn": "归ᴬᵀojn",
            "atributon": "归ᴬᵀon",
            "blogon": "blogon",
            "celatoj": "标被oj",
            "celatojn": "标被ojn",
            "celaton": "标被on",
            "deirigojn": "从往使ojn",
            "devenoj": "从来oj",
            "devenojn": "从来ojn",
            "devenon": "从来on",
            "diskonigadon": "散认使行on",
            "drinkadoj": "饮ᴰ行oj",
            "drinkadojn": "饮ᴰ行ojn",
            "drinkadon": "饮ᴰ行on",
            "generalojn": "将ᴳojn",
            "geologiojn": "地ᴳ学ᴸᴳojn",
            "insularojn": "岛群ojn",
            "kaŝobservadon": "藏观行on",
            "kleroj": "文oj",
            "klerojn": "文ojn",
            "kleron": "文on",
            "komplezeton": "惠小on",
            "malsimetriojn": "反称ˢojn",
            "mikadojn": "mikadojn",
            "monuloj": "钱者oj",
            "monulojn": "钱者ojn",
            "monulon": "钱者on",
            "pedagogioj": "教ᴾᴵoj",
            "pedagogiojn": "教ᴾᴵojn",
            "pedagogion": "教ᴾᴵon",
            "planŝanĝadon": "划变行on",
            "psikanalizistoj": "心ᴾˢ析家oj",
            "psikanalizistojn": "心ᴾˢ析家ojn",
            "psikanaliziston": "心ᴾˢ析家on",
            "radarojn": "radarojn",
            "realigiloj": "实使具oj",
            "realigilon": "实使具on",
            "reprezentadon": "再呈行on",
            "rigardadojn": "看行ojn",
            "rokokojn": "rokokojn",
            "rokokon": "rokokon",
            "silabarojn": "节ˢ群ojn",
            "trinkadojn": "饮行ojn",
            "ĝojadojn": "喜行ojn",
        }
        checked = {
            "manĉura": "manĉura", "Masao": "Masao", "Chopin": "Chopin",
            "kampuso": "kampuso", "mangao": "mangao", "jutubo": "jutubo",
            "jutubon": "jutubon", "jutuboj": "jutuboj", "jutubojn": "jutubojn",
            "milionfoje": "百万次e", "dekokjarulojn": "十八年者ojn",
            "DEGUĈI Onisaburo": "DEGUĈI Onisaburo", "Victor Petitjean": "Victor Petitjean",
            "polo": "马球", "poloj, germanoj": "poloj, germanoj",
            "sendota": "无妆a", "letero sendota": "信ᴸo 送待a",
            "@kler@on": "文on", "%kleron%": "kleron", "@insul@@ar@ojn": "岛群ojn",
        }
        # Independent inflections of 62 more nouns. The spelling of a
        # compound can differ from the units used for explanatory glosses.
        noun_cases = {
            "ag manier": ("办式", "ojn"),
            "akuz ant": ("诉ᴬ在", "on oj ojn"),
            "ali konstru ad": ("别建行", "on"),
            "anark ist": ("无政家", "ojn"),
            "aplik ad": ("用ᴬ行", "on oj ojn"),
            "arog ant aĵ": ("傲在物", "on oj ojn"),
            "aseptik": ("aseptik", "on oj ojn"),
            "atom ism": ("子ᴬ主义", "on oj ojn"),
            "aĉet um ad": ("买um行", "on"),
            "aŭtor in": ("作ᴬ女", "ojn"),
            "barok": ("barok", "ojn"),
            "bicikl ad": ("车ᴮᶜ行", "on oj ojn"),
            "brigad an": ("旅ᴮ员", "on oj ojn"),
            "diskriminaci ad": ("歧行", "on"),
            "el japan ig ad": ("出japan使行", "on"),
            "etno log": ("族ᴱo学家", "ojn"),
            "film direktor": ("影ᶠ导ᴰ", "ojn"),
            "frand aĵ": ("品物", "on oj ojn"),
            "grand duk uj": ("大爵ᴰ器", "on"),
            "gvid ist": ("导家", "ojn"),
            "help ad": ("助行", "ojn"),
            "help int": ("助过", "ojn"),
            "inform ad": ("告行", "ojn"),
            "inter ag ad": ("间办行", "on"),
            "invent aĵ": ("创ᴵ物", "ojn"),
            "klaŭstr": ("修院ᴷᵁ̆", "ojn"),
            "kok in ej": ("鸡女所", "ojn"),
            "konserv il": ("存ᴷ具", "on oj ojn"),
            "kontakt ad": ("接行", "on"),
            "krokodil ad": ("鳄行", "on"),
            "labor eg": ("劳巨", "on"),
            "labor feri ad": ("劳假行", "on oj ojn"),
            "mal dik ul et": ("反厚者小", "on"),
            "mal util": ("反益", "ojn"),
            "mastr ad": ("主行", "ojn"),
            "oksid ad": ("氧化行", "on oj ojn"),
            "pli bon ig ad": ("更良使行", "on"),
            "pren ad": ("拿行", "ojn"),
            "radio eter": ("radioeter", "on oj ojn"),
            "raport ad": ("报ᴿ行", "ojn"),
            "sam klub an": ("同社ᴷ员", "on oj ojn"),
            "sam lok an": ("同处员", "on oj ojn"),
            "selekt": ("选ˢ", "on"),
            "sen hav": ("无有", "on"),
            "sever ec": ("严性", "ojn"),
            "sin mort ig": ("己n死使", "ojn"),
            "sin prezent": ("己n呈", "ojn"),
            "singapur an": ("singapur员", "on oj ojn"),
            "taks ant": ("评在", "ojn"),
            "tegment et": ("顶ᵀ小", "on"),
            "telefon int": ("远声ᶠᴼ过", "on oj ojn"),
            "tibetolog": ("tibeto学家", "on oj ojn"),
            "tra ir": ("穿往", "ojn"),
            "trans port ad": ("越运行", "on"),
            "uro logi": ("尿ᵁᴼ学ᴸᴳ", "ojn"),
            "ven ig": ("来使", "on oj ojn"),
            "verk ant": ("作在", "ojn"),
            "vor em": ("贪食倾", "ojn"),
            "ĉef urb an": ("首市员", "on oj ojn"),
            "ĉeval et": ("马小", "ojn"),
            "ĉiĉeron ad": ("导ᶜ̂行", "on"),
            "ŝpar kont": ("省账", "ojn"),
        }
        boundaries = {}
        for decomposition, (han, endings) in noun_cases.items():
            parts = decomposition.split()
            for ending in endings.split():
                form = "".join(parts) + ending
                self.assertNotIn(form, inflected)
                inflected[form] = han + ending
                boundaries[form] = parts
        self.assertEqual(len(boundaries), 100)
        marked_parts = {}
        for form, parts in boundaries.items():
            key = "@" + form + "@"
            # The local dictionary permits independent arogant. Keep it.
            if form.startswith("arogantaĵ"):
                inflected[key] = "傲ᴬᴺ物" + form[len("arogantaĵ"):]
                marked_parts[key] = ["arogant", "aĵ"]
            else:
                inflected[key] = inflected[form]
                marked_parts[key] = parts
        inflected.update({"@arogant@@aĵ@on": "傲ᴬᴺ物on", "@on@": "分",
                          "@aseptik@on": "aseptikon", "@barok@ojn": "barokojn",
                          "@tibetolog@oj": "tibeto学家oj"})
        inflected.update({"%selekton%": "selekton", "TELEFONINTOJN": "远声ᶠᴼ过OJN",
                          "Sinprezentojn": "己n呈ojn", "krokodilo": "鳄o"})
        # A local reading in the same input can trigger an automatic
        # second pass. It must not redefine ordinary trans + port + ad.
        lines.extend(["test-%selekton%", "https://example.org/test-selekton"])
        tails = ("selekton", "senhavon", "maldikuleton", "transportadon")
        for word in tails:
            inflected["test-" + word] = "测ᵀ-" + inflected[word]
            boundaries["test-" + word] = ["test"] + boundaries[word]
        inflected.update({"Transportadon": "越运行on", "TRANSPORTADON": "越运行ON"})
        # An entire local word may be a noun with an accusative ending.
        # Internal @ cuts, % protection and the surrounding text stay separate.
        for word in tails:
            inflected["@" + word + "@"] = inflected[word]
            inflected["%" + word + "%"] = word
        inflected["@trans@@port@@ad@on"] = inflected["transportadon"]
        inflected["@mal@@dik@@ul@@et@on"] = inflected["maldikuleton"]
        inflected["@TRANSPORTADON@"] = "越运行ON"
        for word in ("maldikuleton", "transportadon"):
            stem, han = word[:-2], inflected[word][:-2]
            for ending in ("", "o", "on", "oj", "ojn"):
                inflected["@" + stem + ending + "@"] = han + ending
                inflected["@" + stem + "@" + ending] = han + ending
            for left, pre, right, post in (
                ("-", "-", "", ""), ("--", "--", "", ""),
                ("provo-", "试o-", "-test", "-测ᵀ"), ("test-", "测ᵀ-", "-", "-"),
                ("xx_", "xx_", "", ""), ("*", "*", "-o", "-o"),
                ("test-", "测ᵀ-", "-al", "-向"), ("1-", "1-", "", ""),
                ("test-", "测ᵀ-", "-ojn", "-ojn"), ("test-", "测ᵀ-", "-kaj", "-和ᴷ"),
                ("test--", "测ᵀ--", "", ""), ("test_", "测ᵀ_", "", ""),
            ):
                inflected[left + word + right] = pre + inflected[word] + post
        # Resolve ambiguous atoms only inside the reviewed nouns. Keep the
        # selected independent arogant alternative and fraction marker.
        for ending in ("on", "oj", "ojn"):
            inflected["@arogant@@aĵ@" + ending] = "傲ᴬᴺ物" + ending
            inflected["@radio@@eter@" + ending] = "radioeter" + ending
            inflected["@singapur@@an@" + ending] = "singapur员" + ending
        inflected.update({
            "@el@@japan@@ig@@ad@on": "出japan使行on", "@etno@@log@ojn": "族ᴱo学家ojn",
            "@sin@@mort@@ig@ojn": "己n死使ojn", "@sin@@prezent@ojn": "己n呈ojn",
            "@sin@": "怀", "@trans@@port@@ad@@on@": "越运行分",
            "@testo kaj transportadon@": "测ᵀo 和ᴷ 越运行on",
            "@testo kaj %transportadon%@": "测ᵀo 和ᴷ transportadon",
        })
        for marker in ("@transport@@ad@on", "@transport@adon", "@trans@@port@adon",
                       "@transportado@n", "@transport@@adon@", "@trans@@port@@adon@"):
            inflected[marker] = "越运行on"
        inflected.update({
            "Mi vidis transportadon.": "我 见is 越运行on.",
            "@Mi vidis transportadon.@": "我 见is 越运行on.",
            "@Mi vidus transportadon.@": "我 见us 越运行on.",
            "@antaŭ-vidus@": "前-见us", "@revidis@": "再见is",
            "@revid@us": "再见us", "@antaŭ-vid@is": "前-见is",
            "@re@@vidis@": "再见is", "%revidis%": "revidis",
            "@rizon@": "米ᴿon", "@belan@": "美an", "@falintan@": "落过an",
            "@malfermita@": "反闭受a", "@venu@": "来u", "@ŝin@": "她n",
            "@ridemaj@": "笑倾aj", "@pacigas@": "和使as", "@manon@": "手on",
            "@malbelan@": "反美an", "@plian@": "更an",
            "tion": "那on", "tionon": "tionon", "83@Tion@": "83那on",
            "@tion@@o@": "tiono", "@naftil@@o@": "原油基ᴵo",
            "naftan": "原油an", "naftaj": "原油aj", "naftajn": "原油ajn",
            "naften": "naften", "naftena": "naftena", "naftenan": "naftenan",
            "naftenaj": "naftenaj", "naftenajn": "naftenajn", "naftene": "naftene",
            "naftenen": "naftenen", "Naftaliojn": "Naftaliojn",
            "nafto": "原油o", "@nafton@": "原油on", "@naft@o": "原油o",
            "naftilo": "原油基ᴵo", "naftolo": "原油olo", "@naftol@o": "原油olo",
            "@naftolo@": "原油olo", "@naftolon@": "原油olon",
            "@naftol@@o@": "原油olo", "@naft@@ol@o": "原油比o",
            "@naftaleno@": "naftaleno", "@naftalen@on": "naftalenon",
            "@Naftalio@": "Naftalio", "@naftalino@": "naftalino", "@nafteno@": "nafteno", "@naften@": "naften", "@naft@en": "原油en",
            "@NAFTALENOJN@": "NAFTALENOJN", "@Mi vidis naftolon.@": "我 见is 原油olon.",
            "naftata acido": "原油盐ᴬa 酸o", "@naftata acido@": "原油盐ᴬa 酸o",
            "@naftata@ acido": "原油盐ᴬa 酸o",
            "%naftolo%": "naftolo", "%naftaleno%": "naftaleno",
            "@tion@": "那on", "@tio@n": "那on", "@TION@": "那ON",
            "@tion@o": "tiono", "@tiono@": "tiono", "@tionon@": "tionon",
            "@Tion@ojn": "Tionojn", "@TIONOJN@": "TIONOJN",
            "@tion@ kaj @tion@o": "那on 和ᴷ tiono",
            "@Mi vidis tion.@": "我 见is 那on.",
            "@Mi vidis tionon.@": "我 见is tionon.",
            "@naftilo@": "原油基ᴵo", "@naftil@o": "原油基ᴵo",
            "@Naftilon@": "原油基ᴵon", "@NAFTILOJN@": "原油基ᴵOJN",
            "@Mi vidis naftilon.@": "我 见is 原油基ᴵon.",
            "@naft@@il@o": "原油具o", "%naftilo%": "naftilo", "%tion%": "tion",
            "@vidis@": "见is", "@VIDIS@": "见IS", "@Vidus@": "见us",
            "@vid@is": "见is", "@vid@@is@": "见is", "@vi@@dis@": "你散",
            "%vidis%": "vidis", "%Mi vidis transportadon.%": "Mi vidis transportadon.",
        })
        # Local spans use the existing longer-root-first list even in a
        # sentence. Narrower boundaries let the user select shorter roots.
        inflected.update({
            "@Mi amas vin.@": "我 堆 酒.",
            "@Mi amas vin.@ @vin@ @amas@": "我 堆 酒. 酒 堆",
            "Mi @am@as @vi@n.": "我 爱as 你n.",
            "Mi @am@as vin.": "我 爱as 你n.",
            "Mi @amas@ vin.": "我 堆 你n.",
            "@patrineto@": "父ᴾᴵ清ᴺo", "@patr@@in@@et@o": "父女小o",
            "@piediris@": "足虹膜", "@pied@@ir@is": "足往is",
            "@traf@i": "击i", "@re@@viv@@ig@i": "再活使i",
            "@fin@@iĝ@is": "终成is", "@misi@on": "使ᴹon",
            "@mision@": "使ᴹ分", "@misi@@on@": "使ᴹ分",
            "@bazan@": "基员", "@baz@@an@": "基员",
            "%patrineto%": "patrineto", "%Mi amas vin.%": "Mi amas vin.",
        })
        lines.extend(["sia @sia@ sia", "faligis @faligis@ faligis"])
        lines.extend(inflected)
        lines.extend(checked)
        text = "\n".join(lines)
        outputs = {}
        for mode, fmt in (("ruby", "HTML格式_Ruby文字_大小调整"),
                          ("kanji", "HTML格式_Ruby文字_大小调整_汉字替换"),
                          ("pure", "替换后文字列のみ(仅)保留(简单替换)")):
            rules, atoms, short = ed.load_lists(DATA, mode, "current")
            def convert(g, capture=False):
                return app.orchestrate_comprehensive_esperanto_text_replacement(
                    text, skip, atoms, local, g, short, fmt,
                    reviewed_local_decompositions=True, assignment_edition="current",
                    capture_autofix=capture)
            first, scan = convert(rules, True)
            automatic = ov.auto_overlay_entries(scan, str(DATA), "kanji" if mode == "pure" else mode, "current")
            result = convert(ov.merge_overlay(rules, automatic)) if automatic else first
            outputs[mode] = dict(zip(lines, result.replace("<br>", "").splitlines(), strict=True))
            ed._load_lists_cached.clear()
            del rules, atoms, short
        gloss = outputs["ruby"]
        self.assertEqual([m[1] for m in TAG.finditer(gloss["@tion@ kaj @tion@o"])],
                         ["tio", "kaj", "tion"])
        self.assertIn("それ", gloss["@tion@"])
        for key in ("@tion@o", "@tiono@", "@tionon@"):
            self.assertIn("チオン", gloss[key])
            self.assertEqual([m[1] for m in TAG.finditer(gloss[key])], ["tion"])
        for key in ("nafto", "@naft@o"):
            self.assertIn("原油・ナフタレンの略", gloss[key])
        self.assertEqual([m[2] for m in TAG.finditer(outputs["kanji"]["naftilo"])], ["naft", "il"])
        self.assertIn("ナフタレン", gloss["@naftaleno@"])
        self.assertIn("ナフトール", gloss["@naftolo@"])
        self.assertNotIn("受動", gloss["naftata acido"])
        for key in ("@naftilo@", "@naftil@o", "@Naftilon@"):
            self.assertIn("ナフチル", gloss[key])
            self.assertEqual([m[1].lower() for m in TAG.finditer(gloss[key])], ["naftil"])
        for end in ("is", "us"):
            key = "@Mi vid" + end + " transportadon.@"
            self.assertEqual([m[1] for m in TAG.finditer(gloss[key])],
                             ["Mi", "vid", end, "trans", "port", "ad"])
            self.assertIn("見る", gloss[key])
        self.assertEqual([m[1] for m in TAG.finditer(gloss["@vi@@dis@"])], ["vi", "dis"])
        self.assertNotIn("<ruby>", gloss["%vidis%"])

        self.assertIn("学者", gloss["@etno@@log@ojn"])
        for key in ("@transport@@ad@on", "@testo kaj transportadon@", "@transport@adon"):
            self.assertEqual([m[1] for m in TAG.finditer(gloss[key])][-3:], ["trans", "port", "ad"])
            self.assertTrue(gloss[key].endswith("on"))

        for exp, word, sent in zip(EXPECTED, words, lines[:len(words)], strict=True):
            raw = re.sub("<[^>]+>", "", TAG.sub(lambda t: "|" + t[1] + "|", gloss[sent]))
            actual = raw.replace("&nbsp;", " ").replace("||", "|").strip("|")
            self.assertIn("|" + exp.replace("/", "|") + "|", "|" + re.sub("[ -]", "|", actual).replace("||", "|") + "|", word)
        self.assertIn("絵文字", gloss["emoĝion2."])
        self.assertIn("愛する", gloss["Mi amas vin."])
        for line, parts in (("@Mi amas vin.@", ["Mi", "amas", "vin"]),
                            ("Mi @am@as @vi@n.", ["Mi", "am", "vi"]),
                            ("@patrineto@", ["patri", "net"]),
                            ("@piediris@", ["pied", "iris"])):
            self.assertEqual([m[1] for m in TAG.finditer(gloss[line])], parts, line)
        self.assertIn("愛する", gloss["Mi @am@as @vi@n."])
        self.assertIn("ぶどう酒", gloss["@Mi amas vin.@"])
        # A bare initial inside @...@ is intentional. Never let it
        # trigger replacement of the other two words by an automatic rule.
        self.assertEqual([m[1] for m in TAG.finditer(gloss["sia @sia@ sia"])],
                         ["si", "ia", "si"])
        marked = outputs["kanji"]["faligis @faligis@ faligis"]
        self.assertEqual([m[2] for m in TAG.finditer(marked) if m[2] == "fal"], ["fal", "fal"])
        self.assertNotIn("ぶどう酒", gloss["Mi amas vin."])
        mixed = gloss["butana acido kaj butana kulturo."]
        self.assertLess(mixed.index("ブタン"), mixed.index("ブータン"))
        self.assertIn("ブータン", gloss["butananoj"])
        self.assertIn("文化", gloss["plurkulturismo"])
        self.assertIn("ナイジェリア", gloss["Niĝerio"])
        self.assertIn("学者", gloss["Gemologoj"])
        self.assertIn("満洲国", gloss["Manĉoŭkuo"])
        self.assertIn("チャンネル", gloss["jutubkanaloj"])
        pure = outputs["pure"]
        self.assertEqual(pure["Mi amas vin."], "我 爱as 你n.")
        for form, expected in {**checked, **inflected}.items():
            self.assertEqual(pure[form], expected, form)
        for word, parts in {"atributon": ["atribut"], "kleron": ["kler"],
                            "geologiojn": ["geo", "logi"], "insularojn": ["insul", "ar"],
                            "devenojn": ["deven"], "psikanaliziston": ["psikanalizist"],
                            "pedagogion": ["pedagogi"], "realigilon": ["real", "ig", "il"],
                            "planŝanĝadon": ["plan", "ŝanĝ", "ad"]}.items():
            self.assertEqual([m[1] for m in TAG.finditer(gloss[word])], parts, word)
        for word, parts in {"nitraton": ["nitr", "at"], "meningiton": ["mening", "it"],
                            "etulinon": ["et", "ul", "in"], "spiciston": ["spic", "ist"],
                            "klasano": ["klas", "an"], "opozicion": ["opozici"],
                            "teatraĵeton": ["teatr", "aĵ", "et"]}.items():
            self.assertEqual([m[1] for m in TAG.finditer(gloss[word])], parts, word)
        self.assertIn(">sam<rt", gloss["sam-klasanoj"])
        self.assertIn("髄膜炎", gloss["@meningit@on"])
        self.assertIn("硝酸塩", gloss["@nitrat@ojn"])
        self.assertNotIn("分数", gloss["spiciston"])
        for key, parts in marked_parts.items():
            self.assertEqual([m[1] for m in TAG.finditer(gloss[key])], parts, key)
        for key, term in (("@granddukujon@", "国"), ("@aseptik@on", "無菌"),
                          ("@krokodiladon@", "他言語"), ("@urologiojn@", "尿"),
                          ("@etnologojn@", "学者"), ("@tibetolog@oj", "チベット学者")):
            self.assertIn(term, gloss[key])
        for form, parts in boundaries.items():
            self.assertEqual([m[1] for m in TAG.finditer(gloss[form])], parts, form)
        for form in ("selekton", "senhavon"):
            self.assertNotIn("分数", gloss[form])
        for word in ("Transportadon", "TRANSPORTADON"):
            self.assertEqual([m[1].lower() for m in TAG.finditer(gloss[word])],
                             ["trans", "port", "ad"])
        for word in tails:
            form = "test-" + word
            self.assertEqual([m[2] for m in TAG.finditer(outputs["kanji"][form])],
                             boundaries[form])
            self.assertTrue(gloss[form].endswith("on"))
        self.assertTrue(pure["test-%selekton%"].endswith("-selekton"))
        self.assertEqual(pure["https://example.org/test-selekton"],
                         "https://example.org/test-selekton")
        for word in tails:
            key = "@" + word + "@"
            self.assertEqual([m[1] for m in TAG.finditer(gloss[key])], boundaries[word])
            self.assertEqual([m[2] for m in TAG.finditer(outputs["kanji"][key])], boundaries[word])
            self.assertTrue(gloss[key].endswith("on"))
            self.assertNotIn("<ruby>", gloss["%" + word + "%"])
        self.assertIn("学者", gloss["etnologojn"])
        self.assertIn("ワニ", gloss["krokodilo"])
        self.assertIn("他言語", gloss["krokodiladon"])
        self.assertIn("満州", gloss["manĉura"])
        self.assertIn("正男", gloss["Masao"])
        for word in ("Spotify", "Harvard", "Hiroko", "https://example.org/lingvo",
                     "https://example.org/@kaj@/cx/%20?q=lando"):
            self.assertEqual(pure[word], word)
            self.assertNotIn("<ruby>", gloss[word])
        for word, expected in (("sene", "无e"), ("@sen@e", "无e"), ("%sene%", "sene"),
                               ("nenie", "无e"), ("intermonda", "间界ᴹa"), ("Unia", "联a"),
                               ("Filozofion", "哲ᶠᴵon"), ("Emociego", "情ᴱ巨o"),
                               ("Landaron", "国群on"), ("Opoziciaj", "对ᴼaj"),
                               ("Ekrankapto", "屏捕o")):
            self.assertEqual(pure[word], expected)
        self.assertIn(">sen</rt>", outputs["kanji"]["sene"])
        self.assertIn(">nenie</rt>", outputs["kanji"]["nenie"])
        for sent, expected in (("teamanojn", "队员ojn"), ("tradukteamanojn", "译队员ojn"),
                               ("@team@@an@ojn", "队员ojn"), ("%teamanojn%", "teamanojn"),
                               ("Green", "Green"), ("Pegasus", "Pegasus"), ("butananoj", "butan员oj"),
                               ("butana", "丁ana"), ("Butano", "Butano"), ("rinoangulo", "鼻ᴿo角o")):
            self.assertEqual(pure[sent], expected)
        for sent in lines:
            visible = TAG.sub(lambda t: t[1], outputs["kanji"][sent]).replace("&nbsp;", " ")
            self.assertEqual(visible, pure[sent], sent)


if __name__ == "__main__":
    unittest.main()

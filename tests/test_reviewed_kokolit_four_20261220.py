"""Four approved roots, climate verbs and the annotated homographs."""
import gc
import importlib.util
import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
PURE = "替换后文字列のみ(仅)保留(简单替换)"
RUBY = "HTML格式_Ruby文字_大小调整"
TAG = re.compile(r"<ruby>(.*?)<rt[^>]*>.*?</rt></ruby>")
APPROVED = {'kokolit': '粒石ᴸᵀ', 'anakardi': '腰果ᴬᴺ', 'baŭhini': '豆ᴮ', 'der': '豆ᴰᴿ'}


def run(app, inputs, mode):
    spec = importlib.util.spec_from_file_location(
        "reviewed_forms", app / "esp_text_replacement_module.py")
    rt = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(rt)
    path = "置換リスト_漢字.json" if mode == PURE else "置換リスト_ルビ.json"
    data = json.loads((app / "app_data" / path).read_bytes())

    def section(name):
        rows, = (v for k, v in data.items() if name in k)
        if mode == PURE:
            for row in rows:
                row[1] = TAG.sub(r"\1", row[1])
        return rows

    result = rt.orchestrate_comprehensive_esperanto_text_replacement(
        "\n".join(inputs), [], section("localized_string"), [], section("final_list"),
        section("for_2char"), mode, reviewed_local_decompositions=True,
        assignment_edition="current")
    del data
    gc.collect()
    return dict(zip(inputs, result.replace("<br>", "").strip().splitlines(), strict=True))


class KokolitFour(unittest.TestCase):
    def test_approved_forms(self):
        cases = {
            "kuriterapio": "kuri疗o", "@kuriterapi@o": "kuri疗o",
            "@kuriterapia@": "kuri疗a", "kuriterapia": "kuri疗a",
            "centrigita klimatizo": "央使受a 调ᴷo",
            "malklimatizi": "反调ᴷi", "malaklimatizi": "反气候化i",
            "trapo": "菱ᵀo", "@trap@o": "菱ᵀo",
            "trapano": "trap员o", "@trapano@": "trap员o",
            "baŝoo": "蕉ᴮˢ̂o", "@Baŝo@o": "蕉ᴮˢ̂o",
            "@anakardi@acoj": "腰果ᴬᴺ科ᴬoj", "@kokolit@uloj": "粒石ᴸᵀ者oj",
            "%anakardio%": "anakardio", "%klimatizi%": "klimatizi",
        }
        for end in ("o", "on", "oj", "ojn"):
            for root, label in (("trap", "菱ᵀ"), ("baŝo", "蕉ᴮˢ̂"), ("trapan", "trap员")):
                for word in (root + end, f"@{root}@{end}", f"@{root}{end}@"):
                    cases[word] = label + end
            cases["baŝ" + end] = cases["@baŝ@" + end] = "baŝ" + end
            if end != "o":
                cases["@baŝ" + end + "@"] = "baŝ" + end
        cases.update({"@baŝo@": "蕉ᴮˢ̂", "@baŝo@n": "蕉ᴮˢ̂n", "@trap@ano": "trap员o",
                      "spamo": "废ˢo", "rombo": "菱o", "banano": "蕉o"})
        for root, expected in {"kopaiv": "脂ᴷⱽ", "kopaivarb": "脂ᴷⱽ树", "kopaivuj": "脂ᴷⱽ器",
                               "spam": "废ˢ", "spamist": "废ˢ家"}.items():
            for end in ("o", "oj", "on", "ojn"):
                for form in (root + end, f"@{root}@{end}", f"@{root}{end}@"):
                    cases[form] = expected + end
        cases.update({"@iz@": "化", "@kopaiv@ujo": "脂ᴷⱽ器o",
                      "@kopaiv@@uj@o": "脂ᴷⱽ器o", "@spam@@ist@o": "废ˢ家o",
                      "%kopaivo%": "kopaivo", "%spamo%": "spamo"})
        # The new letters reuse the original root boundary, including @...on@.
        pod_optics = {'pterokarp': '翅果', 'dipterokarp': '二ᴰᴵ翅果', 'tragant': '胶ᵀ', 'monokl': '单镜', 'binokl': '二ᴮ镜', 'kopaifer': '豆ᴷᴾ', 'karagan': '豆ᴷᴳ', 'himene': '豆ᴴᴹ', 'sparti': '木ˢᴬ', 'cercid': '木ᶜᴿ', 'delonik': '豆ᴰᴸ', 'eritren': '豆ᴱ', 'kolute': '木ᴷᴼ', 'sofor': '豆ˢᶠ'}
        for root, expected in {**pod_optics, "dipterokarpac": "二ᴰᴵ翅果科ᴬ"}.items():
            for end in ("o", "oj", "on", "ojn"):
                for form in (root + end, f"@{root}@{end}", f"@{root}{end}@"):
                    cases[form] = expected + end
        cases.update({"@dipterokarp@acoj": "二ᴰᴵ翅果科ᴬoj", "traganta gumo": "胶ᵀa 胶ᴳᴹo",
                      "simpatia": "共ˢ情a", "robinio": "豆ᴿo", "sarako": "豆ˢᴿo",
                      "%traganto%": "traganto"})
        cases.update({"simpatie via": "共ˢ情e 你a", "@simpati@@on@": "共ˢ情分",
                      "%simpatio%": "simpatio"})
        seeds_and_owls = {
            "koturn": "野鸡ᴷ", "pronom": "代名", "unison": "同声", "cinamom": "桂ᶜ",
            "agrikultur": "农耕", "agrikulturist": "农耕家", "anagir": "豆ᴬᴳ",
            "sarak": "豆ˢᴿ", "robini": "豆ᴿ", "sparti": "木ˢᴬ", "cercid": "木ᶜᴿ",
            "kolute": "木ᴷᴼ", "strig": "枭", "otus": "枭ᴼ", "nikte": "枭ᴺᴷ", "noktu": "枭ᴺ",
            "striged": "枭科ᴱ", "strigoform": "枭o形", "neĝostrig": "雪o枭",
            "orelstrig": "耳枭", "turstrig": "塔枭", "tufostrig": "丛o枭",
        }
        cases.update({
            "otus": "待us", "@otus@": "枭ᴼ", "noktu": "夜u", "@noktu@": "枭ᴺ",
            "@strig@edoj": "枭科ᴱoj", "@strig@oformaj": "枭o形aj", "@negxostrigon@": "雪o枭on",
            "@neĝ@o@strig@o": "雪o枭o", "@koturn@@on@": "野鸡ᴷ分", "%nikteo%": "nikteo",
            "niktereŭto": "犬ᴺo", "nokturno": "夜曲o", "striglo": "刷ˢo",
            "persona pronomo": "人ᴾa 代名o", "@pro@@nom@o": "因ᴾ名o", "agrokulturo": "农o耕o",
            "agrikultura ekonomio": "农耕a 经济o", "@agrikultur@isto": "农耕家o",
            "cinamo": "桂o", "laŭro": "桂ᴸo", "kamforo": "樟o", "homofono": "同ᴴ声ᶠᴼo",
        })
        cases.update({"@formi@o": "草ᶠᴿo", "@formi@@at@o": "草ᶠᴿ被o",
                      "@form@i@il@o": "形i具o", "@formi@@il@o": "草ᶠᴿ具o",
                      "%formiilo%": "formiilo", "@auxstralopiteko@": "南猿o",
                      "tonka fabo": "豆ᵀᴺa 豆o"})
        # The learner's connecting vowel stays visible in unmarked input.
        for root, plain, marked in (("formiat", "蚁i盐ᴬ", "蚁盐ᴬ"),
                                     ("formiil", "蚁i基ᴵ", "蚁基ᴵ"),
                                     ("elektrodinamism", "电o力ᴰᴵ主义", "电力ᴰᴵ主义")):
            for ending in ("o", "on", "oj", "ojn", "a", "an", "aj", "ajn"):
                cases[root + ending] = plain + ending
                cases[f"@{root}@{ending}"] = cases[f"@{root}{ending}@"] = marked + ending
        plants_and_compounds = {
            "tonk": "豆ᵀᴺ", "heve": "胶ᴴ", "aŭstralopitek": "南猿",
            "neologism": "新ᴺᴱ话ᴸ主义", "neologismem": "新ᴺᴱ话ᴸ主义倾",
            "neologismemul": "新ᴺᴱ话ᴸ主义倾者", "sfinglipid": "蛾ˢ脂ᴸᴾ",
            "sfingolipid": "蛾ˢo脂ᴸᴾ",
        }
        condors = {"kondor": "秃鹰ᴷᴺ", "katart": "秃鹰ᴷ", "katarted": "秃鹰ᴷ科ᴱ"}
        cases.update({
            "@katart@edoj": "秃鹰ᴷ科ᴱoj", "@katart@@ed@ojn": "秃鹰ᴷ科ᴱojn",
            "@Katartedoj@": "秃鹰ᴷ科ᴱoj", "@KONDORON@": "秃鹰ᴷᴺON",
            "@kat@@art@o": "猫艺o", "@kondor@@on@": "秃鹰ᴷᴺ分",
            "%katartedoj%": "katartedoj", "%kondoro%": "kondoro",
            "vulturo": "秃鹰o", "@vultur@o": "秃鹰o",
            "lentisko": "木ᴸˢo", "@lentisk@o": "木ᴸˢo",
        })
        new_roots = {"birg": "蟹ᴮ", "raflezi": "花ᴿ", "kamemor": "果ᴷᴹ",
                     "simfalang": "猿ˢᶠ", "gibon": "猿ᴳ"}
        cases.update({"@birg@@on@": "蟹ᴮ分", "@Raflezion@": "花ᴿon",
                      "@SIMFALANGON@": "猿ˢᶠON", "%gibono%": "gibono",
                      "%kamemorojn%": "kamemorojn"})
        for stem, label in {**APPROVED, **plants_and_compounds, **seeds_and_owls, **condors, **new_roots, "simpati": "共ˢ情", "malsimpati": "反共ˢ情",
                            "simpatiant": "共ˢ情在", "malsimpatiant": "反共ˢ情在", "kokolitul": "粒石ᴸᵀ者",
                            "anakardiac": "腰果ᴬᴺ科ᴬ"}.items():
            for end in ("o", "on", "oj", "ojn", "a", "aj", "an", "ajn", "e", "en"):
                for form in (stem + end, f"@{stem}@{end}", f"@{stem}{end}@"):
                    cases[form] = label + end
        for end, output in [("i", "i"), ("is", "is"), ("ado", "行o"), ("ita", "受a"),
                            ("ilo", "具o"), ("ilojn", "具ojn"), ("iĝi", "成i")]:
            for stem, label in [("klimatiz", "调ᴷ"), ("aklimatiz", "气候化")]:
                for form in (stem + end, f"@{stem}@{end}", f"@{stem}{end}@"):
                    cases[form] = ("a" if form.startswith("a") else "") + label + output
        for lang in ("JA", "ZH", "KO"):
            app = ROOT / ("Esperanto-Kanji-Ruby-" + lang)
            result = run(app, cases, PURE)
            for word, expect in cases.items():
                self.assertEqual(result[word], expect, (lang, word))

    def test_language_and_boundaries(self):
        spec = ROOT / "_analysis_20260625" / "reviewed_kokolit_four_20261220.json"
        for lang, notes in json.loads(spec.read_bytes())["glosses"].items():
            resin, spam, worker, container, iz = {
                "JA": ("コパイバ", "スパム", "従事者", "入れ物", "化"),
                "ZH": ("古巴香胶", "垃圾邮件", "从事者", "容器", "化"),
                "KO": ("코파이바", "스팸", "종사자", "그릇", "화"),
            }[lang]
            words = {"@spamon@": [spam], "spamistojn": [spam, worker],
                     "@kopaivujon@": [resin, container], "@kopaiv@ujo": [resin, container],
                     "@iz@": [iz]}
            for root in ("kokolit", "anakardi", "trap", "Trap", "baŝo", "Baŝo"):
                for end in ("o", "on", "oj", "ojn"):
                    for word in (root + end, f"@{root}@{end}", f"@{root}{end}@"):
                        words[word] = [notes[root]]
            for stem, key, tails in [
                    ("klimatiz", "klimat/iz", ("i", "is", "ilo", "ita", "iĝi")),
                    ("aklimatiz", "a/klimat/iz", ("i", "is", "ado", "ita", "iĝi")),
                    ("kuriterapi", "kuri/terapi", ("o", "a", "on", "ojn"))]:
                for end in tails:
                    for word in (stem + end, f"@{stem}@{end}", f"@{stem}{end}@"):
                        words[word] = notes[key]
            for word in ("trapano", "@trapano@", "@trap@ano"):
                words[word] = [notes["Trap"]]
            anti = {"JA": "正反対", "ZH": "反", "KO": "반대"}[lang]
            empathy, active, fraction = {
                "JA": ("共感", "能動;継続", "分数"),
                "ZH": ("共鸣", "现分词", "分之一"),
                "KO": ("공감", "~는 중인", "분수"),
            }[lang]
            owl, quail, snow, family, otus = {
                "JA": ("[鳥]フクロウ", "[鳥]ウズラ", "[気]雪", "科", "ミミズク"),
                "ZH": ("猫头鹰", "鹌鹑", "雪", "科", "角鸮"),
                "KO": ("올빼미", "메추라기", "눈", "과", "소쩍새"),
            }[lang]
            words.update({
                "@strigedoj@": [owl, family], "@strig@edoj": [owl, family],
                "@neĝostrigon@": [snow, owl], "@koturnon@": [quail],
                "@otuso@": [otus], "@otusan@": [otus], "@koturn@@on@": [quail, fraction],
            })
            salt, group, dynamics, plant, tool, user, lipid = {
                "JA": (("ギ酸", "塩"), ("ホルミル", "基"), ("電気", "力学"),
                       "マオラン属", "道具", ["[文]新語", "傾向", "人"], ["スフィンゴ", "脂質"]),
                "ZH": (("甲酸", "盐"), ("甲酰", "基"), ("电", "动力学"),
                       "新西兰麻属", "工具", ["新词", "倾向", "人"], ["鞘氨醇", "脂质"]),
                "KO": (("개미산", "염"), ("포르밀", "기"), ("전기", "역학"),
                       "뉴질랜드삼속", "도구", ["신조어", "경향", "사람"], ["스핑고", "지질"]),
            }[lang]
            for stem, pieces in (("formiat", salt), ("formiil", group), ("elektrodinamism", dynamics)):
                note = "".join(pieces)
                if lang == "JA" and stem == "elektrodinamism":
                    note = "動電現象・" + note
                words[stem + "o"] = list(pieces)
                words[f"@{stem}@o"] = words[f"@{stem}on@"] = [note]
            words.update({"@formi@o": [plant], "@formi@@il@o": [plant, tool],
                          "@neologismemulo@": user, "@sfingolipido@": lipid})
            # Preserve the existing local glosses and the family suffix ed.
            condor, cathartes = {
                "JA": ("[鳥]コンドル", "コンドルモドキ属"),
                "ZH": ("兀鹫", "美洲鹫属"),
                "KO": ("콘도르", "대머리수리속"),
            }[lang]
            words.update({"@kondoron@": [condor], "@katartan@": [cathartes],
                          "@katartedoj@": [cathartes, family], "@katart@edoj": [cathartes, family],
                          "@katart@@ed@ojn": [cathartes, family], "@kondor@@on@": [condor, fraction]})
            glosses = {
                "JA": ("ヤシガニ", "ラフレシア属", "ホロムイイチゴ", "フクロテナガザル", "テナガザル"),
                "ZH": ("椰子蟹", "大王花属", "云莓", "合趾猿", "长臂猿"),
                "KO": ("야자집게", "라플레시아속", "클라우드베리", "시아망", "긴팔원숭이"),
            }[lang]
            for stem, gloss in zip(("birg", "raflezi", "kamemor", "simfalang", "gibon"), glosses):
                words[f"@{stem}on@"] = [gloss]
                words[f"@{stem}@@on@"] = [gloss, fraction]
            words["@simpati@@on@"] = [empathy, fraction]
            for end in ("on", "an"):
                words[f"@simpati{end}@"] = [empathy]
                words[f"@malsimpati{end}@"] = [anti, empathy]
                words[f"@simpatiant{end}@"] = [empathy, active]
                words[f"@malsimpatiant{end}@"] = [anti, empathy, active]
            words["malklimatizi"] = [anti, *notes["klimat/iz"]]
            words["malaklimatizi"] = [anti, *notes["a/klimat/iz"]]
            app = ROOT / ("Esperanto-Kanji-Ruby-" + lang)
            tarp = {"JA": "防水シート", "ZH": "防水布", "KO": "방수포"}[lang]
            for root in ("baŝ", "Baŝ", "BAŜ"):
                for end in ("on", "oj", "ojn"):
                    suffix = end.upper() if root.isupper() else end
                    words[f"@{root}{suffix}@"] = [tarp]
            for word, html in run(app, words, RUBY).items():
                self.assertEqual(TAG.sub(r"\1", html), word.replace("@", ""), (lang, word))
                labels = re.findall(r"<rt[^>]*>(.*?)</rt>", html)
                self.assertEqual(labels[:len(words[word])], words[word], (lang, word))


if __name__ == "__main__":
    unittest.main()

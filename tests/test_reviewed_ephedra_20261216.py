"""Explicit icons and the independent and decomposed readings of ephedrine."""
import gc
import importlib.util
import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
PURE = "替换后文字列のみ(仅)保留(简单替换)"
RUBY = re.compile(r"<ruby>(.*?)<rt[^>]*>.*?</rt></ruby>")


class ReviewedReadings(unittest.TestCase):
    def test_all_languages(self):
        cases = {
            "efedro": "麻黄o", "efedrino": "麻黄碱ᴵo", "pseŭdoefedrino": "伪ᴾ麻黄碱ᴵo",
            "@efedr@o": "麻黄o", "@efedrin@o": "麻黄碱o", "@efedr@ino": "麻黄碱ᴵo",
            "@efedr@@in@o": "麻黄碱ᴵo", "efedr@in@o": "麻黄碱ᴵo",
            "@pseŭdo@@efedr@@in@ojn": "伪ᴾ麻黄碱ᴵojn", "pseŭdo@efedr@ino": "伪ᴾ麻黄碱ᴵo",
            "@pseŭdo@efedrino": "伪ᴾ麻黄碱ᴵo", "@pseŭdo@@efedrin@o": "伪ᴾ麻黄碱o",
            "pseŭdo@efedrin@o": "伪ᴾ麻黄碱o", "@EFEDR@@IN@O": "麻黄碱ᴵO",
            "@in@o": "女o", "@efedr@ @in@o": "麻黄 女o", "@patr@@in@o": "父女o",
            "%@efedr@@in@o%": "@efedr@@in@o",
            "pteraspido": "翅甲o", "pteraspidmorfo": "翅甲形ᴹo", "pteraspidoformo": "翅甲o形o",
            "@pteraspid@o": "翅甲o", "@pteraspidmorf@o": "翅甲形ᴹo", "@pteraspid@@morf@o": "翅甲形ᴹo",
            "@ikon@o@grafi@o": "像ᴵo志ᴳo", "@ikon@o@logi@o": "像ᴵo学ᴸᴳo",
            "ikona": "像ᴵa", "Ikonaj": "像ᴵaj", "IKONAJN": "像ᴵAJN",
            "ikone": "像ᴵe", "ikonen": "像ᴵen", "ikon": "学ᴵon", "leksikono": "词典o",
            "ikono": "像ᴵo", "@ikon@o": "像ᴵo", "@IKON@OJ": "像ᴵOJ", "@ik@on": "学ᴵon",
            "komedio": "喜剧o", "tragedio": "悲剧o", "@komedi@o": "喜剧o", "@tragedi@o": "悲剧o",
            "grapfrukto": "柑ᴳo", "pampelmuso": "柑ᴾo", "@grapfrukt@o": "柑ᴳo", "@pampelmus@o": "柑ᴾo",
        }
        for suffix, value in (("grafi", "志ᴳ"), ("logi", "学ᴸᴳ"), ("klast", "屑"),
                              ("skop", "镜ˢᴷ"), ("staz", "滞ˢᶻ")):
            cases[f"ikono{suffix}o"] = "像ᴵo" + value + "o"
            cases[f"@ikono{suffix}@o"] = "像ᴵ" + value + "o"

        for lang in ("JA", "ZH", "KO"):
            with self.subTest(language=lang):
                app = ROOT / ("Esperanto-Kanji-Ruby-" + lang)
                spec = importlib.util.spec_from_file_location(
                    "reviewed_forms", app / "esp_text_replacement_module.py")
                rt = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(rt)
                data = json.loads((app / "app_data/置換リスト_漢字.json").read_bytes())

                def section(name):
                    rows, = (v for k, v in data.items() if name in k)
                    for row in rows:
                        row[1] = RUBY.sub(r"\1", row[1])
                    return rows

                result = rt.orchestrate_comprehensive_esperanto_text_replacement(
                    "\n".join(cases), [], section("localized_string"), [], section("final_list"),
                    section("for_2char"), PURE, reviewed_local_decompositions=True,
                    assignment_edition="current")
                for word, actual in zip(cases, result.strip().splitlines(), strict=True):
                    self.assertEqual(actual.strip(), cases[word], (lang, word))
                del data
                gc.collect()


if __name__ == "__main__":
    unittest.main()

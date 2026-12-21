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
""".split()
TAG = re.compile(r'<ruby[^>]*>(.*?)<rt[^>]*>(.*?)</rt></ruby>', re.S)


def load(filename):
    spec = importlib.util.spec_from_file_location("_kyoto_" + filename, APP / (filename + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class KyotoWords(unittest.TestCase):
    def test_boundaries(self):
        app = load("esp_text_replacement_module")
        expected = {w.replace("/", ""): w for w in EXPECTED}
        self.assertEqual(len(expected), 80)
        self.assertEqual({k: "/".join(filter(None, parts)) for k, parts in app._KYOTO_PARTS.items()}, expected)
        line = "mi amas vin amas-movado rubo rubo-reciklejo rin aŭskultas rin emoĝion2. xapo apog"
        matches, _ = app._kyoto_words(line, [], "")
        self.assertEqual([m[1] for m in matches], ["amas", "rubo", "rin", "emoĝion"])

    def test_bundled_modes(self):
        sys.path.insert(0, str(APP))
        self.addCleanup(sys.path.remove, str(APP))
        app = load("esp_text_replacement_module")
        ed = load("esp_assignment_edition")
        ov = load("esp_overlay_module")
        skip = app.import_placeholders(str(DATA / "placeholders_skip.txt"))
        local = app.import_placeholders(str(DATA / "placeholders_localcapture.txt"))
        words = [s.replace("/", "") for s in EXPECTED]
        lines = [{"rin": "aŭskultas rin", "amas": "amas-movado",
                  "rubo": "rubo-reciklejo"}.get(w, w) for w in words]
        lines += ["Mi amas vin.", "butana acido kaj butana kulturo.", "butananoj",
                  "butana", "Butano", "butono", "rinoangulo", "@team@@an@ojn",
                  "%teamanojn%", "Green", "Pegasus", "emoĝion2.", "sene", "@rin@"]
        text = "\n".join(lines)
        outputs = {}
        for mode, fmt in (("ruby", "HTML格式_Ruby文字_大小调整"),
                          ("kanji", "HTML格式_Ruby文字_大小调整_汉字替换"),
                          ("pure", "替换后文字列のみ(仅)保留(简单替换)")):
            rules, atoms, short = ed.load_lists(DATA, mode, "current")
            def convert(g):
                return app.orchestrate_comprehensive_esperanto_text_replacement(
                    text, skip, atoms, local, g, short, fmt,
                    reviewed_local_decompositions=True, assignment_edition="current")
            first = convert(rules)
            automatic = ov.auto_overlay_entries(first, str(DATA), "kanji" if mode == "pure" else mode, "current")
            result = convert(ov.merge_overlay(rules, automatic)) if automatic else first
            outputs[mode] = dict(zip(lines, result.replace("<br>", "").splitlines(), strict=True))
            ed._load_lists_cached.clear()
            del rules, atoms, short
        gloss = outputs["ruby"]
        for exp, word, sent in zip(EXPECTED, words, lines[:len(words)], strict=True):
            raw = re.sub("<[^>]+>", "", TAG.sub(lambda t: "|" + t[1] + "|", gloss[sent]))
            actual = raw.replace("&nbsp;", " ").replace("||", "|").strip("|")
            self.assertIn("|" + exp.replace("/", "|") + "|", "|" + re.sub("[ -]", "|", actual).replace("||", "|") + "|", word)
        self.assertIn("絵文字", gloss["emoĝion2."])
        self.assertIn("愛する", gloss["Mi amas vin."])
        mixed = gloss["butana acido kaj butana kulturo."]
        self.assertLess(mixed.index("ブタン"), mixed.index("ブータン"))
        self.assertIn("ブータン", gloss["butananoj"])
        self.assertIn("文化", gloss["plurkulturismo"])
        pure = outputs["pure"]
        for sent, expected in (("teamanojn", "队员ojn"), ("tradukteamanojn", "译队员ojn"),
                               ("@team@@an@ojn", "队员ojn"), ("%teamanojn%", "teamanojn"),
                               ("Green", "Green"), ("Pegasus", "Pegasus"), ("butananoj", "butan员oj"),
                               ("butana", "丁ana"), ("Butano", "Butano"), ("rinoangulo", "鼻ᴿo角o")):
            self.assertEqual(pure[sent], expected)
        for sent in lines:
            if sent == "sene":  # previous, explicitly retained pure-only behavior
                continue
            visible = TAG.sub(lambda t: t[1], outputs["kanji"][sent]).replace("&nbsp;", " ")
            self.assertEqual(visible, pure[sent], sent)


if __name__ == "__main__":
    unittest.main()

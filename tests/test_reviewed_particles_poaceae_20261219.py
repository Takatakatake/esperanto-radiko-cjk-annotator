"""Check the 27 assignments, particle subparts and the zein and idiom boundaries."""
import gc
import importlib.util
import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
PURE = "替换后文字列のみ(仅)保留(简单替换)"
RUBY = re.compile(r"<ruby>(.*?)<rt[^>]*>.*?</rt></ruby>")


class ParticlesAndPoaceae(unittest.TestCase):
    def test_readings_and_explicit_boundaries(self):
        cases = {
            "idioto": "愚ᴵo", "@idiot@@ism@o": "愚ᴵ主义o", "kutimlingvo": "习语o",
            "zeinojn": "禾ᶻinojn", "@ze@ino": "禾ᶻino", "@zein@o": "禾ᶻino",
            "@zeino@": "禾ᶻino", "@ze@@in@o": "禾ᶻ女o", "kazeino": "凝ino",
            "krekso": "秧鸡ᴷo", "aero": "气o", "loligo": "鱼ᴸᴸo",
            "@on@": "分", "@fon@@on@o": "底ᶠᴼ分o", "@mez@@on@o": "中分o",
            "@nukle@@on@o": "核ᴺ分o", "@neŭtr@@on@o": "中ᴺᴱ分o",
            "%idiotismo%": "idiotismo",
        }
        for root, label in (
                ("air", "禾ᴬᴿ"),
                ("amofil", "禾ᴬᴹ"),
                ("andropogon", "禾ᴬᴰ"),
                ("antoksant", "禾ᴬᴺ"),
                ("cinodont", "禾ᶜᴺ"),
                ("egilop", "禾ᴱ"),
                ("elitrigi", "禾ᴱᴸ"),
                ("falar", "禾ᶠᴬ"),
                ("falarid", "禾ᶠᴿ"),
                ("hordelim", "禾ᴴᴿ"),
                ("kalamagrostid", "禾ᴷ"),
                ("loli", "禾ᴸᴸ"),
                ("molini", "禾ᴹ"),
                ("sesleri", "禾ˢ"),
                ("bromus", "禾ᴮ"),
                ("daktilis", "禾ᴰᴷ"),
                ("festuk", "禾ᶠˢ"),
                ("fle", "禾ᶠ"),
                ("miskant", "禾ᴹᴷ"),
                ("misĥant", "禾ᴹˢ"),
                ("ze", "禾ᶻ"),
                ("fonon", "声ᶠᴼ子ᴼ"),
                ("idiotism", "习语"),
                ("krek", "鸭ᴷᴷ"),
                ("mezon", "中子ᴼ"),
                ("neŭtron", "中ᴺᴱ子ᴼ"),
                ("nukleon", "核ᴺ子ᴼ")):
            for ending in ("o", "oj", "on", "ojn"):
                for stem in (root, root.capitalize(), root.upper()):
                    suffix = ending.upper() if stem.isupper() else ending
                    for word in (stem + suffix, f"@{stem}@{suffix}", f"@{stem}{suffix}@"):
                        cases[word] = label + suffix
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

    def test_particle_annotations(self):
        endings = {"fonon": "o", "mezon": "o", "nukleon": "o", "neŭtron": "oj"}
        for lang in ("JA", "ZH", "KO"):
            with self.subTest(language=lang):
                app = ROOT / ("Esperanto-Kanji-Ruby-" + lang)
                spec = importlib.util.spec_from_file_location(
                    "particle_glosses", app / "esp_text_replacement_module.py")
                rt = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(rt)
                data = json.loads((app / "app_data/置換リスト_ルビ.json").read_bytes())
                rows, = (v for k, v in data.items() if "final_list" in k)
                nouns = {r + e for r, e in endings.items()}
                ordinary = [row for row in rows if row[0].strip() in nouns]
                del data, rows
                self.assertEqual(len(ordinary), 4)
                local = [[r, "custom", f"@{i+20000}@"] for i, r in enumerate(endings)]
                source = " ◆ ".join(f"@{r}@o ◆ @{r}o@" for r in endings)
                expected = []
                for stem, ending in endings.items():
                    noun, = [v.strip() for k, v, _ in ordinary if k.strip() == stem + ending]
                    self.assertTrue(noun.startswith(f"<ruby>{stem}<rt"))
                    expected.extend([noun[:-len(ending)] + "o"] * 2)

                def render(enabled=True, edition="current"):
                    result = rt.orchestrate_comprehensive_esperanto_text_replacement(
                        source, [], local, [], ordinary, [], "HTML格式_Ruby文字_大小调整",
                        reviewed_local_decompositions=enabled, assignment_edition=edition)
                    return result.replace("&nbsp;", " ").strip()

                self.assertEqual(render(), " ◆ ".join(expected))
                self.assertEqual(render(enabled=False), render(edition="legacy"))
                self.assertEqual(rt._current_particle_glosses(endings, []), {})


if __name__ == "__main__":
    unittest.main()

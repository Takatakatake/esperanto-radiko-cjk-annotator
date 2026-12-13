"""Keep later whole-root decisions compatible with the historical mirror migration."""
import unittest

import reviewed_mirror_identifiers as mirror
import reviewed_at_sync as local


class LaterMirrorDisplays(unittest.TestCase):
    def test_original_intermediate_and_current_values(self):
        decisions = {
            "anticiklon": ("抗旋", "抗ᴬ旋ᶜ", "抗ᴬ气旋"),
            "antipartikl": ("抗粒", "抗ᴬ粒ᴾ", "反ᴬ粒ᴾ"),
            "antikorpuskl": ("抗粒ᴬᴷ", "抗ᴬ粒ᴷ", "反ᴬ粒ᴷ"),
            "antineŭtrin": ("抗中微子", "抗ᴬ中微子", "反ᴬ中微子"),
            "antitez": ("抗题", "抗ᴬ题ᵀᶻ", "反ᴬ题ᵀᶻ"),
            "antipod": ("抗足", "抗ᴬ足ᴾᴼ", "反ᴬ足ᴾᴼ"),
            "antiproton": ("抗质子子", "抗ᴬ质子子ᴼ", "反ᴬ质子子ᴼ"),
            "paleontolog": ("古学家ᴾ", "古ᴾᴺ学家", "古ᴾ在ᴼ学家"),
            "paleontologi": ("古学ᴾ", "古ᴾᴺ学ᴸᴳ", "古ᴾ在ᴼ学ᴸᴳ"),
            "trilobit": ("三叶受", "三叶ᴸ受", "三叶ᴸ虫"),
            "antinomi": ("抗律", "抗ᴬ律ᴺ", "反ᴬ律ᴺ"),
            "antifraz": ("抗句", "抗ᴬ句", "反ᴬ句"),
            "biont": ("生将", "生ᴮᴵ将", "生ᴮᴵ在ᴼ"),
        }
        for root, (original, intermediate, current) in decisions.items():
            with self.subTest(root=root):
                self.assertEqual(mirror.approved_value(root, original), intermediate)
                self.assertEqual(mirror.approved_value(root, intermediate), intermediate)
                self.assertEqual(mirror.approved_value(root, current), current)
                self.assertTrue(mirror.is_current_reviewed_value(root.upper(), current))
                for foreign in ("?", *(d[-1] for other, d in decisions.items() if other != root)):
                    self.assertFalse(mirror.is_current_reviewed_value(root, foreign))
                    with self.assertRaises(ValueError):
                        mirror.approved_value(root, foreign)


    def test_mixed_script_local_display_after_case_expansion(self):
        def apply(reading, display):
            row = [reading, f"<ruby>{display}<rt>{reading}</rt></ruby>", "@1@"]
            payload = {"local": [row]}
            formatter = lambda spelling, kanji, _fmt, _widths: f"{kanji}({spelling})"
            return local.migrate_payload(payload, formatter, {})["local"][0][1]

        for reading, base in (("kuriterapi", "kuri疗"), ("Kuriterapi", "Kuri疗"),
                              ("KURITERAPI", "KURI疗"), ("KURITERAPI", "kuri疗")):
            with self.subTest(reading=reading, base=base):
                self.assertEqual(apply(reading, base), f"kuri疗({reading})")
        for reading, base in (("KURITERAPI", "KURI病"), ("kuriterapi", "KURI疗")):
            with self.assertRaises(ValueError):
                apply(reading, base)
        with self.assertRaises(ValueError):
            local.approved_value("kuriterapi", "KURI疗")


if __name__ == "__main__":
    unittest.main()


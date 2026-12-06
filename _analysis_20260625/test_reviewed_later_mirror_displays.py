"""Keep later whole-root decisions compatible with the historical mirror migration."""
import unittest

import reviewed_mirror_identifiers as mirror


class LaterMirrorDisplays(unittest.TestCase):
    def test_original_intermediate_and_current_values(self):
        decisions = {
            "anticiklon": ("抗旋", "抗ᴬ旋ᶜ", "抗ᴬ气旋"),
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


if __name__ == "__main__":
    unittest.main()


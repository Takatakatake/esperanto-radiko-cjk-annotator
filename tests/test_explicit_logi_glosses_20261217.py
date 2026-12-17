"""Current bundled annotations for two explicit roots reuse their ordinary glosses."""
import importlib.util
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
RUBY = 'HTML格式_Ruby文字_大小调整'
FORMS = ('antifon', 'Antifon', 'ANTIFON', 'ekologi', 'Ekologi', 'EKOLOGI')


class ExplicitGlossTests(unittest.TestCase):
    def test_ordinary_annotations_and_opt_in(self):
        for lang in ('JA', 'ZH', 'KO'):
            with self.subTest(language=lang):
                app = ROOT / f'Esperanto-Kanji-Ruby-{lang}'
                spec = importlib.util.spec_from_file_location(
                    'gloss_' + lang, app / 'esp_text_replacement_module.py')
                engine = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(engine)
                data = json.loads((app / 'app_data/置換リスト_ルビ.json').read_bytes())
                rows, = (v for k, v in data.items() if 'final_list' in k)
                selected = [r for r in rows if r[0] in FORMS]
                del data, rows
                atoms = {k: v for k, v, _ in selected}
                self.assertEqual(set(atoms), set(FORMS))
                self.assertIn('<ruby>anti<rt', atoms['antifon'])
                self.assertIn('<ruby>fon<rt', atoms['antifon'])
                self.assertIn('<ruby>ekologi<rt', atoms['ekologi'])
                local = [[k, 'custom', f'@{i+20000}@'] for i, k in enumerate(FORMS)]

                def render(text, enabled=True, edition='current', fmt=RUBY):
                    out = engine.orchestrate_comprehensive_esperanto_text_replacement(
                        text, [], local, [], selected, [], fmt,
                        reviewed_local_decompositions=enabled, assignment_edition=edition)
                    return out.replace('&nbsp;', ' ').strip()

                samples = {}
                for stem in FORMS:
                    for ending in ('', 'o', 'oj', 'on', 'ojn'):
                        suffix = ending.upper() if stem.isupper() else ending
                        for word in (f'@{stem}@{suffix}', f'@{stem}{suffix}@'):
                            samples[word] = atoms[stem] + suffix
                self.assertEqual(render(' ◆ '.join(samples)), ' ◆ '.join(samples.values()))

                source = '@antifon@o ◆ @ekologi@o'
                self.assertEqual(render(source, False), 'customo ◆ customo')
                self.assertEqual(render(source, edition='legacy'), 'customo ◆ customo')
                self.assertEqual(render(source, fmt=RUBY + '_汉字替换'), 'customo ◆ customo')
                self.assertEqual(render(source, fmt='替换后文字列のみ(仅)保留(简单替换)'),
                                 'customo ◆ customo')
                guards = '@anti@@fon@o @an@@tifon@o @ek@@ologi@o @zoologi@o %@antifon@o%'
                self.assertEqual(render(guards), render(guards, False))


if __name__ == '__main__':
    unittest.main()

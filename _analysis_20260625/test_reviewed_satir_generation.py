"""Protect approved shared-character IDs, source keys, and unrelated spellings."""
import unittest
from pathlib import Path
import reviewed_satir_assignment as current

class SatirGenerationTests(unittest.TestCase):
    def test_exact_roots_and_identifiers(self):
        expected={'satir':('讽刺','讽'),'karikatur':('讽','讽ᴷ'),'sarkasm':('讽ˢ','讽ˢᴿ')}
        for root,(before,after) in expected.items():
            self.assertEqual(current.approved_value(root,before),after)
            self.assertEqual(current.approved_value(root.upper(),after),after)
            for bad in ('未承認',after+'X',after+'ᴬ'):
                with self.assertRaises(ValueError):current.approved_value(root,bad)

    def test_derived_words_preserve_every_component_and_order(self):
        before={'satir/ist':[['satir','讽刺'],['ist','家']],'karikatur/ist':[['karikatur','讽'],['ist','家']],'sarkasm':[['sarkasm','讽ˢ']],
                'satirus':[['satirus','羊神']],'sperm/o/goni':[['sperm','精液'],['o','o'],['goni','源ᴳᴼ']],'greft':[['greft','嫁接']]}
        expected={**before,'satir/ist':[['satir','讽'],['ist','家']],'karikatur/ist':[['karikatur','讽ᴷ'],['ist','家']],'sarkasm':[['sarkasm','讽ˢᴿ']]}
        self.assertEqual(current.migrate_word_pairs(before),expected)
        self.assertEqual(current.migrate_word_pairs(expected),expected)
        self.assertEqual(list(current.migrate_word_pairs(before)),list(before))

    def test_csv_three_cells_only_and_all_roots_required(self):
        before='satir,讽刺\r\nkarikatur,讽\r\nsarkasm,讽ˢ\r\nsatirus,羊神\r\nsperm,精液\r\ngreft,嫁接\r\n'.encode()
        after='satir,讽\r\nkarikatur,讽ᴷ\r\nsarkasm,讽ˢᴿ\r\nsatirus,羊神\r\nsperm,精液\r\ngreft,嫁接\r\n'.encode()
        self.assertEqual(current.migrate_csv(before),after)
        self.assertEqual(current.migrate_csv(after),after)
        with self.assertRaises(ValueError):current.migrate_csv(after.replace('sarkasm,讽ˢᴿ\r\n'.encode(),b''))
        with self.assertRaises(ValueError):current.migrate_csv(after+b'satir,x\r\n')

    def test_rendered_payload_matching_is_by_complete_root(self):
        app=current.ROOT/'Esperanto-Kanji-Ruby-JA';formatter,widths=current.load_formatter(app)
        before={'all':[['satiro','<ruby>讽刺<rt>satir</rt></ruby>o','$1$'],['satiruso','<ruby>羊神<rt>satirus</rt></ruby>o','$2$'],['karikaturi','<ruby>讽<rt>karikatur</rt></ruby>i','$3$'],['sarkasme','<ruby>讽ˢ<rt>sarkasm</rt></ruby>e','$4$']]}
        after=current.migrate_payload(before,formatter,widths)
        for a,b in zip(before['all'],after['all']):self.assertEqual(a[:1]+a[2:],b[:1]+b[2:])
        self.assertEqual(after['all'][1],before['all'][1])
        self.assertEqual(after['all'][0][1],formatter('satir','讽',current.FORMAT,widths)+'o')
        self.assertEqual(after['all'][2][1],formatter('karikatur','讽ᴷ',current.FORMAT,widths)+'i')
        self.assertEqual(after['all'][3][1],formatter('sarkasm','讽ˢᴿ',current.FORMAT,widths)+'e')
        self.assertEqual(current.migrate_payload(after,formatter,widths),after)

    def test_all_generation_entry_points_apply_review(self):
        here=Path(current.__file__).resolve().parent
        checks={'resync_kanji_master.py':['authority = migrate_satir_roots(authority)','wk_new = migrate_satir_words(wk_new)'],
                'apply_kanji_now.py':['word_kanji = migrate_satir_words(word_kanji)','migrate_satir_csv(migrate_nof_csv','combined = migrate_satir_payload(combined, formatter, widths)'],
                'regenerate_all.py':["os.path.join(HERE, 'reviewed_satir_assignment.py'), '--write'",'"reviewed_satir_assignment.py",']}
        for name,required in checks.items():
            source=(here/name).read_text(encoding='utf-8-sig')
            for value in required:self.assertEqual(source.count(value),1,(name,value))

if __name__=='__main__':unittest.main()

"""Guard older regeneration stages against undoing the approved new displays."""
import unittest
import reviewed_at_sync as old_at
import reviewed_mirror_identifiers as old_mirror
import reviewed_nostalgi_onk_fortres_assignments as current
import reviewed_nostalgi_onk_fortres_annotations as annotations

class ReviewedThreeRootGenerationTests(unittest.TestCase):
    def test_prior_stages_keep_exact_current_whole_mirrors(self):
        for root,value in {'onkogen':'瘤ᴼ生ᴳ','onkologi':'瘤ᴼ学ᴸᴳ'}.items():
            self.assertTrue(old_mirror.is_current_reviewed_value(root,value))
            self.assertEqual(old_mirror.approved_value(root,value,primary=True),value)
            self.assertEqual(old_at.approved_value(root,value),value)
            self.assertFalse(current.is_current_reviewed_value(root,value+'X'))
            with self.assertRaises(ValueError):old_mirror.approved_value(root,value+'X',primary=True)

    def test_word_components_and_linking_vowel_unchanged(self):
        before={'onk/o/gen':[['onk','肿瘤'],['o','o'],['gen','生ᴳ']]}
        expected={'onk/o/gen':[['onk','瘤ᴼ'],['o','o'],['gen','生ᴳ']]}
        self.assertEqual(current.migrate_word_pairs(before),expected)
        self.assertEqual(current.migrate_word_pairs(expected),expected)

    def test_exact_annotation_piece_and_new_meaning(self):
        before={'onk/o/gen':[['onk','腫瘍'],['o','名詞'],['gen','生む']], 'onkogen':[['onkogen','unchanged']]}
        expected={'onk/o/gen':[['onk','腫瘍（特に悪性）'],['o','名詞'],['gen','生む']], 'onkogen':[['onkogen','unchanged']]}
        self.assertEqual(annotations.migrate_word_annotations(before,'JA'),expected)
        self.assertEqual(annotations.migrate_word_annotations(expected,'JA'),expected)
        with self.assertRaises(ValueError):annotations.migrate_word_annotations({'onk':[['onk','未承認']]},'JA')

    def test_csv_requires_all_assignment_roots(self):
        with self.assertRaises(ValueError):current.migrate_csv(b'nostalgi,x\n')
        self.assertEqual(current.approved_value('onkologi','瘤ᴼ学ᴸᴳ'),'瘤ᴼ学ᴸᴳ')
        with self.assertRaises(ValueError):current.approved_value('onkologi','瘤学ᴸᴳ')

if __name__=='__main__':unittest.main()

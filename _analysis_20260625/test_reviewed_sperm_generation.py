"""Strict reviewed source migration, semantic boundaries and regenerated anchor guards."""
import copy,unittest
import reviewed_sperm_distinction as m
import reviewed_sperm_distinction_annotations as ann
class SpermDistinctionGenerationTests(unittest.TestCase):
 def test_complete_root_values_and_reject_unknowns(self):
  old={r:v['before'] for r,v in m.VALUES.items() if v['before'] is not None};old.update({'sperm':'精液','ĉur':'精液ᶜ̂','gimnosperm':'裸子'})
  new=m.migrate_root_map(old);self.assertEqual(set(new),set(old)|{'spermatozo'})
  for r,v in m.VALUES.items():
   self.assertEqual(new[r],v['after'])
   for invalid in ('未知',v['after']+'a'):
    with self.assertRaises(ValueError):m.approved_value(r,invalid)
  self.assertEqual(new,m.migrate_root_map(new));self.assertEqual(new['sperm'],'精液')
 def test_word_boundaries_botanical_sense_and_exact_additions(self):
  old={'spermat/o/fit':[['spermat','精ˢ'],['o','o'],['fit','植ᶠ']],'endo/sperm':[['endo','内ᴱᴰ'],['sperm','种ˢᴿ']],'sperm':[['sperm','精液']],'spermatid':[['spermatid','spermatid']]}
  new=m.migrate_word_pairs(old);self.assertEqual(set(new)-set(old),{'spermat','spermatozo'})
  self.assertEqual(new['spermat/o/fit'],[['spermat','精子'],['o','o'],['fit','植ᶠ']])
  for r in ('endo/sperm','sperm','spermatid'):self.assertEqual(old[r],new[r])
  self.assertEqual(new,m.migrate_word_pairs(new))
 def test_new_anchors_preserve_long_identity_order_and_tokens(self):
  formatter,widths=m.load_formatter(m.ROOT/'Esperanto-Kanji-Ruby-JA')
  old={m.GLOBAL:[[r,r,f'${i}$'] for i,r in enumerate(('spermatozo','SPERMATOZO','Spermatozo','spermatogoni','spermatid','sperma','sperm'))],m.LOCAL:[['spermat',formatter('spermat','精ˢ',m.FORMAT,widths),'@1@'],['sperm',formatter('sperm','精液',m.FORMAT,widths),'@2@']]}
  new=m.migrate_payload(old,formatter,widths);self.assertEqual(new,m.migrate_payload(new,formatter,widths))
  for group in old:
   keys={(r[0],r[2]) for r in old[group]};self.assertEqual([(r[0],r[2]) for r in new[group] if (r[0],r[2]) in keys],[(r[0],r[2]) for r in old[group]])
  order=[r[0] for r in new[m.GLOBAL]];self.assertLess(order.index('spermatid'),order.index('spermat'));self.assertLess(order.index('spermat'),order.index('sperma'))
  self.assertEqual(next(r[1] for r in new[m.GLOBAL] if r[0]=='spermatid'),'spermatid')
 def test_annotation_contexts_do_not_erase_seed_or_spermicide(self):
  for lang,cell in [('JA','精子'),('ZH','精子'),('KO','정자')]:
   self.assertEqual(ann.gloss(lang,'sperm',cell,'sperm'),ann.NEW[lang]['sperm'])
   self.assertEqual(ann.gloss(lang,'sperm',cell,'sperm/icid'),cell)
   self.assertEqual(ann.gloss(lang,'sperm',cell,'endo/sperm'),ann.SEED[lang])
   with self.assertRaises(ValueError):ann.gloss(lang,'sperm',cell,'unreviewedcontext')
   with self.assertRaises(ValueError):ann.gloss(lang,'sperm','unreviewedgloss','sperm')
   self.assertEqual(ann.gloss(lang,'spermat',cell,'spermat/o/cit'),cell)
   self.assertEqual(ann.gloss(lang,'spermat',cell,'spermat'),ann.NEW[lang]['spermat'])
 def test_spermati_and_whole_botanical_meanings(self):
  for lang,meaning in [('JA','種子植物'),('ZH','种子植物'),('KO','종자식물')]:
   old={'spermatofit':[['spermatofit',meaning]],'spermatogoni':[['spermatogoni','whole meaning']], 'spermati':[['spermati',next(iter(ann.OLD[lang]['spermati']))]]}
   new=ann.migrate_word_annotations(old,lang);self.assertEqual(new['spermatofit'],old['spermatofit']);self.assertEqual(new['spermatogoni'],old['spermatogoni']);self.assertEqual(new['spermati'],[['spermati',ann.NEW[lang]['spermati']]])
 def test_older_mirror_stage_accepts_only_exact_current_value(self):
  import reviewed_mirror_identifiers as earlier
  for r in ('spermatocit','spermatofit','spermatogenez'):
   v=m.VALUES[r]['after'];self.assertEqual(earlier.approved_value(r,v,primary=True),v)
   with self.assertRaises(ValueError):earlier.approved_value(r,v+'a',primary=True)
if __name__=='__main__':unittest.main()

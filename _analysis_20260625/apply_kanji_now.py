# -*- coding: utf-8 -*-
"""
漢字化モード(参照2 新漢字割り当て)を3アプリへ統合。
 - 新漢字CSV(out/kanji_root.csv, ヘッダーなし9,813語根・未対応13を含む)
   を各アプリへ配置（互換CSVファイル名の7791は維持）
 - 改善済み分解設定(deployed) + word_kanji(per-word漢字) + 漢字化フォーマットで
   漢字化モードの最終JSONを生成・配置
形態: <ruby>漢字<rt>エス語根</rt></ruby> (漢字本文・語根ルビ=学習補助)
  python apply_kanji.py [--write]
"""
import gc
import os
from pathlib import Path
import json, sys, re, shutil, os
sys.stdout.reconfigure(encoding="utf-8")
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # repoルート自動検出
sys.path.insert(0, BASE + r"\_analysis_20260625")
from gen_replacement import generate, lp, setting_forces_reviewed_coarse_root
from _important_stems import load_important_stems
from atomic_json import atomic_binary_copy, atomic_json_dump
from reviewed_las_assignment import migrate_payload, load_formatter, migrate_csv, atomic_bytes
from reviewed_fruit_priority_assignment import (
    migrate_payload as migrate_fruit_priority_payload,
    migrate_csv as migrate_fruit_priority_csv,
    migrate_word_pairs as migrate_fruit_priority_words,
)
from reviewed_at_sync import (
    migrate_payload as migrate_reviewed_local_payload,
    migrate_csv as migrate_reviewed_local_csv,
    migrate_word_pairs as migrate_reviewed_local_words,
)
from reviewed_mirror_identifiers import (
    migrate_payload as migrate_reviewed_mirror_payload,
    migrate_csv as migrate_reviewed_mirror_csv,
    migrate_word_pairs as migrate_reviewed_mirror_words,
)
from reviewed_stafilokok_assignment import (
    migrate_payload as migrate_stafilokok_payload,
    migrate_csv as migrate_stafilokok_csv,
    migrate_word_pairs as migrate_stafilokok_words,
)
from reviewed_four_shared_assignments import (
    migrate_payload as migrate_four_shared_payload,
    migrate_csv as migrate_four_shared_csv,
    migrate_word_pairs as migrate_four_shared_words,
)
from reviewed_uve_assignments import (
    migrate_payload as migrate_uve_payload,
    migrate_csv as migrate_uve_csv,
    migrate_word_pairs as migrate_uve_words,
)
from reviewed_adopted_20261101 import migrate_payload as migrate_adopted_payload, migrate_csv as migrate_adopted_csv, migrate_word_pairs as migrate_adopted_words
from reviewed_eufori_sofism_20261102 import migrate_payload as migrate_eufori_sofism_payload, migrate_csv as migrate_eufori_sofism_csv, migrate_word_pairs as migrate_eufori_sofism_words
from reviewed_hibisk_20261102 import migrate_payload as migrate_hibisk_payload, migrate_csv as migrate_hibisk_csv, migrate_word_pairs as migrate_hibisk_words
from reviewed_four_assignments_20261106 import migrate_payload as migrate_four_20261106_payload, migrate_csv as migrate_four_20261106_csv, migrate_word_pairs as migrate_four_20261106_words
from reviewed_three_assignments_20261107 import migrate_payload as migrate_three_20261107_payload, migrate_csv as migrate_three_20261107_csv, migrate_word_pairs as migrate_three_20261107_words
from reviewed_five_assignments_20261107 import migrate_payload as migrate_five_20261107_payload, migrate_csv as migrate_five_20261107_csv, migrate_word_pairs as migrate_five_20261107_words
from reviewed_three_shared_assignments_20261107 import migrate_payload as migrate_three_shared_20261107_payload, migrate_csv as migrate_three_shared_20261107_csv, migrate_word_pairs as migrate_three_shared_20261107_words
from reviewed_infest_20261107 import migrate_payload as migrate_infest_20261107_payload, migrate_csv as migrate_infest_20261107_csv, migrate_word_pairs as migrate_infest_20261107_words
from reviewed_frog_20261107 import migrate_payload as migrate_frog_20261107_payload, migrate_csv as migrate_frog_20261107_csv, migrate_word_pairs as migrate_frog_20261107_words
from reviewed_mitoz_20261108 import migrate_payload as migrate_mitoz_20261108_payload, migrate_csv as migrate_mitoz_20261108_csv, migrate_word_pairs as migrate_mitoz_20261108_words
from reviewed_spekulativ_20261108 import migrate_payload as migrate_spekulativ_20261108_payload, migrate_csv as migrate_spekulativ_20261108_csv, migrate_word_pairs as migrate_spekulativ_20261108_words
from reviewed_invit_20261111 import migrate_payload as migrate_invit_20261111_payload, migrate_csv as migrate_invit_20261111_csv, migrate_word_pairs as migrate_invit_20261111_words
from reviewed_vermicel_pivot_20261112 import migrate_payload as migrate_vermicel_pivot_20261112_payload, migrate_csv as migrate_vermicel_pivot_20261112_csv, migrate_word_pairs as migrate_vermicel_pivot_20261112_words
from reviewed_admir_20261113 import migrate_payload as migrate_admir_20261113_payload, migrate_csv as migrate_admir_20261113_csv, migrate_word_pairs as migrate_admir_20261113_words
from reviewed_inteligent_20261113 import migrate_payload as migrate_inteligent_20261113_payload, migrate_csv as migrate_inteligent_20261113_csv, migrate_word_pairs as migrate_inteligent_20261113_words
from reviewed_inund_20261113 import migrate_payload as migrate_inund_20261113_payload, migrate_csv as migrate_inund_20261113_csv, migrate_word_pairs as migrate_inund_20261113_words
from reviewed_masag_pauz_20261114 import migrate_payload as migrate_masag_pauz_20261114_payload, migrate_csv as migrate_masag_pauz_20261114_csv, migrate_word_pairs as migrate_masag_pauz_20261114_words
from reviewed_gajn_sor_20261114 import migrate_payload as migrate_gajn_sor_20261114_payload, migrate_csv as migrate_gajn_sor_20261114_csv, migrate_word_pairs as migrate_gajn_sor_20261114_words
from reviewed_sakristi_sambuk_svarm_20261114 import migrate_payload as migrate_sakristi_sambuk_svarm_20261114_payload, migrate_csv as migrate_sakristi_sambuk_svarm_20261114_csv, migrate_word_pairs as migrate_sakristi_sambuk_svarm_20261114_words
from reviewed_beton_20261114 import migrate_payload as migrate_beton_20261114_payload, migrate_csv as migrate_beton_20261114_csv, migrate_word_pairs as migrate_beton_20261114_words
from reviewed_ego_20261115 import migrate_payload as migrate_ego_20261115_payload, migrate_csv as migrate_ego_20261115_csv, migrate_word_pairs as migrate_ego_20261115_words
from reviewed_rekrut_20261115 import migrate_payload as migrate_rekrut_20261115_payload, migrate_csv as migrate_rekrut_20261115_csv, migrate_word_pairs as migrate_rekrut_20261115_words
from reviewed_grenat_20261115 import migrate_payload as migrate_grenat_20261115_payload, migrate_csv as migrate_grenat_20261115_csv, migrate_word_pairs as migrate_grenat_20261115_words
from reviewed_saum_ampol_20261115 import migrate_payload as migrate_saum_ampol_20261115_payload, migrate_csv as migrate_saum_ampol_20261115_csv, migrate_word_pairs as migrate_saum_ampol_20261115_words
from reviewed_kvorum_20261115 import migrate_payload as migrate_kvorum_20261115_payload, migrate_csv as migrate_kvorum_20261115_csv, migrate_word_pairs as migrate_kvorum_20261115_words
from reviewed_desegn_piktur_20261116 import migrate_payload as migrate_desegn_piktur_20261116_payload, migrate_csv as migrate_desegn_piktur_20261116_csv, migrate_word_pairs as migrate_desegn_piktur_20261116_words
from reviewed_flan_20261118 import migrate_payload as migrate_flan_20261118_payload, migrate_csv as migrate_flan_20261118_csv, migrate_word_pairs as migrate_flan_20261118_words
from reviewed_aline_ekvator_20261118 import migrate_payload as migrate_aline_ekvator_20261118_payload, migrate_csv as migrate_aline_ekvator_20261118_csv, migrate_word_pairs as migrate_aline_ekvator_20261118_words
from reviewed_halofit_deodar_20261120 import migrate_payload as migrate_halofit_deodar_20261120_payload, migrate_csv as migrate_halofit_deodar_20261120_csv, migrate_word_pairs as migrate_halofit_deodar_20261120_words
from reviewed_duk_20261120 import migrate_payload as migrate_duk_20261120_payload, migrate_csv as migrate_duk_20261120_csv, migrate_word_pairs as migrate_duk_20261120_words
from reviewed_hektar_dig_20261120 import migrate_payload as migrate_hektar_dig_20261120_payload, migrate_csv as migrate_hektar_dig_20261120_csv, migrate_word_pairs as migrate_hektar_dig_20261120_words
from reviewed_korsak_hematit_20261121 import migrate_payload as migrate_korsak_hematit_20261121_payload, migrate_csv as migrate_korsak_hematit_20261121_csv, migrate_word_pairs as migrate_korsak_hematit_20261121_words
from reviewed_unci_fenikopter_20261123 import migrate_payload as migrate_unci_fenikopter_20261123_payload, migrate_csv as migrate_unci_fenikopter_20261123_csv, migrate_word_pairs as migrate_unci_fenikopter_20261123_words
from reviewed_polen_otari_pakiderm_20261123 import migrate_payload as migrate_polen_otari_pakiderm_20261123_payload, migrate_csv as migrate_polen_otari_pakiderm_20261123_csv, migrate_word_pairs as migrate_polen_otari_pakiderm_20261123_words
from reviewed_singleton_identifiers_20261123 import migrate_payload as migrate_singleton_identifiers_20261123_payload, migrate_csv as migrate_singleton_identifiers_20261123_csv, migrate_word_pairs as migrate_singleton_identifiers_20261123_words
from reviewed_five_root_displays_20261123 import migrate_payload as migrate_five_root_displays_20261123_payload, migrate_csv as migrate_five_root_displays_20261123_csv, migrate_word_pairs as migrate_five_root_displays_20261123_words
from reviewed_university_reindeer_20261123 import migrate_payload as migrate_university_reindeer_20261123_payload, migrate_csv as migrate_university_reindeer_20261123_csv, migrate_word_pairs as migrate_university_reindeer_20261123_words
from reviewed_apotek_20261124 import migrate_payload as migrate_apotek_20261124_payload, migrate_csv as migrate_apotek_20261124_csv, migrate_word_pairs as migrate_apotek_20261124_words
from reviewed_banjan_farmaci_20261124 import migrate_payload as migrate_banjan_farmaci_20261124_payload, migrate_csv as migrate_banjan_farmaci_20261124_csv, migrate_word_pairs as migrate_banjan_farmaci_20261124_words
from reviewed_kari_karton_20261124 import migrate_payload as migrate_kari_karton_20261124_payload, migrate_csv as migrate_kari_karton_20261124_csv, migrate_word_pairs as migrate_kari_karton_20261124_words
from reviewed_antarkt_20261125 import migrate_payload as migrate_antarkt_20261125_payload, migrate_csv as migrate_antarkt_20261125_csv, migrate_word_pairs as migrate_antarkt_20261125_words
from reviewed_strob_miceli_bradip_20261125 import migrate_payload as migrate_strob_miceli_bradip_20261125_payload, migrate_csv as migrate_strob_miceli_bradip_20261125_csv, migrate_word_pairs as migrate_strob_miceli_bradip_20261125_words
from reviewed_robur_futbal_20261127 import migrate_payload as migrate_robur_futbal_20261127_payload, migrate_csv as migrate_robur_futbal_20261127_csv, migrate_word_pairs as migrate_robur_futbal_20261127_words
from reviewed_dafodil_kontralt_20261128 import migrate_payload as migrate_dafodil_kontralt_20261128_payload, migrate_csv as migrate_dafodil_kontralt_20261128_csv, migrate_word_pairs as migrate_dafodil_kontralt_20261128_words
from reviewed_aplaud_satelit_licen_20261128 import migrate_payload as migrate_aplaud_satelit_licen_20261128_payload, migrate_csv as migrate_aplaud_satelit_licen_20261128_csv, migrate_word_pairs as migrate_aplaud_satelit_licen_20261128_words
from reviewed_bibliotek_20261128 import migrate_payload as migrate_bibliotek_20261128_payload, migrate_csv as migrate_bibliotek_20261128_csv, migrate_word_pairs as migrate_bibliotek_20261128_words
from reviewed_kastane_four_20261128 import migrate_payload as migrate_kastane_four_20261128_payload, migrate_csv as migrate_kastane_four_20261128_csv, migrate_word_pairs as migrate_kastane_four_20261128_words
from reviewed_malus_four_20261128 import migrate_payload as migrate_malus_four_20261128_payload, migrate_csv as migrate_malus_four_20261128_csv, migrate_word_pairs as migrate_malus_four_20261128_words
from reviewed_gosipi_legend_20261128 import migrate_payload as migrate_gosipi_legend_20261128_payload, migrate_csv as migrate_gosipi_legend_20261128_csv, migrate_word_pairs as migrate_gosipi_legend_20261128_words
from reviewed_tazet_six_20261128 import migrate_payload as migrate_tazet_six_20261128_payload, migrate_csv as migrate_tazet_six_20261128_csv, migrate_word_pairs as migrate_tazet_six_20261128_words
from reviewed_karcin_four_20261129 import migrate_payload as migrate_karcin_four_20261129_payload, migrate_csv as migrate_karcin_four_20261129_csv, migrate_word_pairs as migrate_karcin_four_20261129_words
from reviewed_teleskop_eleven_20261129 import migrate_payload as migrate_teleskop_eleven_20261129_payload, migrate_csv as migrate_teleskop_eleven_20261129_csv, migrate_word_pairs as migrate_teleskop_eleven_20261129_words
from reviewed_centimetr_three_20261129 import migrate_payload as migrate_centimetr_three_20261129_payload, migrate_csv as migrate_centimetr_three_20261129_csv, migrate_word_pairs as migrate_centimetr_three_20261129_words
from reviewed_rose_pine_eight_20261129 import migrate_payload as migrate_rose_pine_eight_20261129_payload, migrate_csv as migrate_rose_pine_eight_20261129_csv, migrate_word_pairs as migrate_rose_pine_eight_20261129_words
from reviewed_instinkt_moth_eleven_20261129 import migrate_payload as migrate_instinkt_moth_eleven_20261129_payload, migrate_csv as migrate_instinkt_moth_eleven_20261129_csv, migrate_word_pairs as migrate_instinkt_moth_eleven_20261129_words
from reviewed_mushrooms_20261201 import migrate_payload as migrate_mushrooms_20261201_payload, migrate_csv as migrate_mushrooms_20261201_csv, migrate_word_pairs as migrate_mushrooms_20261201_words
from reviewed_six_and_anticiklon_20261201 import migrate_payload as migrate_six_and_anticiklon_20261201_payload, migrate_csv as migrate_six_and_anticiklon_20261201_csv, migrate_word_pairs as migrate_six_and_anticiklon_20261201_words
from reviewed_weather_five_20261202 import migrate_payload as migrate_weather_five_20261202_payload, migrate_csv as migrate_weather_five_20261202_csv, migrate_word_pairs as migrate_weather_five_20261202_words
from reviewed_kalosom_three_20261203 import migrate_payload as migrate_kalosom_three_20261203_payload, migrate_csv as migrate_kalosom_three_20261203_csv, migrate_word_pairs as migrate_kalosom_three_20261203_words
from reviewed_harpal_three_20261205 import migrate_payload as migrate_harpal_three_20261205_payload, migrate_csv as migrate_harpal_three_20261205_csv, migrate_word_pairs as migrate_harpal_three_20261205_words
from reviewed_beetles_orangutans_temperament_20261205 import migrate_payload as migrate_beetles_orangutans_temperament_20261205_payload, migrate_csv as migrate_beetles_orangutans_temperament_20261205_csv, migrate_word_pairs as migrate_beetles_orangutans_temperament_20261205_words
from reviewed_smilodont_parlament_20261205 import migrate_payload as migrate_smilodont_parlament_20261205_payload, migrate_csv as migrate_smilodont_parlament_20261205_csv, migrate_word_pairs as migrate_smilodont_parlament_20261205_words
from reviewed_taksodi_20261205 import migrate_payload as migrate_taksodi_20261205_payload, migrate_csv as migrate_taksodi_20261205_csv, migrate_word_pairs as migrate_taksodi_20261205_words
from reviewed_ksestobi_20261206 import migrate_payload as migrate_ksestobi_20261206_payload, migrate_csv as migrate_ksestobi_20261206_csv, migrate_word_pairs as migrate_ksestobi_20261206_words
from reviewed_sorp_six_20261206 import migrate_payload as migrate_sorp_six_20261206_payload, migrate_csv as migrate_sorp_six_20261206_csv, migrate_word_pairs as migrate_sorp_six_20261206_words
from reviewed_antifraz_three_20261206 import migrate_payload as migrate_antifraz_three_20261206_payload, migrate_csv as migrate_antifraz_three_20261206_csv, migrate_word_pairs as migrate_antifraz_three_20261206_words
from reviewed_biont_four_20261206 import migrate_payload as migrate_biont_four_20261206_payload, migrate_csv as migrate_biont_four_20261206_csv, migrate_word_pairs as migrate_biont_four_20261206_words
from reviewed_geotrup_izo_20261206 import migrate_payload as migrate_geotrup_izo_20261206_payload, migrate_csv as migrate_geotrup_izo_20261206_csv, migrate_word_pairs as migrate_geotrup_izo_20261206_words
from reviewed_dromi_triceratop_20261207 import migrate_payload as migrate_dromi_triceratop_20261207_payload, migrate_csv as migrate_dromi_triceratop_20261207_csv, migrate_word_pairs as migrate_dromi_triceratop_20261207_words
from reviewed_muskarden_anodont_20261211 import migrate_payload as migrate_muskarden_anodont_20261211_payload, migrate_csv as migrate_muskarden_anodont_20261211_csv, migrate_word_pairs as migrate_muskarden_anodont_20261211_words
from reviewed_serval_anod_20261211 import migrate_payload as migrate_serval_anod_20261211_payload, migrate_csv as migrate_serval_anod_20261211_csv, migrate_word_pairs as migrate_serval_anod_20261211_words
from reviewed_spat_tsetse_20261211 import migrate_payload as migrate_spat_tsetse_20261211_payload, migrate_csv as migrate_spat_tsetse_20261211_csv, migrate_word_pairs as migrate_spat_tsetse_20261211_words
from reviewed_paleont_vukeri_20261212 import migrate_payload as migrate_paleont_vukeri_20261212_payload, migrate_csv as migrate_paleont_vukeri_20261212_csv, migrate_word_pairs as migrate_paleont_vukeri_20261212_words
from reviewed_holoste_onkocerk_20261212 import migrate_payload as migrate_holoste_onkocerk_20261212_payload, migrate_csv as migrate_holoste_onkocerk_20261212_csv, migrate_word_pairs as migrate_holoste_onkocerk_20261212_words
from reviewed_skafark_20261212 import migrate_payload as migrate_skafark_20261212_payload, migrate_csv as migrate_skafark_20261212_csv, migrate_word_pairs as migrate_skafark_20261212_words
from reviewed_deer_vine_20261212 import migrate_payload as migrate_deer_vine_20261212_payload, migrate_csv as migrate_deer_vine_20261212_csv, migrate_word_pairs as migrate_deer_vine_20261212_words
from reviewed_engineer_saccharide_20261212 import migrate_payload as migrate_engineer_saccharide_20261212_payload, migrate_csv as migrate_engineer_saccharide_20261212_csv, migrate_word_pairs as migrate_engineer_saccharide_20261212_words
from reviewed_tang_twelve_20261212 import migrate_payload as migrate_tang_twelve_20261212_payload, migrate_csv as migrate_tang_twelve_20261212_csv, migrate_word_pairs as migrate_tang_twelve_20261212_words
from reviewed_kredit_trilobit_20261213 import migrate_payload as migrate_kredit_trilobit_20261213_payload, migrate_csv as migrate_kredit_trilobit_20261213_csv, migrate_word_pairs as migrate_kredit_trilobit_20261213_words
from reviewed_kredit_audio_20261213 import migrate_payload as migrate_kredit_audio_20261213_payload, migrate_csv as migrate_kredit_audio_20261213_csv, migrate_word_pairs as migrate_kredit_audio_20261213_words
from reviewed_megateri_20261213 import migrate_payload as migrate_megateri_20261213_payload, migrate_csv as migrate_megateri_20261213_csv, migrate_word_pairs as migrate_megateri_20261213_words
from reviewed_latir_20261213 import migrate_payload as migrate_latir_20261213_payload, migrate_csv as migrate_latir_20261213_csv, migrate_word_pairs as migrate_latir_20261213_words
from reviewed_termometr_20261213 import migrate_payload as migrate_termometr_20261213_payload, migrate_csv as migrate_termometr_20261213_csv, migrate_word_pairs as migrate_termometr_20261213_words
from reviewed_regul_20261213 import migrate_payload as migrate_regul_20261213_payload, migrate_csv as migrate_regul_20261213_csv, migrate_word_pairs as migrate_regul_20261213_words
from reviewed_venado_20261213 import migrate_payload as migrate_venado_20261213_payload, migrate_csv as migrate_venado_20261213_csv, migrate_word_pairs as migrate_venado_20261213_words
from reviewed_glacier_20261213 import migrate_payload as migrate_glacier_20261213_payload, migrate_csv as migrate_glacier_20261213_csv, migrate_word_pairs as migrate_glacier_20261213_words
from reviewed_sequoia_20261213 import migrate_payload as migrate_sequoia_20261213_payload, migrate_csv as migrate_sequoia_20261213_csv, migrate_word_pairs as migrate_sequoia_20261213_words
from reviewed_grouse_20261214 import migrate_payload as migrate_grouse_20261214_payload, migrate_csv as migrate_grouse_20261214_csv, migrate_word_pairs as migrate_grouse_20261214_words
from reviewed_meter_20261216 import migrate_payload as migrate_meter_20261216_payload, migrate_csv as migrate_meter_20261216_csv, migrate_word_pairs as migrate_meter_20261216_words
from reviewed_ephedra_20261216 import migrate_payload as migrate_ephedra_20261216_payload, migrate_csv as migrate_ephedra_20261216_csv, migrate_word_pairs as migrate_ephedra_20261216_words
from reviewed_anti_20261216 import migrate_payload as migrate_anti_20261216_payload, migrate_csv as migrate_anti_20261216_csv, migrate_word_pairs as migrate_anti_20261216_words
from reviewed_pouch_20261216 import migrate_payload as migrate_pouch_20261216_payload, migrate_csv as migrate_pouch_20261216_csv, migrate_word_pairs as migrate_pouch_20261216_words
from reviewed_anti_bio_20261217 import migrate_payload as migrate_anti_bio_20261217_payload, migrate_csv as migrate_anti_bio_20261217_csv, migrate_word_pairs as migrate_anti_bio_20261217_words
from reviewed_logi_eight_20261217 import migrate_payload as migrate_logi_eight_20261217_payload, migrate_csv as migrate_logi_eight_20261217_csv, migrate_word_pairs as migrate_logi_eight_20261217_words
from reviewed_gazelle_seven_20261217 import migrate_payload as migrate_gazelle_seven_20261217_payload, migrate_csv as migrate_gazelle_seven_20261217_csv, migrate_word_pairs as migrate_gazelle_seven_20261217_words
from reviewed_indic_navigation_20261217 import migrate_payload as migrate_indic_navigation_20261217_payload, migrate_csv as migrate_indic_navigation_20261217_csv, migrate_word_pairs as migrate_indic_navigation_20261217_words
from reviewed_particles_birds_20261217 import migrate_payload as migrate_particles_birds_20261217_payload, migrate_csv as migrate_particles_birds_20261217_csv, migrate_word_pairs as migrate_particles_birds_20261217_words
from reviewed_wings_birds_20261218 import migrate_payload as migrate_wings_birds_20261218_payload, migrate_csv as migrate_wings_birds_20261218_csv, migrate_word_pairs as migrate_wings_birds_20261218_words
from reviewed_aircraft_finches_20261218 import migrate_payload as migrate_aircraft_finches_20261218_payload, migrate_csv as migrate_aircraft_finches_20261218_csv, migrate_word_pairs as migrate_aircraft_finches_20261218_words
from reviewed_grasses_seals_20261219 import migrate_payload as migrate_grasses_seals_20261219_payload, migrate_csv as migrate_grasses_seals_20261219_csv, migrate_word_pairs as migrate_grasses_seals_20261219_words
from reviewed_anti_alignment_20261219 import migrate_payload as migrate_anti_alignment_20261219_payload, migrate_csv as migrate_anti_alignment_20261219_csv, migrate_word_pairs as migrate_anti_alignment_20261219_words
from reviewed_particles_poaceae_20261219 import migrate_payload as migrate_particles_poaceae_20261219_payload, migrate_csv as migrate_particles_poaceae_20261219_csv, migrate_word_pairs as migrate_particles_poaceae_20261219_words
from reviewed_anaerobi_manometr_20261219 import migrate_payload as migrate_anaerobi_manometr_20261219_payload, migrate_csv as migrate_anaerobi_manometr_20261219_csv, migrate_word_pairs as migrate_anaerobi_manometr_20261219_words
from reviewed_bonvol_five_20261219 import migrate_payload as migrate_bonvol_five_20261219_payload, migrate_csv as migrate_bonvol_five_20261219_csv, migrate_word_pairs as migrate_bonvol_five_20261219_words
from reviewed_chemistry_ten_20261219 import migrate_payload as migrate_chemistry_ten_20261219_payload, migrate_csv as migrate_chemistry_ten_20261219_csv, migrate_word_pairs as migrate_chemistry_ten_20261219_words
from reviewed_ortografi_seven_20261220 import migrate_payload as migrate_ortografi_seven_20261220_payload, migrate_csv as migrate_ortografi_seven_20261220_csv, migrate_word_pairs as migrate_ortografi_seven_20261220_words
from reviewed_antlion_four_20261220 import migrate_payload as migrate_antlion_four_20261220_payload, migrate_csv as migrate_antlion_four_20261220_csv, migrate_word_pairs as migrate_antlion_four_20261220_words
from reviewed_rhino_six_20261220 import migrate_payload as migrate_rhino_six_20261220_payload, migrate_csv as migrate_rhino_six_20261220_csv, migrate_word_pairs as migrate_rhino_six_20261220_words
from reviewed_kokolit_four_20261220 import migrate_payload as migrate_kokolit_four_20261220_payload, migrate_csv as migrate_kokolit_four_20261220_csv, migrate_word_pairs as migrate_kokolit_four_20261220_words
from reviewed_trap_two_20261220 import migrate_payload as migrate_trap_two_20261220_payload, migrate_csv as migrate_trap_two_20261220_csv, migrate_word_pairs as migrate_trap_two_20261220_words
from reviewed_resin_iz_20261220 import migrate_payload as migrate_resin_iz_20261220_payload, migrate_csv as migrate_resin_iz_20261220_csv, migrate_word_pairs as migrate_resin_iz_20261220_words
from reviewed_pod_optics_20261220 import migrate_payload as migrate_pod_optics_20261220_payload, migrate_csv as migrate_pod_optics_20261220_csv, migrate_word_pairs as migrate_pod_optics_20261220_words
from reviewed_but_simpati_20261220 import migrate_payload as migrate_but_simpati_20261220_payload, migrate_csv as migrate_but_simpati_20261220_csv, migrate_word_pairs as migrate_but_simpati_20261220_words
from reviewed_seed_twelve_20261221 import migrate_payload as migrate_seed_twelve_20261221_payload, migrate_csv as migrate_seed_twelve_20261221_csv, migrate_word_pairs as migrate_seed_twelve_20261221_words
from reviewed_formi_nine_20261221 import migrate_payload as migrate_formi_nine_20261221_payload, migrate_csv as migrate_formi_nine_20261221_csv, migrate_word_pairs as migrate_formi_nine_20261221_words
from reviewed_condor_20261221 import migrate_payload as migrate_condor_20261221_payload, migrate_csv as migrate_condor_20261221_csv, migrate_word_pairs as migrate_condor_20261221_words
from reviewed_raflezi_five_20261224 import migrate_payload as migrate_raflezi_five_20261224_payload, migrate_csv as migrate_raflezi_five_20261224_csv, migrate_word_pairs as migrate_raflezi_five_20261224_words
from reviewed_ligatur_20261031 import migrate_payload as migrate_ligatur_payload, migrate_csv as migrate_ligatur_csv, migrate_word_pairs as migrate_ligatur_words
from reviewed_fuz_20261029 import migrate_payload as migrate_fuz_payload, migrate_csv as migrate_fuz_csv, migrate_word_pairs as migrate_fuz_words
from reviewed_stal import migrate_payload as migrate_stal_payload, migrate_csv as migrate_stal_csv, migrate_word_pairs as migrate_stal_words
from reviewed_sozi_fobi import migrate_payload as migrate_sozi_fobi_payload, migrate_csv as migrate_sozi_fobi_csv, migrate_word_pairs as migrate_sozi_fobi_words
from reviewed_klarion import migrate_payload as migrate_klarion_payload, migrate_csv as migrate_klarion_csv, migrate_word_pairs as migrate_klarion_words
from reviewed_shmalc_sfeg import migrate_payload as migrate_shmalc_sfeg_payload, migrate_csv as migrate_shmalc_sfeg_csv, migrate_word_pairs as migrate_shmalc_sfeg_words
from reviewed_madz_tribord import migrate_payload as migrate_madz_tribord_payload, migrate_csv as migrate_madz_tribord_csv, migrate_word_pairs as migrate_madz_tribord_words
from reviewed_letargi import migrate_payload as migrate_letargi_payload, migrate_csv as migrate_letargi_csv, migrate_word_pairs as migrate_letargi_words
from reviewed_armatur_reeds import migrate_payload as migrate_armatur_reeds_payload, migrate_csv as migrate_armatur_reeds_csv, migrate_word_pairs as migrate_armatur_reeds_words
from reviewed_four_assignments import migrate_payload as migrate_four_assignments_payload, migrate_csv as migrate_four_assignments_csv, migrate_word_pairs as migrate_four_assignments_words
from reviewed_shtip_pensi_sankci import migrate_payload as migrate_shtip_pensi_sankci_payload, migrate_csv as migrate_shtip_pensi_sankci_csv, migrate_word_pairs as migrate_shtip_pensi_sankci_words
from reviewed_anksi import migrate_payload as migrate_anksi_payload, migrate_csv as migrate_anksi_csv, migrate_word_pairs as migrate_anksi_words
from reviewed_tril_sfinks_alcion import migrate_payload as migrate_tril_sfinks_alcion_payload, migrate_csv as migrate_tril_sfinks_alcion_csv, migrate_word_pairs as migrate_tril_sfinks_alcion_words
from reviewed_mikrob_diafragm import migrate_payload as migrate_mikrob_diafragm_payload, migrate_csv as migrate_mikrob_diafragm_csv, migrate_word_pairs as migrate_mikrob_diafragm_words
from reviewed_six_assignments import migrate_payload as migrate_six_payload, migrate_csv as migrate_six_csv, migrate_word_pairs as migrate_six_words
from reviewed_dot_greft import migrate_payload as migrate_dot_greft_payload, migrate_csv as migrate_dot_greft_csv, migrate_word_pairs as migrate_dot_greft_words
from reviewed_sperm_distinction import migrate_payload as migrate_sperm_payload, migrate_csv as migrate_sperm_csv, migrate_word_pairs as migrate_sperm_words
from reviewed_satir_assignment import (
    migrate_payload as migrate_satir_payload,
    migrate_csv as migrate_satir_csv,
    migrate_word_pairs as migrate_satir_words,
)
from reviewed_nostalgi_onk_fortres_assignments import (
    migrate_payload as migrate_nof_payload,
    migrate_csv as migrate_nof_csv,
    migrate_word_pairs as migrate_nof_words,
)
from reviewed_sutur_fraj_assignments import (
    migrate_payload as migrate_sutur_fraj_payload,
    migrate_csv as migrate_sutur_fraj_csv,
    migrate_word_pairs as migrate_sutur_fraj_words,
)
from reviewed_four_root_assignments import (
    migrate_payload as migrate_four_root_payload,
    migrate_csv as migrate_four_root_csv,
    migrate_word_pairs as migrate_four_root_words,
)
from reviewed_protez_ranc_assignments import (
    migrate_payload as migrate_protez_ranc_payload,
    migrate_csv as migrate_protez_ranc_csv,
    migrate_word_pairs as migrate_protez_ranc_words,
)
from reviewed_three_short_assignments import (
    migrate_payload as migrate_three_short_payload,
    migrate_csv as migrate_three_short_csv,
    migrate_word_pairs as migrate_three_short_words,
)
from reviewed_observatori_assignment import (
    migrate_payload as migrate_observatori_payload,
    migrate_csv as migrate_observatori_csv,
    migrate_word_pairs as migrate_observatori_words,
)
OUT = BASE + r"\_analysis_20260625\out"
IMP = load_important_stems()
WRITE = '--write' in sys.argv
FMT = 'HTML格式_Ruby文字_大小调整_汉字替换'   # 漢字本文・語根ルビ
KANJI_CSV_SRC = OUT + r"\kanji_root.csv"
KANJI_CSV_NAME = r"\世界语词根-汉字对应列表_参照2新割当_7791.csv"
KANJI_JSON_NAME = r"\置換リスト_漢字.json"

APPS={'JP':r"\Esperanto-Kanji-Ruby-JA",
      'ZH':r"\Esperanto-Kanji-Ruby-ZH",
      'KO':r"\Esperanto-Kanji-Ruby-KO"}
ESTEM=r"\E_stem.json"
ROOTS=r"\root_list.txt"
STEM=r"\分解設定.json"; USER=r"\替换后文字列(汉字)の使用者自定义设置(基本上完全不推荐).json"

with open(lp(OUT+r"\word_kanji.json"),encoding='utf-8') as f: word_kanji=json.load(f)
word_kanji = migrate_fruit_priority_words(word_kanji)
word_kanji = migrate_reviewed_local_words(word_kanji)
word_kanji = migrate_reviewed_mirror_words(word_kanji)
word_kanji = migrate_stafilokok_words(word_kanji)
word_kanji = migrate_four_shared_words(word_kanji)
word_kanji = migrate_uve_words(word_kanji)
word_kanji = migrate_observatori_words(word_kanji)
word_kanji = migrate_three_short_words(word_kanji)
word_kanji = migrate_protez_ranc_words(word_kanji)
word_kanji = migrate_four_root_words(word_kanji)
word_kanji = migrate_sutur_fraj_words(word_kanji)
word_kanji = migrate_nof_words(word_kanji)
word_kanji = migrate_satir_words(word_kanji)
word_kanji = migrate_sperm_words(word_kanji)
word_kanji = migrate_dot_greft_words(word_kanji)
word_kanji = migrate_six_words(word_kanji)
word_kanji = migrate_mikrob_diafragm_words(word_kanji)
word_kanji = migrate_tril_sfinks_alcion_words(word_kanji)
word_kanji = migrate_anksi_words(word_kanji)
word_kanji = migrate_shtip_pensi_sankci_words(word_kanji)
word_kanji = migrate_four_assignments_words(word_kanji)
word_kanji = migrate_armatur_reeds_words(word_kanji)
word_kanji = migrate_letargi_words(word_kanji)
word_kanji = migrate_madz_tribord_words(word_kanji)
word_kanji = migrate_shmalc_sfeg_words(word_kanji)
word_kanji = migrate_klarion_words(word_kanji)
word_kanji = migrate_sozi_fobi_words(word_kanji)
word_kanji = migrate_stal_words(word_kanji)
word_kanji = migrate_fuz_words(word_kanji)
word_kanji = migrate_ligatur_words(word_kanji)
word_kanji = migrate_adopted_words(word_kanji)
word_kanji = migrate_eufori_sofism_words(word_kanji)
word_kanji = migrate_hibisk_words(word_kanji)
word_kanji = migrate_four_20261106_words(word_kanji)
word_kanji = migrate_three_20261107_words(word_kanji)
word_kanji = migrate_five_20261107_words(word_kanji)
word_kanji = migrate_three_shared_20261107_words(word_kanji)
word_kanji = migrate_infest_20261107_words(word_kanji)
word_kanji = migrate_frog_20261107_words(word_kanji)
word_kanji = migrate_mitoz_20261108_words(word_kanji)
word_kanji = migrate_spekulativ_20261108_words(word_kanji)
word_kanji = migrate_invit_20261111_words(word_kanji)
word_kanji = migrate_vermicel_pivot_20261112_words(word_kanji)
word_kanji = migrate_admir_20261113_words(word_kanji)
word_kanji = migrate_inteligent_20261113_words(word_kanji)
word_kanji = migrate_inund_20261113_words(word_kanji)
word_kanji = migrate_masag_pauz_20261114_words(word_kanji)
word_kanji = migrate_gajn_sor_20261114_words(word_kanji)
word_kanji = migrate_sakristi_sambuk_svarm_20261114_words(word_kanji)
word_kanji = migrate_beton_20261114_words(word_kanji)
word_kanji = migrate_ego_20261115_words(word_kanji)
word_kanji = migrate_rekrut_20261115_words(word_kanji)
word_kanji = migrate_grenat_20261115_words(word_kanji)
word_kanji = migrate_saum_ampol_20261115_words(word_kanji)
word_kanji = migrate_kvorum_20261115_words(word_kanji)
word_kanji = migrate_desegn_piktur_20261116_words(word_kanji)
word_kanji = migrate_flan_20261118_words(word_kanji)
word_kanji = migrate_aline_ekvator_20261118_words(word_kanji)
word_kanji = migrate_halofit_deodar_20261120_words(word_kanji)
word_kanji = migrate_duk_20261120_words(word_kanji)
word_kanji = migrate_hektar_dig_20261120_words(word_kanji)
word_kanji = migrate_korsak_hematit_20261121_words(word_kanji)
word_kanji = migrate_unci_fenikopter_20261123_words(word_kanji)
word_kanji = migrate_polen_otari_pakiderm_20261123_words(word_kanji)
word_kanji = migrate_singleton_identifiers_20261123_words(word_kanji)
word_kanji = migrate_five_root_displays_20261123_words(word_kanji)
word_kanji = migrate_university_reindeer_20261123_words(word_kanji)
word_kanji = migrate_apotek_20261124_words(word_kanji)
word_kanji = migrate_banjan_farmaci_20261124_words(word_kanji)
word_kanji = migrate_kari_karton_20261124_words(word_kanji)
word_kanji = migrate_antarkt_20261125_words(word_kanji)
word_kanji = migrate_strob_miceli_bradip_20261125_words(word_kanji)
word_kanji = migrate_robur_futbal_20261127_words(word_kanji)
word_kanji = migrate_dafodil_kontralt_20261128_words(word_kanji)
word_kanji = migrate_aplaud_satelit_licen_20261128_words(word_kanji)
word_kanji = migrate_bibliotek_20261128_words(word_kanji)
word_kanji = migrate_kastane_four_20261128_words(word_kanji)
word_kanji = migrate_malus_four_20261128_words(word_kanji)
word_kanji = migrate_gosipi_legend_20261128_words(word_kanji)
word_kanji = migrate_tazet_six_20261128_words(word_kanji)
word_kanji = migrate_karcin_four_20261129_words(word_kanji)
word_kanji = migrate_teleskop_eleven_20261129_words(word_kanji)
word_kanji = migrate_centimetr_three_20261129_words(word_kanji)
word_kanji = migrate_rose_pine_eight_20261129_words(word_kanji)
word_kanji = migrate_instinkt_moth_eleven_20261129_words(word_kanji)
word_kanji = migrate_mushrooms_20261201_words(word_kanji)
word_kanji = migrate_six_and_anticiklon_20261201_words(word_kanji)
word_kanji = migrate_weather_five_20261202_words(word_kanji)
word_kanji = migrate_kalosom_three_20261203_words(word_kanji)
word_kanji = migrate_harpal_three_20261205_words(word_kanji)
word_kanji = migrate_beetles_orangutans_temperament_20261205_words(word_kanji)
word_kanji = migrate_smilodont_parlament_20261205_words(word_kanji)
word_kanji = migrate_taksodi_20261205_words(word_kanji)
word_kanji = migrate_ksestobi_20261206_words(word_kanji)
word_kanji = migrate_sorp_six_20261206_words(word_kanji)
word_kanji = migrate_antifraz_three_20261206_words(word_kanji)
word_kanji = migrate_biont_four_20261206_words(word_kanji)
word_kanji = migrate_geotrup_izo_20261206_words(word_kanji)
word_kanji = migrate_dromi_triceratop_20261207_words(word_kanji)
word_kanji = migrate_muskarden_anodont_20261211_words(word_kanji)
word_kanji = migrate_serval_anod_20261211_words(word_kanji)
word_kanji = migrate_spat_tsetse_20261211_words(word_kanji)
word_kanji = migrate_paleont_vukeri_20261212_words(word_kanji)
word_kanji = migrate_holoste_onkocerk_20261212_words(word_kanji)
word_kanji = migrate_skafark_20261212_words(word_kanji)
word_kanji = migrate_deer_vine_20261212_words(word_kanji)
word_kanji = migrate_engineer_saccharide_20261212_words(word_kanji)
word_kanji = migrate_tang_twelve_20261212_words(word_kanji)
word_kanji = migrate_kredit_trilobit_20261213_words(word_kanji)
word_kanji = migrate_kredit_audio_20261213_words(word_kanji)
word_kanji = migrate_megateri_20261213_words(word_kanji)
word_kanji = migrate_latir_20261213_words(word_kanji)
word_kanji = migrate_termometr_20261213_words(word_kanji)
word_kanji = migrate_regul_20261213_words(word_kanji)
word_kanji = migrate_venado_20261213_words(word_kanji)
word_kanji = migrate_glacier_20261213_words(word_kanji)
word_kanji = migrate_sequoia_20261213_words(word_kanji)
word_kanji = migrate_grouse_20261214_words(word_kanji)
word_kanji = migrate_meter_20261216_words(word_kanji)
word_kanji = migrate_ephedra_20261216_words(word_kanji)
word_kanji = migrate_anti_20261216_words(word_kanji)
word_kanji = migrate_pouch_20261216_words(word_kanji)
word_kanji = migrate_anti_bio_20261217_words(word_kanji)
word_kanji = migrate_logi_eight_20261217_words(word_kanji)
word_kanji = migrate_gazelle_seven_20261217_words(word_kanji)
word_kanji = migrate_indic_navigation_20261217_words(word_kanji)
word_kanji = migrate_particles_birds_20261217_words(word_kanji)
word_kanji = migrate_wings_birds_20261218_words(word_kanji)
word_kanji = migrate_aircraft_finches_20261218_words(word_kanji)
word_kanji = migrate_grasses_seals_20261219_words(word_kanji)
word_kanji = migrate_anti_alignment_20261219_words(word_kanji)
word_kanji = migrate_particles_poaceae_20261219_words(word_kanji)
word_kanji = migrate_anaerobi_manometr_20261219_words(word_kanji)
word_kanji = migrate_bonvol_five_20261219_words(word_kanji)
word_kanji = migrate_chemistry_ten_20261219_words(word_kanji)
word_kanji = migrate_ortografi_seven_20261220_words(word_kanji)
word_kanji = migrate_antlion_four_20261220_words(word_kanji)
word_kanji = migrate_rhino_six_20261220_words(word_kanji)
word_kanji = migrate_kokolit_four_20261220_words(word_kanji)
word_kanji = migrate_trap_two_20261220_words(word_kanji)
word_kanji = migrate_resin_iz_20261220_words(word_kanji)
word_kanji = migrate_pod_optics_20261220_words(word_kanji)
word_kanji = migrate_but_simpati_20261220_words(word_kanji)
word_kanji = migrate_seed_twelve_20261221_words(word_kanji)
word_kanji = migrate_formi_nine_20261221_words(word_kanji)
word_kanji = migrate_condor_20261221_words(word_kanji)
word_kanji = migrate_raflezi_five_20261224_words(word_kanji)
print(f"word_kanji {len(word_kanji)}語形 / FMT={FMT}")

# 漢字化「偽分解」(ユーザー方針: 注釈ルビ=コーパス準拠で一体, 漢字=マスター準拠で分解)。
# ルビ用に一体化強制した国際語のうち、マスターgold語根分解辞書が分解する語
# (psikologi→psik/o/logi, agresiv→agres/iv, esperant→esper/ant 等)は、
# 漢字モードでは強制を外して偽分解し、マスター漢字割り当てを各語根に適用する。
# ルビ側(apply_confirmed)は一体のまま不変(独立生成)。
KANJI_DECOMPOSE = {"esperant"}
_grv = OUT + r"\gold_revert_roots.json"   # マスターgoldが分解する国際語根(52)
if os.path.exists(lp(_grv)):
    KANJI_DECOMPOSE |= set(json.load(open(lp(_grv), encoding="utf-8")))

def _kanji_settings(DATA):
    """漢字用設定: KANJI_DECOMPOSEの一体化強制を除去した一時設定を作り、パスを返す。"""
    with open(lp(DATA+STEM), encoding="utf-8") as f: sett = json.load(f)
    sett = [
        entry for entry in sett
        if not setting_forces_reviewed_coarse_root(entry, KANJI_DECOMPOSE)
    ]
    tmp = DATA + r"\_kanji_settings_tmp.json"
    atomic_json_dump(lp(tmp), sett)
    return tmp

def process(key, write):
    d=APPS[key]; APPDIR=BASE+d; DATA=APPDIR+r"\app_data"
    # 新漢字CSVを配置
    if write:
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_adopted_csv(migrate_ligatur_csv(migrate_fuz_csv(migrate_stal_csv(migrate_sozi_fobi_csv(migrate_klarion_csv(migrate_shmalc_sfeg_csv(migrate_madz_tribord_csv(migrate_letargi_csv(migrate_armatur_reeds_csv(migrate_four_assignments_csv(migrate_shtip_pensi_sankci_csv(migrate_anksi_csv(migrate_tril_sfinks_alcion_csv(migrate_mikrob_diafragm_csv(migrate_six_csv(migrate_dot_greft_csv(migrate_sperm_csv(migrate_satir_csv(migrate_nof_csv(migrate_sutur_fraj_csv(migrate_four_root_csv(migrate_protez_ranc_csv(migrate_three_short_csv(migrate_observatori_csv(migrate_uve_csv(migrate_four_shared_csv(migrate_stafilokok_csv(migrate_reviewed_mirror_csv(migrate_reviewed_local_csv(migrate_fruit_priority_csv(migrate_csv(Path(lp(KANJI_CSV_SRC)).read_bytes())))))))))))))))))))))))))))))))))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_eufori_sofism_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_hibisk_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_four_20261106_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_three_20261107_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_five_20261107_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_three_shared_20261107_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_infest_20261107_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_frog_20261107_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_mitoz_20261108_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_spekulativ_20261108_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_invit_20261111_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_vermicel_pivot_20261112_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_admir_20261113_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_inteligent_20261113_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_inund_20261113_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_masag_pauz_20261114_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_gajn_sor_20261114_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_sakristi_sambuk_svarm_20261114_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_beton_20261114_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_ego_20261115_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_rekrut_20261115_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_grenat_20261115_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_saum_ampol_20261115_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_kvorum_20261115_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_desegn_piktur_20261116_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_flan_20261118_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_aline_ekvator_20261118_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_halofit_deodar_20261120_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_duk_20261120_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_hektar_dig_20261120_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_korsak_hematit_20261121_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_unci_fenikopter_20261123_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_polen_otari_pakiderm_20261123_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_singleton_identifiers_20261123_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_five_root_displays_20261123_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_university_reindeer_20261123_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_apotek_20261124_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_banjan_farmaci_20261124_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_kari_karton_20261124_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_antarkt_20261125_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_strob_miceli_bradip_20261125_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_robur_futbal_20261127_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_dafodil_kontralt_20261128_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_aplaud_satelit_licen_20261128_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_bibliotek_20261128_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_kastane_four_20261128_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_malus_four_20261128_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_gosipi_legend_20261128_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_tazet_six_20261128_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_karcin_four_20261129_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_teleskop_eleven_20261129_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_centimetr_three_20261129_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_rose_pine_eight_20261129_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_instinkt_moth_eleven_20261129_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_mushrooms_20261201_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_six_and_anticiklon_20261201_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_weather_five_20261202_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_kalosom_three_20261203_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_harpal_three_20261205_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_beetles_orangutans_temperament_20261205_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_smilodont_parlament_20261205_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_taksodi_20261205_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_ksestobi_20261206_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_sorp_six_20261206_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_antifraz_three_20261206_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_biont_four_20261206_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_geotrup_izo_20261206_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_dromi_triceratop_20261207_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_muskarden_anodont_20261211_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_serval_anod_20261211_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_spat_tsetse_20261211_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_paleont_vukeri_20261212_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_holoste_onkocerk_20261212_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_skafark_20261212_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_deer_vine_20261212_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_engineer_saccharide_20261212_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_tang_twelve_20261212_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_kredit_trilobit_20261213_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_kredit_audio_20261213_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_megateri_20261213_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_latir_20261213_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_termometr_20261213_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_regul_20261213_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_venado_20261213_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_glacier_20261213_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_sequoia_20261213_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_grouse_20261214_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_meter_20261216_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_ephedra_20261216_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_anti_20261216_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_pouch_20261216_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_anti_bio_20261217_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_logi_eight_20261217_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_gazelle_seven_20261217_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_indic_navigation_20261217_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_particles_birds_20261217_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_wings_birds_20261218_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_aircraft_finches_20261218_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_grasses_seals_20261219_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_anti_alignment_20261219_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_particles_poaceae_20261219_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_anaerobi_manometr_20261219_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_bonvol_five_20261219_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_chemistry_ten_20261219_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_ortografi_seven_20261220_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_antlion_four_20261220_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_rhino_six_20261220_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_kokolit_four_20261220_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_trap_two_20261220_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_resin_iz_20261220_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_pod_optics_20261220_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_but_simpati_20261220_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_seed_twelve_20261221_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_formi_nine_20261221_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_condor_20261221_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
        atomic_bytes(Path(lp(DATA+KANJI_CSV_NAME)),
                     migrate_raflezi_five_20261224_csv(Path(lp(DATA+KANJI_CSV_NAME)).read_bytes()))
    csvp = DATA+KANJI_CSV_NAME if (write and os.path.exists(lp(DATA+KANJI_CSV_NAME))) else KANJI_CSV_SRC
    kset = _kanji_settings(DATA)
    combined=generate(APPDIR,DATA,csvp,kset,DATA+USER,DATA+ESTEM,DATA+ROOTS,FMT,word_anno=word_kanji,important_stems=IMP)
    os.remove(lp(kset))
    # Historical sources may still carry the pre-review assignment.  This
    # root-labelled final pass cannot change boundaries, keys, or placeholders.
    formatter, widths = load_formatter(Path(APPDIR))
    combined = migrate_payload(combined, formatter, widths)
    combined = migrate_fruit_priority_payload(combined, formatter, widths)
    combined = migrate_reviewed_local_payload(combined, formatter, widths)
    combined = migrate_reviewed_mirror_payload(combined, formatter, widths)
    combined = migrate_stafilokok_payload(combined, formatter, widths)
    combined = migrate_four_shared_payload(combined, formatter, widths)
    combined = migrate_uve_payload(combined, formatter, widths)
    combined = migrate_observatori_payload(combined, formatter, widths)
    combined = migrate_three_short_payload(combined, formatter, widths)
    combined = migrate_protez_ranc_payload(combined, formatter, widths)
    combined = migrate_four_root_payload(combined, formatter, widths)
    combined = migrate_sutur_fraj_payload(combined, formatter, widths)
    combined = migrate_nof_payload(combined, formatter, widths)
    combined = migrate_satir_payload(combined, formatter, widths)
    combined = migrate_sperm_payload(combined, formatter, widths)
    combined = migrate_dot_greft_payload(combined, formatter, widths)
    combined = migrate_six_payload(combined, formatter, widths)
    combined = migrate_mikrob_diafragm_payload(combined, formatter, widths)
    combined = migrate_tril_sfinks_alcion_payload(combined, formatter, widths)
    combined = migrate_anksi_payload(combined, formatter, widths)
    combined = migrate_shtip_pensi_sankci_payload(combined, formatter, widths)
    combined = migrate_four_assignments_payload(combined, formatter, widths)
    combined = migrate_armatur_reeds_payload(combined, formatter, widths)
    combined = migrate_letargi_payload(combined, formatter, widths)
    combined = migrate_madz_tribord_payload(combined, formatter, widths)
    combined = migrate_shmalc_sfeg_payload(combined, formatter, widths)
    combined = migrate_klarion_payload(combined, formatter, widths)
    combined = migrate_sozi_fobi_payload(combined, formatter, widths)
    combined = migrate_stal_payload(combined, formatter, widths)
    combined = migrate_fuz_payload(combined, formatter, widths)
    combined = migrate_ligatur_payload(combined, formatter, widths)
    combined = migrate_adopted_payload(combined, formatter, widths)
    combined = migrate_eufori_sofism_payload(combined, formatter, widths)
    combined = migrate_hibisk_payload(combined, formatter, widths)
    combined = migrate_four_20261106_payload(combined, formatter, widths)
    combined = migrate_three_20261107_payload(combined, formatter, widths)
    combined = migrate_five_20261107_payload(combined, formatter, widths)
    combined = migrate_three_shared_20261107_payload(combined, formatter, widths)
    combined = migrate_infest_20261107_payload(combined, formatter, widths)
    combined = migrate_frog_20261107_payload(combined, formatter, widths)
    combined = migrate_mitoz_20261108_payload(combined, formatter, widths)
    combined = migrate_spekulativ_20261108_payload(combined, formatter, widths)
    combined = migrate_invit_20261111_payload(combined, formatter, widths)
    combined = migrate_vermicel_pivot_20261112_payload(combined, formatter, widths)
    combined = migrate_admir_20261113_payload(combined, formatter, widths)
    combined = migrate_inteligent_20261113_payload(combined, formatter, widths)
    combined = migrate_inund_20261113_payload(combined, formatter, widths)
    combined = migrate_masag_pauz_20261114_payload(combined, formatter, widths)
    combined = migrate_gajn_sor_20261114_payload(combined, formatter, widths)
    combined = migrate_sakristi_sambuk_svarm_20261114_payload(combined, formatter, widths)
    combined = migrate_beton_20261114_payload(combined, formatter, widths)
    combined = migrate_ego_20261115_payload(combined, formatter, widths)
    combined = migrate_rekrut_20261115_payload(combined, formatter, widths)
    combined = migrate_grenat_20261115_payload(combined, formatter, widths)
    combined = migrate_saum_ampol_20261115_payload(combined, formatter, widths)
    combined = migrate_kvorum_20261115_payload(combined, formatter, widths)
    combined = migrate_desegn_piktur_20261116_payload(combined, formatter, widths)
    combined = migrate_flan_20261118_payload(combined, formatter, widths)
    combined = migrate_aline_ekvator_20261118_payload(combined, formatter, widths)
    combined = migrate_halofit_deodar_20261120_payload(combined, formatter, widths)
    combined = migrate_duk_20261120_payload(combined, formatter, widths)
    combined = migrate_hektar_dig_20261120_payload(combined, formatter, widths)
    combined = migrate_korsak_hematit_20261121_payload(combined, formatter, widths)
    combined = migrate_unci_fenikopter_20261123_payload(combined, formatter, widths)
    combined = migrate_polen_otari_pakiderm_20261123_payload(combined, formatter, widths)
    combined = migrate_singleton_identifiers_20261123_payload(combined, formatter, widths)
    combined = migrate_five_root_displays_20261123_payload(combined, formatter, widths)
    combined = migrate_university_reindeer_20261123_payload(combined, formatter, widths)
    combined = migrate_apotek_20261124_payload(combined, formatter, widths)
    combined = migrate_banjan_farmaci_20261124_payload(combined, formatter, widths)
    combined = migrate_kari_karton_20261124_payload(combined, formatter, widths)
    combined = migrate_antarkt_20261125_payload(combined, formatter, widths)
    combined = migrate_strob_miceli_bradip_20261125_payload(combined, formatter, widths)
    combined = migrate_robur_futbal_20261127_payload(combined, formatter, widths)
    combined = migrate_dafodil_kontralt_20261128_payload(combined, formatter, widths)
    combined = migrate_aplaud_satelit_licen_20261128_payload(combined, formatter, widths)
    combined = migrate_bibliotek_20261128_payload(combined, formatter, widths)
    combined = migrate_kastane_four_20261128_payload(combined, formatter, widths)
    combined = migrate_malus_four_20261128_payload(combined, formatter, widths)
    combined = migrate_gosipi_legend_20261128_payload(combined, formatter, widths)
    combined = migrate_tazet_six_20261128_payload(combined, formatter, widths)
    combined = migrate_karcin_four_20261129_payload(combined, formatter, widths)
    combined = migrate_teleskop_eleven_20261129_payload(combined, formatter, widths)
    combined = migrate_centimetr_three_20261129_payload(combined, formatter, widths)
    combined = migrate_rose_pine_eight_20261129_payload(combined, formatter, widths)
    combined = migrate_instinkt_moth_eleven_20261129_payload(combined, formatter, widths)
    combined = migrate_mushrooms_20261201_payload(combined, formatter, widths)
    combined = migrate_six_and_anticiklon_20261201_payload(combined, formatter, widths)
    combined = migrate_weather_five_20261202_payload(combined, formatter, widths)
    combined = migrate_kalosom_three_20261203_payload(combined, formatter, widths)
    combined = migrate_harpal_three_20261205_payload(combined, formatter, widths)
    combined = migrate_beetles_orangutans_temperament_20261205_payload(combined, formatter, widths)
    combined = migrate_smilodont_parlament_20261205_payload(combined, formatter, widths)
    combined = migrate_taksodi_20261205_payload(combined, formatter, widths)
    combined = migrate_ksestobi_20261206_payload(combined, formatter, widths)
    combined = migrate_sorp_six_20261206_payload(combined, formatter, widths)
    combined = migrate_antifraz_three_20261206_payload(combined, formatter, widths)
    combined = migrate_biont_four_20261206_payload(combined, formatter, widths)
    combined = migrate_geotrup_izo_20261206_payload(combined, formatter, widths)
    combined = migrate_dromi_triceratop_20261207_payload(combined, formatter, widths)
    combined = migrate_muskarden_anodont_20261211_payload(combined, formatter, widths)
    combined = migrate_serval_anod_20261211_payload(combined, formatter, widths)
    combined = migrate_spat_tsetse_20261211_payload(combined, formatter, widths)
    combined = migrate_paleont_vukeri_20261212_payload(combined, formatter, widths)
    combined = migrate_holoste_onkocerk_20261212_payload(combined, formatter, widths)
    combined = migrate_skafark_20261212_payload(combined, formatter, widths)
    combined = migrate_deer_vine_20261212_payload(combined, formatter, widths)
    combined = migrate_engineer_saccharide_20261212_payload(combined, formatter, widths)
    combined = migrate_tang_twelve_20261212_payload(combined, formatter, widths)
    combined = migrate_kredit_trilobit_20261213_payload(combined, formatter, widths)
    combined = migrate_kredit_audio_20261213_payload(combined, formatter, widths)
    combined = migrate_megateri_20261213_payload(combined, formatter, widths)
    combined = migrate_latir_20261213_payload(combined, formatter, widths)
    combined = migrate_termometr_20261213_payload(combined, formatter, widths)
    combined = migrate_regul_20261213_payload(combined, formatter, widths)
    combined = migrate_venado_20261213_payload(combined, formatter, widths)
    combined = migrate_glacier_20261213_payload(combined, formatter, widths)
    combined = migrate_sequoia_20261213_payload(combined, formatter, widths)
    combined = migrate_grouse_20261214_payload(combined, formatter, widths)
    combined = migrate_meter_20261216_payload(combined, formatter, widths)
    combined = migrate_ephedra_20261216_payload(combined, formatter, widths)
    combined = migrate_anti_20261216_payload(combined, formatter, widths)
    combined = migrate_pouch_20261216_payload(combined, formatter, widths)
    combined = migrate_anti_bio_20261217_payload(combined, formatter, widths)
    combined = migrate_logi_eight_20261217_payload(combined, formatter, widths)
    combined = migrate_gazelle_seven_20261217_payload(combined, formatter, widths)
    combined = migrate_indic_navigation_20261217_payload(combined, formatter, widths)
    combined = migrate_particles_birds_20261217_payload(combined, formatter, widths)
    combined = migrate_wings_birds_20261218_payload(combined, formatter, widths)
    combined = migrate_aircraft_finches_20261218_payload(combined, formatter, widths)
    combined = migrate_grasses_seals_20261219_payload(combined, formatter, widths)
    combined = migrate_anti_alignment_20261219_payload(combined, formatter, widths)
    combined = migrate_particles_poaceae_20261219_payload(combined, formatter, widths)
    combined = migrate_anaerobi_manometr_20261219_payload(combined, formatter, widths)
    combined = migrate_bonvol_five_20261219_payload(combined, formatter, widths)
    combined = migrate_chemistry_ten_20261219_payload(combined, formatter, widths)
    combined = migrate_ortografi_seven_20261220_payload(combined, formatter, widths)
    combined = migrate_antlion_four_20261220_payload(combined, formatter, widths)
    combined = migrate_rhino_six_20261220_payload(combined, formatter, widths)
    combined = migrate_kokolit_four_20261220_payload(combined, formatter, widths)
    combined = migrate_trap_two_20261220_payload(combined, formatter, widths)
    combined = migrate_resin_iz_20261220_payload(combined, formatter, widths)
    combined = migrate_pod_optics_20261220_payload(combined, formatter, widths)
    combined = migrate_but_simpati_20261220_payload(combined, formatter, widths)
    combined = migrate_seed_twelve_20261221_payload(combined, formatter, widths)
    combined = migrate_formi_nine_20261221_payload(combined, formatter, widths)
    combined = migrate_condor_20261221_payload(combined, formatter, widths)
    combined = migrate_raflezi_five_20261224_payload(combined, formatter, widths)
    if write:
        # 大JSONはリポジトリの正規形(改行なし)で保存。
        atomic_json_dump(lp(DATA+KANJI_JSON_NAME), combined)
        print(f"  [{key}] 漢字化JSON書込: ...{KANJI_JSON_NAME}")
    else:
        print(f"  [{key}] 生成のみ(未書込) 全域エントリ {len(combined['全域替换用のリスト(列表)型配列(replacements_final_list)'])}")
    return combined

# JP検証
combined=process('JP', WRITE)
sys.path.insert(0, BASE+APPS['JP'])
from esp_text_replacement_module import orchestrate_comprehensive_esperanto_text_replacement as orch, import_placeholders as imp
DATA=BASE+APPS['JP']+r"\app_data"
ps=imp(lp(DATA+r"\placeholders_skip.txt")); pl=imp(lp(DATA+r"\placeholders_localcapture.txt"))
g_=combined["全域替换用のリスト(列表)型配列(replacements_final_list)"]; l_=combined["局部文字替换用のリスト(列表)型配列(replacements_list_for_localized_string)"]; c_=combined["二文字词根替换用のリスト(列表)型配列(replacements_list_for_2char)"]
def seg(t): return orch(t,ps,l_,pl,g_,c_,FMT)
def plain(t): return re.sub(r'<[^>]+>','',seg(t))

# Function words are intentionally absent from the Kanji dictionary.  The
# elided article must therefore stay as source text while the following word
# remains independently eligible for Kanji conversion.
_elided_probe = seg("l'Dio l’Dio")
if not _elided_probe.startswith("l'") or " l’" not in _elided_probe:
    raise SystemExit(f"Kanji elided-article spelling changed: {_elided_probe!r}")
if re.search(r"<ruby>l['’]", _elided_probe):
    raise SystemExit(f"Kanji elided article was unexpectedly ruby-wrapped: {_elided_probe!r}")
if len(re.findall(r"<ruby>.*?<rt[^>]*>Di</rt></ruby>o", _elided_probe)) != 2:
    raise SystemExit(f"word after Kanji elided article was not converted: {_elided_probe!r}")
print("\n  漢字化検証(漢字本文のみ抽出):")
samples=['La rapida bruna vulpo saltas trans la dormema hundo.',
         'Mi amas vin kaj ŝi konstruas grandan domon.',
         'Datumoj pri nomadoj montras ke ili vojaĝis tra Abu-Dabio.',
         'elektrono','komputilo','internacia','scienco']
for s in samples:
    # rt(ルビ=語根)を除き親文字(漢字)のみ表示して漢字化結果を見る
    h=seg(s)
    kanji_only=re.sub(r'<rt[^>]*>.*?</rt>','',h); kanji_only=re.sub(r'<[^>]+>','',kanji_only)
    print(f"    {s}")
    print(f"      漢字: {kanji_only}")
if WRITE:
    # The generated global table is large.  Release the JP verification graph
    # before building the next language so a three-language run stays bounded.
    del combined, g_, l_, c_, ps, pl, seg, plain
    gc.collect()
    process('ZH', True)
    gc.collect()
    process('KO', True)
    print("\n3アプリ漢字化統合完了")

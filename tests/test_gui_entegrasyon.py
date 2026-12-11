"""GUI entegrasyon testleri (Rol 10): ortak durum, form doğrulama, çıkarım çıktıları,
Minimax / Alfa-Beta sekmesi, bilgili arama (Greedy, A*), Bulanık Mantık sekmesi,
Ajan / PEAS sekmesi (docs/PEAS_ORTAM.md okuyucusu) ve gömülü grafikler (FigureCanvasTkAgg).

Yalnızca standart unittest kullanır. Form testleri gerçek bir Tk penceresi
gerekir (gizli açılır); ekran yoksa bu sınıf atlanır. Grafik testleri matplotlib
kurulu değilse atlanır; matplotlib yokken arayüzün çökmediği ayrıca denenir.
Çıkarım çıktıları gerçek Rol 8 motorundan (src/rules/inference_engine.py) gelir.
"""

import importlib.util
import os
import re
import subprocess
import sys
import tempfile
import time
import unittest

try:
    import tkinter as tk
    from tkinter import ttk
except ImportError as hata:  # tkinter kurulu degilse bu dosyanin tamami atlanir
    raise unittest.SkipTest("tkinter kurulu degil: " + str(hata))

from src.adversarial.comparison import compare_algorithms, get_scenarios
from src.fuzzy.controller import evaluate_fuzzy_triage
from src.gui import ortak_durum as ortak
from src.gui import hasta_girisi_sekmesi as sekme
from src.gui import diger_sekmeler as diger
from src.gui import arama_sekmesi as arama
from src.gui import grafikler
from src.gui import peas_belgesi
from src.rules.inference_engine import evaluate_rule_based_triage
from src.rules.patient_model import PatientData, patient_to_facts
from src.search import hospital_graph
from src.search.informed_search import a_star, greedy_best_first
from src.search.uninformed_search import bfs, dfs, ucs

KOK_KLASOR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def tk_penceresi_ac():
    """Tk penceresini açar. Tk bazen tcl dosyasını geçici olarak okuyamadığı için
    3 kez dener; yine olmazsa (ekran yok gibi) testi atlar."""
    son_hata = None
    for _ in range(3):
        try:
            return tk.Tk()
        except tk.TclError as hata:
            son_hata = hata
            time.sleep(0.3)
    raise unittest.SkipTest("Tk penceresi açılamadı (ekran yok): " + str(son_hata)[:80])


def bolum_satirlari(yazi, baslik_basi):
    """Ekrandaki yazıda baslik_basi ile başlayan ilk satırdan sonraki satırları, ilk boş
    satıra kadar (kırpılmış hâlde) döndürür. Başlık bulunamazsa boş liste döner."""
    satirlar = []
    basladi = False
    for satir in yazi.splitlines():
        if not basladi:
            if satir.startswith(baslik_basi):
                basladi = True
            continue
        if not satir.strip():
            break
        satirlar.append(satir.strip())
    return satirlar


class OrtakDurumTesti(unittest.TestCase):
    """src/gui/ortak_durum.py: kaydetme, okuma ve silme."""

    def setUp(self):
        ortak.hasta_bilgisini_sil()

    def tearDown(self):
        ortak.hasta_bilgisini_sil()

    def test_baslangicta_hasta_yok(self):
        self.assertFalse(ortak.hasta_var_mi())
        self.assertIsNone(ortak.ortak_durum["hasta"])
        self.assertIsNone(ortak.ortak_durum["olgular"])
        self.assertIsNone(ortak.ortak_durum["karar_olgulari"])

    def test_kaydedilen_bilgi_okunur(self):
        hasta = PatientData(age=50)
        olgular = {"age": 50}
        karar = {"decision.review_level": "routine_review"}

        ortak.hasta_bilgisini_kaydet(hasta, olgular, karar)

        self.assertTrue(ortak.hasta_var_mi())
        self.assertIs(ortak.ortak_durum["hasta"], hasta)
        self.assertEqual(ortak.ortak_durum["olgular"], {"age": 50})
        self.assertEqual(
            ortak.ortak_durum["karar_olgulari"],
            {"decision.review_level": "routine_review"},
        )

    def test_silme_her_seyi_temizler(self):
        ortak.hasta_bilgisini_kaydet(PatientData(age=50), {"age": 50}, {})

        ortak.hasta_bilgisini_sil()

        self.assertFalse(ortak.hasta_var_mi())
        self.assertIsNone(ortak.ortak_durum["hasta"])
        self.assertIsNone(ortak.ortak_durum["olgular"])
        self.assertIsNone(ortak.ortak_durum["karar_olgulari"])

    def test_yeni_kayit_eskisinin_ustune_yazar(self):
        ortak.hasta_bilgisini_kaydet(PatientData(age=30), {"age": 30}, {})
        ortak.hasta_bilgisini_kaydet(PatientData(age=80), {"age": 80}, {})

        self.assertEqual(ortak.ortak_durum["olgular"], {"age": 80})
        self.assertEqual(ortak.ortak_durum["hasta"].age, 80)

    def test_bos_karar_olsa_da_hasta_var_sayilir(self):
        # Hiçbir nihai kural sağlanmadıysa karar sözlüğü boştur ama hasta analiz edilmiştir.
        ortak.hasta_bilgisini_kaydet(PatientData(age=30), {"age": 30}, {})

        self.assertTrue(ortak.hasta_var_mi())
        self.assertEqual(ortak.ortak_durum["karar_olgulari"], {})

    def test_silmek_bos_durumda_hata_vermez(self):
        ortak.hasta_bilgisini_sil()
        ortak.hasta_bilgisini_sil()

        self.assertFalse(ortak.hasta_var_mi())


class SayiOkumaTesti(unittest.TestCase):
    """sayi_oku fonksiyonu Tk gerektirmez."""

    def test_tam_sayi_okunur(self):
        self.assertEqual(sekme.sayi_oku("45", "Yaş", "tam"), 45)
        self.assertEqual(sekme.sayi_oku("  45  ", "Yaş", "tam"), 45)

    def test_bos_yazi_bilinmiyor_yani_none(self):
        self.assertIsNone(sekme.sayi_oku("", "Nabız", "tam"))
        self.assertIsNone(sekme.sayi_oku("   ", "Sıcaklık", "ondalik"))

    def test_tam_sayi_alaninda_ondalik_reddedilir(self):
        with self.assertRaisesRegex(ValueError, "Nabız"):
            sekme.sayi_oku("80.5", "Nabız", "tam")

    def test_harf_reddedilir(self):
        with self.assertRaisesRegex(ValueError, "Yaş"):
            sekme.sayi_oku("abc", "Yaş", "tam")
        with self.assertRaisesRegex(ValueError, "CRP"):
            sekme.sayi_oku("abc", "CRP", "ondalik")

    def test_ondalikta_nokta_ve_virgul_kabul_edilir(self):
        self.assertEqual(sekme.sayi_oku("37.2", "Sıcaklık", "ondalik"), 37.2)
        self.assertEqual(sekme.sayi_oku("37,2", "Sıcaklık", "ondalik"), 37.2)

    def test_ondalik_alanda_tam_sayi_float_olur(self):
        sonuc = sekme.sayi_oku("110", "Glukoz", "ondalik")
        self.assertEqual(sonuc, 110.0)
        self.assertIsInstance(sonuc, float)


class FormTesti(unittest.TestCase):
    """Hasta Girişi sekmesi: form doğrulama, hata durumları ve gerçek çıkarım çıktıları."""

    @classmethod
    def setUpClass(cls):
        cls.pencere = tk_penceresi_ac()
        cls.pencere.withdraw()
        cls.notebook = ttk.Notebook(cls.pencere)
        sekme.hasta_girisi_sekmesi_olustur(cls.notebook)

    @classmethod
    def tearDownClass(cls):
        cls.pencere.destroy()

    def setUp(self):
        sekme.temizle()

    def tearDown(self):
        ortak.hasta_bilgisini_sil()

    # --- yardımcılar ---

    def doldur(self, **alanlar):
        """Forma değer yazar. Seçim kutuları için .set, diğerleri için insert kullanır."""
        for anahtar in alanlar:
            if anahtar in ("chest_pain", "troponin_positive"):
                sekme.giris_kutulari[anahtar].set(alanlar[anahtar])
            else:
                sekme.giris_kutulari[anahtar].insert(0, str(alanlar[anahtar]))

    def rapor_oku(self):
        return sekme.sonuc_kutusu.get("1.0", "end")

    def durum_oku(self):
        return str(sekme.durum_etiketi.cget("text"))

    # --- form doğrulama: hasta_olustur ---

    def test_tam_form_hastaya_donusur(self):
        self.doldur(
            age=70, temperature="38,6", heart_rate=112, systolic_bp=128,
            diastolic_bp=82, pain_level=4, glucose=110, crp=24,
            chest_pain="Hayır", troponin_positive="Negatif",
        )

        hasta = sekme.hasta_olustur()

        self.assertIsInstance(hasta, PatientData)
        self.assertEqual(hasta.age, 70)
        self.assertEqual(hasta.temperature, 38.6)
        self.assertEqual(hasta.heart_rate, 112)
        self.assertEqual(hasta.systolic_bp, 128)
        self.assertEqual(hasta.diastolic_bp, 82)
        self.assertEqual(hasta.pain_level, 4)
        self.assertIs(hasta.chest_pain, False)
        self.assertEqual(
            hasta.lab_results,
            {"glucose": 110.0, "crp": 24.0, "troponin_positive": False},
        )

    def test_sadece_yas_girilirse_digerleri_bilinmiyor_olur(self):
        self.doldur(age=30)

        hasta = sekme.hasta_olustur()

        self.assertEqual(hasta.age, 30)
        self.assertIsNone(hasta.temperature)
        self.assertIsNone(hasta.heart_rate)
        self.assertIsNone(hasta.systolic_bp)
        self.assertIsNone(hasta.diastolic_bp)
        self.assertIsNone(hasta.pain_level)
        self.assertIsNone(hasta.chest_pain)
        self.assertEqual(hasta.lab_results, {})

    def test_yas_zorunludur(self):
        self.doldur(temperature=37)

        with self.assertRaisesRegex(ValueError, "Yaş"):
            sekme.hasta_olustur()

    def test_gogus_agrisi_secenekleri(self):
        self.doldur(age=40, chest_pain="Evet")
        self.assertIs(sekme.hasta_olustur().chest_pain, True)

        sekme.giris_kutulari["chest_pain"].set("Hayır")
        self.assertIs(sekme.hasta_olustur().chest_pain, False)

        sekme.giris_kutulari["chest_pain"].set("Bilinmiyor")
        self.assertIsNone(sekme.hasta_olustur().chest_pain)

    def test_troponin_secenekleri(self):
        self.doldur(age=40, troponin_positive="Pozitif")
        self.assertIs(sekme.hasta_olustur().lab_results["troponin_positive"], True)

        sekme.giris_kutulari["troponin_positive"].set("Negatif")
        self.assertIs(sekme.hasta_olustur().lab_results["troponin_positive"], False)

        # Bilinmiyorsa tahlil sözlüğüne hiç girmez.
        sekme.giris_kutulari["troponin_positive"].set("Bilinmiyor")
        self.assertNotIn("troponin_positive", sekme.hasta_olustur().lab_results)

    def test_girilmeyen_tahliller_sozlukte_yoktur(self):
        self.doldur(age=40, crp=12)

        self.assertEqual(sekme.hasta_olustur().lab_results, {"crp": 12.0})

    def test_gecersiz_sayi_hata_verir(self):
        self.doldur(age="abc")

        with self.assertRaisesRegex(ValueError, "Yaş"):
            sekme.hasta_olustur()

    def test_aralik_disi_deger_hasta_modeli_tarafindan_reddedilir(self):
        self.doldur(age=200)

        with self.assertRaisesRegex(ValueError, "age"):
            sekme.hasta_olustur()

    def test_sistolik_diyastolikten_buyuk_olmalidir(self):
        self.doldur(age=40, systolic_bp=80, diastolic_bp=90)

        with self.assertRaisesRegex(ValueError, "systolic_bp"):
            sekme.hasta_olustur()

    # --- analiz_et: hata durumları ---

    def test_hatali_formda_analiz_hata_gosterir_ve_hasta_kaydetmez(self):
        self.doldur(age="abc")

        sekme.analiz_et()

        self.assertTrue(self.durum_oku().startswith("Hata:"))
        self.assertIn("Yaş", self.durum_oku())
        self.assertEqual(self.rapor_oku().strip(), "")
        self.assertFalse(ortak.hasta_var_mi())

    def test_bos_formda_analiz_yas_hatasi_verir(self):
        sekme.analiz_et()

        self.assertIn("zorunlu", self.durum_oku())
        self.assertFalse(ortak.hasta_var_mi())

    def test_tansiyon_hatasi_ekranda_gorunur(self):
        self.doldur(age=40, systolic_bp=80, diastolic_bp=90)

        sekme.analiz_et()

        self.assertTrue(self.durum_oku().startswith("Hata:"))
        self.assertIn("systolic_bp", self.durum_oku())

    # --- analiz_et: gerçek çıkarım motoru ---

    def test_ates_nabiz_crp_oncelikli_inceleme_uretir(self):
        self.doldur(
            age=70, temperature="38,6", heart_rate=112, systolic_bp=128,
            diastolic_bp=82, pain_level=4, glucose=110, crp=24,
            chest_pain="Hayır", troponin_positive="Negatif",
        )

        sekme.analiz_et()

        rapor = self.rapor_oku()
        self.assertTrue(self.durum_oku().startswith("Analiz tamamlandı"))
        # Ara olgular zincirleme ile üretilmiştir.
        self.assertIn("risk.fever: True", rapor)
        self.assertIn("risk.combined_inflammation: True", rapor)
        # Adım adım açıklama gerçek kurallardan gelir.
        self.assertIn("=== ÇIKARIM SÜRECİ ===", rapor)
        self.assertIn("Adım 5: R014", rapor)
        self.assertIn("R017", rapor)
        self.assertIn("=== KURAL BAĞIMLILIKLARI ===", rapor)
        self.assertIn("risk.fever <- R002", rapor)
        self.assertIn("İnceleme düzeyi: Öncelikli inceleme adayı", rapor)
        self.assertNotIn("ÖRNEK VERİ", rapor)

    def test_karar_ortak_duruma_aktarilir(self):
        self.doldur(
            age=70, temperature="38,6", heart_rate=112, crp=24,
            chest_pain="Hayır",
        )

        sekme.analiz_et()

        self.assertTrue(ortak.hasta_var_mi())
        karar = ortak.ortak_durum["karar_olgulari"]
        self.assertEqual(karar["decision.review_level"], "priority_review")
        self.assertEqual(karar.get("indicator.inflammatory_pattern"), "present")
        self.assertEqual(ortak.ortak_durum["olgular"]["age"], 70)
        self.assertEqual(ortak.ortak_durum["olgular"]["lab.crp"], 24.0)
        self.assertEqual(ortak.ortak_durum["hasta"].heart_rate, 112)

    def test_cikti_hastanin_degerlerine_gore_degisir(self):
        self.doldur(age=55, chest_pain="Evet", troponin_positive="Pozitif")
        sekme.analiz_et()
        gogus_raporu = self.rapor_oku()

        self.assertIn("R018", gogus_raporu)
        self.assertIn("risk.chest_lab_combination: True", gogus_raporu)
        self.assertNotIn("R017", gogus_raporu)

        sekme.temizle()
        self.doldur(age=70, temperature="38,6", heart_rate=112, crp=24)
        sekme.analiz_et()
        ates_raporu = self.rapor_oku()

        self.assertIn("R017", ates_raporu)
        self.assertNotIn("R018", ates_raporu)

    def test_cakisan_kararda_dusuk_oncelikli_kural_elenir(self):
        # R019 (öncelikli, 90) ile R020 (rutin, 10) aynı hastada birlikte sağlanır.
        self.doldur(
            age=70, temperature=37, heart_rate=80, systolic_bp=85,
            diastolic_bp=60, pain_level=2, chest_pain="Hayır",
        )

        sekme.analiz_et()

        rapor = self.rapor_oku()
        self.assertIn("Elenen kural: R020", rapor)
        self.assertIn("Elendi çünkü seçilen kuralın önceliği daha yüksektir.", rapor)
        self.assertIn("Kazanan kural: R019", rapor)
        self.assertEqual(
            ortak.ortak_durum["karar_olgulari"]["decision.review_level"],
            "priority_review",
        )

    def test_rutin_inceleme_adayi(self):
        self.doldur(
            age=30, temperature=36.8, heart_rate=72, pain_level=1,
            chest_pain="Hayır",
        )

        sekme.analiz_et()

        self.assertEqual(
            ortak.ortak_durum["karar_olgulari"],
            {"decision.review_level": "routine_review"},
        )
        self.assertIn("İnceleme düzeyi: Rutin inceleme adayı", self.rapor_oku())

    def test_karar_uretilemezse_ekran_bunu_soyler(self):
        self.doldur(age=30)

        sekme.analiz_et()

        rapor = self.rapor_oku()
        self.assertIn("Hiçbir ara olgu üretilmedi", rapor)
        self.assertIn("Herhangi bir nihai karar üretilemedi", rapor)
        self.assertIn("İnceleme düzeyi üretilemedi", rapor)
        # Karar olmasa da hasta analiz edilmiştir ve diğer sekmelere aktarılır.
        self.assertTrue(ortak.hasta_var_mi())
        self.assertEqual(ortak.ortak_durum["karar_olgulari"], {})

    # --- temizle ve örnek hasta ---

    def test_temizle_form_rapor_ve_ortak_durumu_siler(self):
        self.doldur(age=70, temperature="38,6", heart_rate=112, crp=24, chest_pain="Evet")
        sekme.analiz_et()
        self.assertTrue(ortak.hasta_var_mi())

        sekme.temizle()

        self.assertEqual(sekme.giris_kutulari["age"].get(), "")
        self.assertEqual(sekme.giris_kutulari["crp"].get(), "")
        self.assertEqual(sekme.giris_kutulari["chest_pain"].get(), "Bilinmiyor")
        self.assertEqual(sekme.giris_kutulari["troponin_positive"].get(), "Bilinmiyor")
        self.assertEqual(self.rapor_oku().strip(), "")
        self.assertEqual(self.durum_oku(), "")
        self.assertFalse(ortak.hasta_var_mi())

    def test_ornek_hasta_gecerlidir_ve_analiz_edilir(self):
        sekme.ornek_hasta_doldur()

        sekme.analiz_et()

        self.assertTrue(self.durum_oku().startswith("Analiz tamamlandı"))
        karar = ortak.ortak_durum["karar_olgulari"]
        self.assertEqual(karar["decision.review_level"], "priority_review")
        self.assertEqual(karar.get("indicator.inflammatory_pattern"), "present")

    def test_rapor_salt_okunurdur(self):
        sekme.ornek_hasta_doldur()
        sekme.analiz_et()

        self.assertEqual(str(sekme.sonuc_kutusu.cget("state")), "disabled")

    # --- risk göstergeleri (indicator.* = present) ---

    GOSTERGE_BASLIGI = "=== RİSK GÖSTERGELERİ"

    def test_yas_ve_dusuk_tansiyon_senaryosunda_karar_ve_present_gosterge(self):
        self.doldur(
            age=70, temperature=37, heart_rate=80, systolic_bp=85,
            diastolic_bp=70, pain_level=2, chest_pain="Hayır",
        )

        sekme.analiz_et()

        rapor = self.rapor_oku()
        self.assertIn("decision.review_level = priority_review", rapor)
        self.assertIn("İnceleme düzeyi: Öncelikli inceleme adayı", rapor)
        gostergeler = bolum_satirlari(rapor, self.GOSTERGE_BASLIGI)
        self.assertIn("- age_low_bp_pattern = present", gostergeler)
        self.assertTrue(any(satir.startswith("R023 - ") for satir in gostergeler))
        self.assertEqual(
            ortak.ortak_durum["karar_olgulari"],
            {
                "decision.review_level": "priority_review",
                "indicator.age_low_bp_pattern": "present",
            },
        )
        # Ortak durumdaki olgular yalnızca başlangıç olgularıdır; ara olgular karışmaz.
        self.assertEqual(
            ortak.ortak_durum["olgular"], patient_to_facts(ortak.ortak_durum["hasta"])
        )

    def test_present_gosterge_yoksa_bilgi_satiri_yazar(self):
        self.doldur(age=30)

        sekme.analiz_et()

        self.assertEqual(
            bolum_satirlari(self.rapor_oku(), self.GOSTERGE_BASLIGI),
            ["Present durumunda risk göstergesi yok."],
        )

    def test_birden_fazla_present_gosterge_gercek_modulle_ayni_listelenir(self):
        self.doldur(
            age=70, temperature=39, heart_rate=110, systolic_bp=85, crp=24,
            chest_pain="Evet", troponin_positive="Pozitif",
        )

        sekme.analiz_et()

        gercek = evaluate_rule_based_triage(ortak.ortak_durum["hasta"])
        beklenen = []
        for olgu_adi, deger in gercek["final_result"]["decision"]["facts"].items():
            if olgu_adi.startswith("indicator.") and deger == "present":
                beklenen.append("- " + olgu_adi[len("indicator."):] + " = present")
        gostergeler = bolum_satirlari(self.rapor_oku(), self.GOSTERGE_BASLIGI)
        listelenen = [satir for satir in gostergeler if satir.startswith("- ")]
        self.assertEqual(len(beklenen), 3)
        self.assertEqual(listelenen, beklenen)

    def test_yalnizca_present_durumundaki_gostergeler_satira_doner(self):
        kural = {"id": "R999", "name": "Deneme kuralı"}
        karar = {
            "facts": {
                "decision.review_level": "priority_review",
                "indicator.var_olan": "present",
                "indicator.olmayan": "absent",
            },
            "winners": {"indicator.var_olan": kural},
        }

        satirlar = sekme.present_gosterge_satirlari(karar)

        self.assertEqual(satirlar, ["  - var_olan = present", "      R999 - Deneme kuralı"])


class MinimaxSekmesiTesti(unittest.TestCase):
    """Minimax / Alfa-Beta sekmesi: gerçek src/adversarial/ modülünün çıktıları."""

    @classmethod
    def setUpClass(cls):
        cls.pencere = tk_penceresi_ac()
        cls.pencere.withdraw()
        cls.notebook = ttk.Notebook(cls.pencere)
        diger.minimax_sekmesi_olustur(cls.notebook)

    @classmethod
    def tearDownClass(cls):
        cls.pencere.destroy()

    def calistir(self, senaryo, derinlik):
        """Kutuları seçip düğmenin fonksiyonunu çalıştırır, ekrandaki yazıyı döndürür."""
        diger.minimax_kutulari["senaryo"].set(senaryo)
        diger.minimax_kutulari["derinlik"].set(derinlik)
        diger.minimax_karsilastir()
        return diger.minimax_sonuc_kutusu.get("1.0", "end")

    def test_minimax_sahte_modul_yerine_gercek_modulu_kullanir(self):
        self.assertIs(diger.compare_algorithms, compare_algorithms)

    def test_senaryo_kutusu_gercek_senaryolari_listeler(self):
        # Sabit senaryoların başında, Hasta Girişi'nden gelen hasta senaryosu durur.
        self.assertEqual(
            list(diger.minimax_kutulari["senaryo"]["values"]),
            [diger.HASTA_SENARYOSU] + list(get_scenarios()),
        )

    def test_sonuc_gercek_karsilastirma_ile_ayni(self):
        senaryo = "Örnek (4 yatak, 3+3 hasta)"
        gercek = compare_algorithms(get_scenarios()[senaryo], 20)

        sonuc = diger.minimax_sonucu_olustur(senaryo, 20)

        self.assertEqual(sonuc["senaryo"], senaryo)
        self.assertEqual(sonuc["derinlik_siniri"], 20)
        self.assertEqual(sonuc["minimax"]["en_iyi_hamle"], gercek["minimax"]["best_move"])
        self.assertEqual(sonuc["minimax"]["deger"], gercek["minimax"]["value"])
        self.assertEqual(sonuc["minimax"]["gezilen_dugum"], gercek["minimax"]["visited_nodes"])
        self.assertEqual(sonuc["alfa_beta"]["gezilen_dugum"], gercek["alpha_beta"]["visited_nodes"])
        self.assertEqual(sonuc["alfa_beta"]["kesme_sayisi"], gercek["cutoffs"])
        self.assertEqual(sonuc["budanan_dugum"], gercek["pruned_nodes"])
        self.assertEqual(sonuc["tasarruf_yuzde"], gercek["savings_percent"])

    def test_alfa_beta_ayni_karari_daha_az_dugumle_verir(self):
        for senaryo in get_scenarios():
            for derinlik in (2, 20):
                with self.subTest(senaryo=senaryo, derinlik=derinlik):
                    sonuc = diger.minimax_sonucu_olustur(senaryo, derinlik)
                    self.assertTrue(sonuc["ayni_karar_mi"])
                    self.assertEqual(sonuc["minimax"]["en_iyi_hamle"], sonuc["alfa_beta"]["en_iyi_hamle"])
                    self.assertEqual(sonuc["minimax"]["deger"], sonuc["alfa_beta"]["deger"])
                    self.assertLessEqual(
                        sonuc["alfa_beta"]["gezilen_dugum"], sonuc["minimax"]["gezilen_dugum"]
                    )
                    self.assertEqual(
                        sonuc["budanan_dugum"],
                        sonuc["minimax"]["gezilen_dugum"] - sonuc["alfa_beta"]["gezilen_dugum"],
                    )

    def test_derinlik_degisince_gezilen_dugum_degisir(self):
        senaryo = "Orta (6 yatak, 4+4 hasta)"
        sig = diger.minimax_sonucu_olustur(senaryo, 2)
        derin = diger.minimax_sonucu_olustur(senaryo, 20)

        self.assertLess(sig["minimax"]["gezilen_dugum"], derin["minimax"]["gezilen_dugum"])

    def test_dugme_okunakli_sonucu_ekrana_yazar(self):
        yazi = self.calistir("Örnek (4 yatak, 3+3 hasta)", "4")

        self.assertIn("minimax:", yazi)
        self.assertIn("alfa_beta:", yazi)
        self.assertIn("gezilen_dugum:", yazi)
        self.assertIn("kesme_sayisi:", yazi)
        self.assertIn("derinlik_siniri: 4", yazi)
        self.assertNotIn("ornek_veri", yazi)

    def test_dugme_senaryo_degisince_cikti_degisir(self):
        ornek = self.calistir("Örnek (4 yatak, 3+3 hasta)", "20")
        buyuk = self.calistir("Büyük (8 yatak, 5+5 hasta)", "20")

        self.assertNotEqual(ornek, buyuk)
        self.assertIn("Büyük (8 yatak, 5+5 hasta)", buyuk)

    def test_gecersiz_derinlik_yazisi_hata_gosterir(self):
        yazi = self.calistir("Örnek (4 yatak, 3+3 hasta)", "abc")

        self.assertTrue(yazi.startswith("Hata:"))

    def test_negatif_derinlik_hata_gosterir(self):
        yazi = self.calistir("Örnek (4 yatak, 3+3 hasta)", "-1")

        self.assertTrue(yazi.startswith("Hata:"))

    def test_bilinmeyen_senaryo_hata_gosterir(self):
        yazi = self.calistir("Olmayan senaryo", "2")

        self.assertTrue(yazi.startswith("Hata:"))

    def test_sonuc_kutusu_salt_okunurdur(self):
        self.calistir("Örnek (4 yatak, 3+3 hasta)", "2")

        self.assertEqual(str(diger.minimax_sonuc_kutusu.cget("state")), "disabled")


class AramaSekmesiTesti(unittest.TestCase):
    """Arama sekmesi: BFS, DFS, UCS ve bilgili arama (Greedy, A*)."""

    @classmethod
    def setUpClass(cls):
        cls.pencere = tk_penceresi_ac()
        cls.pencere.withdraw()
        cls.notebook = ttk.Notebook(cls.pencere)
        arama.arama_sekmesi_olustur(cls.notebook)

    @classmethod
    def tearDownClass(cls):
        cls.pencere.destroy()

    def calistir(self, algoritma, sezgisel="manhattan", baslangic="ACIL", hedef="LAB"):
        arama.arama_kutulari["baslangic"].set(baslangic)
        arama.arama_kutulari["hedef"].set(hedef)
        arama.arama_kutulari["algoritma"].set(algoritma)
        arama.arama_kutulari["sezgisel"].set(sezgisel)
        arama.aramayi_calistir()
        return arama.sonuc_kutusu.get("1.0", "end")

    def test_algoritma_listesi_bilgili_aramayi_icerir(self):
        secenekler = list(arama.arama_kutulari["algoritma"]["values"])

        self.assertEqual(secenekler, ["BFS", "DFS", "UCS", "Greedy", "A*"])

    def test_sezgisel_secenekleri(self):
        self.assertEqual(
            list(arama.arama_kutulari["sezgisel"]["values"]), ["manhattan", "sld"]
        )

    def test_a_yildiz_manhattan_en_kisa_rotayi_bulur(self):
        yazi = self.calistir("A*", "manhattan")

        self.assertIn("algorithm: A* (manhattan)", yazi)
        self.assertIn("found: True", yazi)
        self.assertIn("total_cost: 60", yazi)

    def test_a_yildiz_sld_en_kisa_rotayi_bulur(self):
        yazi = self.calistir("A*", "sld")

        self.assertIn("algorithm: A* (sld)", yazi)
        self.assertIn("total_cost: 60", yazi)

    def test_a_yildiz_ucs_ile_ayni_maliyeti_verir(self):
        a_yildiz = self.calistir("A*")
        ucs_yazisi = self.calistir("UCS")

        self.assertIn("total_cost: 60", a_yildiz)
        self.assertIn("total_cost: 60", ucs_yazisi)

    def test_greedy_rota_bulur_ama_optimal_olmayabilir(self):
        yazi = self.calistir("Greedy", "manhattan")

        self.assertIn("algorithm: Greedy Best-First (manhattan)", yazi)
        self.assertIn("found: True", yazi)
        self.assertIn("total_cost: 85", yazi)

    def test_sezgisel_secimi_cikti_basligini_degistirir(self):
        manhattan = self.calistir("Greedy", "manhattan")
        sld = self.calistir("Greedy", "sld")

        self.assertIn("(manhattan)", manhattan)
        self.assertIn("(sld)", sld)

    def test_eski_algoritmalar_sezgisel_secimden_etkilenmez(self):
        bfs_yazisi = self.calistir("BFS", "sld")

        self.assertIn("algorithm: BFS", bfs_yazisi)
        self.assertNotIn("(sld)", bfs_yazisi)

    def test_gecersiz_dugum_hata_gosterir(self):
        yazi = self.calistir("A*", baslangic="YOK")

        self.assertTrue(yazi.startswith("Hata:"))

    def test_arama_ana_grafi_degistirmez(self):
        onceki = {d: dict(k) for d, k in hospital_graph.graph.items()}

        self.calistir("A*")
        self.calistir("Greedy")

        self.assertEqual(hospital_graph.graph, onceki)


class BulanikSekmesiTesti(unittest.TestCase):
    """Bulanık Mantık sekmesi: gerçek src/fuzzy/ modülü (evaluate_fuzzy_triage)."""

    @classmethod
    def setUpClass(cls):
        cls.pencere = tk_penceresi_ac()
        cls.pencere.withdraw()
        cls.notebook = ttk.Notebook(cls.pencere)
        diger.bulanik_sekmesi_olustur(cls.notebook)

    @classmethod
    def tearDownClass(cls):
        cls.pencere.destroy()

    def setUp(self):
        ortak.hasta_bilgisini_sil()

    def tearDown(self):
        ortak.hasta_bilgisini_sil()

    def calistir(self, hasta=None, karar=None):
        """Hastayı ortak duruma yazar (None ise boş bırakır), düğmeye basar, yazıyı döndürür."""
        if hasta is not None:
            ortak.hasta_bilgisini_kaydet(hasta, {"age": hasta.age}, karar or {})
        diger.bulanik_mantigi_calistir()
        return diger.bulanik_sonuc_kutusu.get("1.0", "end")

    def test_bulanik_sahte_modul_yerine_gercek_modulu_kullanir(self):
        self.assertIs(diger.evaluate_fuzzy_triage, evaluate_fuzzy_triage)

    def test_hasta_yokken_uyari_gosterir(self):
        yazi = self.calistir()

        self.assertIn("Henüz hasta bilgisi yok", yazi)
        self.assertIn("Analiz Et", yazi)
        self.assertNotIn("BULANIK TRİYAJ SONUCU", yazi)

    def test_tam_vital_degerlerle_gercek_sonucu_gosterir(self):
        hasta = PatientData(age=50, temperature=39.5, heart_rate=120, systolic_bp=85, pain_level=8)
        gercek = evaluate_fuzzy_triage(hasta)

        yazi = self.calistir(hasta, {"decision.review_level": "urgent_review"})

        self.assertEqual(gercek["urgency_level"], "critical")
        self.assertEqual(gercek["missing_inputs"], [])
        self.assertIn("Aciliyet seviyesi: Kritik (critical)", yazi)
        self.assertIn("Aciliyet skoru: " + str(gercek["urgency_score"]) + " / 100", yazi)
        self.assertIn("Kural tabanlı karar (karşılaştırma): urgent_review", yazi)
        aktif_satirlar = bolum_satirlari(yazi, "=== AKTİF ÜYELİK DERECELERİ")
        for alan, dereceler in gercek["memberships"].items():
            for terim, derece in dereceler.items():
                if derece > 0:
                    self.assertIn(terim + ": " + str(derece), aktif_satirlar)
        for kural in gercek["fired_rules"]:
            self.assertIn(str(kural["id"]), yazi)
        self.assertNotIn("Karar üretilemedi", yazi)

    def test_eksik_olcumde_yetersiz_veri_ve_eksik_alanlari_listeler(self):
        hasta = PatientData(age=50, temperature=36.8)
        gercek = evaluate_fuzzy_triage(hasta)

        yazi = self.calistir(hasta)

        self.assertEqual(gercek["urgency_level"], "insufficient_data")
        self.assertEqual(gercek["missing_inputs"], ["heart_rate", "systolic_bp", "pain_level"])
        self.assertIn("Aciliyet seviyesi: Yetersiz veri (insufficient_data)", yazi)
        self.assertIn("Aciliyet skoru: hesaplanamadı", yazi)
        self.assertIn("Karar üretilemedi", yazi)
        self.assertIn("Eksik ölçümler", yazi)
        for alan in gercek["missing_inputs"]:
            self.assertIn("(" + alan + ")", yazi)
        self.assertIn("Nabız (heart_rate)", yazi)
        # Girilen ölçüm eksik listesinde değil, hesaba katılanlarda görünür.
        eksik_bolumu = yazi.split("Eksik ölçümler")[1].split("HESABA KATILAN")[0]
        self.assertNotIn("temperature", eksik_bolumu)
        self.assertIn("Vücut sıcaklığı (temperature)", yazi)

    def test_kismi_olcumle_karar_varsa_eksikler_ayrica_gosterilir(self):
        hasta = PatientData(age=50, pain_level=5)
        gercek = evaluate_fuzzy_triage(hasta)

        yazi = self.calistir(hasta)

        self.assertNotEqual(gercek["urgency_level"], "insufficient_data")
        self.assertIn("Aciliyet skoru: " + str(gercek["urgency_score"]) + " / 100", yazi)
        self.assertIn("EKSİK ÖLÇÜMLER", yazi)
        self.assertIn("Sistolik tansiyon (systolic_bp)", yazi)

    def test_sifir_uyelik_dereceleri_gosterilmez_yalnizca_aktifler_listelenir(self):
        hasta = PatientData(age=50, temperature=39.5, heart_rate=120, systolic_bp=85, pain_level=8)
        gercek = evaluate_fuzzy_triage(hasta)

        satirlar = bolum_satirlari(self.calistir(hasta), "=== AKTİF ÜYELİK DERECELERİ")

        # Beklenen ekran: her ölçüm için yalnızca 0'dan büyük terimler, sırası korunarak.
        beklenen = []
        sifir_sayisi = 0
        for alan, dereceler in gercek["memberships"].items():
            alan_satirlari = []
            for terim, derece in dereceler.items():
                if derece > 0:
                    alan_satirlari.append(terim + ": " + str(derece))
                else:
                    sifir_sayisi += 1
            if alan_satirlari:
                beklenen.append(alan + ":")
                beklenen.extend(alan_satirlari)

        self.assertGreater(sifir_sayisi, 0)  # gerçek çıktıda filtrelenecek sıfırlar var
        self.assertEqual(satirlar, beklenen)
        for satir in satirlar:
            self.assertFalse(satir.endswith(": 0.0"), satir)

    def test_tum_uyelik_dereceleri_sifirsa_bilgi_satiri_yazar(self):
        sonuc = {
            "urgency_score": None,
            "urgency_level": "insufficient_data",
            "memberships": {"temperature": {"hipotermi": 0.0, "normal": 0.0}},
            "fired_rules": [],
            "used_inputs": ["temperature"],
            "missing_inputs": [],
        }
        bilgi_satiri = ["- Aktif üyelik derecesi yok (tüm dereceler 0)."]

        yazi = diger.bulanik_sonuc_yazisi_olustur(sonuc, "yok")

        self.assertEqual(diger.aktif_uyelikleri_ayikla(sonuc["memberships"]), {})
        self.assertEqual(bolum_satirlari(yazi, "=== AKTİF ÜYELİK DERECELERİ"), bilgi_satiri)
        # Hiç vital ölçülmemiş hastada da (üyelik sözlüğü boş) aynı bilgi satırı görünür.
        bos_hasta_yazisi = self.calistir(PatientData(age=50))
        self.assertEqual(bolum_satirlari(bos_hasta_yazisi, "=== AKTİF ÜYELİK DERECELERİ"), bilgi_satiri)

    def test_sonuc_kutusu_salt_okunurdur(self):
        self.calistir(PatientData(age=50, temperature=36.8))

        self.assertEqual(str(diger.bulanik_sonuc_kutusu.cget("state")), "disabled")


ORNEK_PEAS_BELGESI = """# Deneme belgesi

## 1. PEAS Analizi — Deneme Ajanı

| Boyut | Tanım |
|---|---|
| **P — Başarı Ölçütü** | Deneme başarı ölçütü. |
| **E — Ortam** | Deneme ortamı. |
| **A — Eyleyiciler** | Deneme eyleyicisi. |
| **S — Sensörler** | Deneme sensörü. |

## 2. Ortam Karakterizasyonu

| Ortam Özelliği | Sınıflandırma |
|---|---|
| **Gözlemlenebilirlik** | **Tam.** Deneme gerekçesi. |

## 4. Karar Zinciri

```
[Modül 9] Deneme adımı   → deneme çıktısı
```
"""


def gecici_belge_yaz(klasor, icerik):
    """Geçici klasöre PEAS biçiminde bir Markdown dosyası yazıp yolunu döndürür."""
    yol = os.path.join(klasor, "PEAS_DENEME.md")
    with open(yol, "w", encoding="utf-8") as dosya:
        dosya.write(icerik)
    return yol


class PeasBelgesiTesti(unittest.TestCase):
    """src/gui/peas_belgesi.py: docs/PEAS_ORTAM.md okuyucusu (Tk gerekmez).

    Gerçek belgenin metni zamanla değişebileceği için ona karşı yalnızca yapısal
    kontroller yapılır (boş olmama). Birebir içerik ve tam liste kontrolleri yalnızca
    geçici ORNEK_PEAS_BELGESI ile yapılır.
    """

    @classmethod
    def setUpClass(cls):
        cls.bilgi = peas_belgesi.peas_bilgisini_oku()

    def test_varsayilan_yol_docs_klasorundeki_belgedir(self):
        yol = peas_belgesi.PEAS_BELGE_YOLU

        self.assertEqual(os.path.basename(yol), "PEAS_ORTAM.md")
        self.assertEqual(os.path.basename(os.path.dirname(yol)), "docs")
        self.assertTrue(os.path.isfile(yol))

    def test_gercek_belgede_ajan_adi_bos_degil(self):
        self.assertTrue(self.bilgi["ajan"].strip())

    def test_gercek_belgede_dort_peas_boyutu_bos_degil(self):
        for harf in ("P", "E", "A", "S"):
            with self.subTest(boyut=harf):
                self.assertIn(harf, self.bilgi["peas"])
                self.assertTrue(self.bilgi["peas"][harf]["ad"].strip())
                self.assertTrue(self.bilgi["peas"][harf]["tanim"].strip())

    def test_gercek_belgede_ortam_ozellikleri_bos_degil(self):
        self.assertGreater(len(self.bilgi["ortam_ozellikleri"]), 0)

    def test_gercek_belgede_karar_zinciri_bos_degil(self):
        self.assertGreater(len(self.bilgi["karar_zinciri"]), 0)

    def test_ornek_belgenin_icerigi_birebir_okunur(self):
        with tempfile.TemporaryDirectory() as klasor:
            yol = gecici_belge_yaz(klasor, ORNEK_PEAS_BELGESI)
            bilgi = peas_belgesi.peas_bilgisini_oku(yol)

        self.assertEqual(bilgi["kaynak"], yol)
        self.assertEqual(bilgi["ajan"], "Deneme Ajanı")
        self.assertEqual(
            bilgi["peas"],
            {
                "P": {"ad": "P — Başarı Ölçütü", "tanim": "Deneme başarı ölçütü."},
                "E": {"ad": "E — Ortam", "tanim": "Deneme ortamı."},
                "A": {"ad": "A — Eyleyiciler", "tanim": "Deneme eyleyicisi."},
                "S": {"ad": "S — Sensörler", "tanim": "Deneme sensörü."},
            },
        )
        self.assertEqual(bilgi["ortam_ozellikleri"], [("Gözlemlenebilirlik", "Tam. Deneme gerekçesi.")])
        self.assertEqual(bilgi["karar_zinciri"], ["[Modül 9] Deneme adımı → deneme çıktısı"])

    def test_kalin_isaretleri_silinir_tek_yildiz_korunur(self):
        temiz = peas_belgesi.kalin_yaziyi_temizle("**Kalın başlık** ve A* ile bulunan rota")

        self.assertEqual(temiz, "Kalın başlık ve A* ile bulunan rota")
        self.assertNotIn("**", temiz)
        self.assertIn("A*", temiz)
        # Tablo satırından okunurken de "A*" bozulmadan kalır.
        tablo = peas_belgesi.tablo_satirlarini_ayikla(
            ["| Boyut | Tanım |", "|---|---|", "| **A — Eyleyiciler** | **Rota** A* ile bulunur. |"]
        )
        self.assertEqual(tablo, [("A — Eyleyiciler", "Rota A* ile bulunur.")])

    def test_olmayan_dosya_oserror_verir(self):
        with tempfile.TemporaryDirectory() as klasor:
            with self.assertRaises(OSError):
                peas_belgesi.peas_bilgisini_oku(os.path.join(klasor, "yok.md"))

    def test_peas_bolumu_olmayan_belge_valueerror_verir(self):
        with tempfile.TemporaryDirectory() as klasor:
            yol = gecici_belge_yaz(klasor, "# Boş belge\n\n## 2. Ortam\n")
            with self.assertRaises(ValueError):
                peas_belgesi.peas_bilgisini_oku(yol)

    def test_eksik_peas_boyutu_valueerror_verir(self):
        eksik = ORNEK_PEAS_BELGESI.replace("| **S — Sensörler** | Deneme sensörü. |\n", "")
        with tempfile.TemporaryDirectory() as klasor:
            with self.assertRaises(ValueError):
                peas_belgesi.peas_bilgisini_oku(gecici_belge_yaz(klasor, eksik))


class AjanSekmesiTesti(unittest.TestCase):
    """Ajan / PEAS sekmesi: belgedeki PEAS + ortak durumdaki hasta."""

    @classmethod
    def setUpClass(cls):
        ortak.hasta_bilgisini_sil()
        cls.pencere = tk_penceresi_ac()
        cls.pencere.withdraw()
        cls.notebook = ttk.Notebook(cls.pencere)
        diger.ajan_sekmesi_olustur(cls.notebook)
        cls.ilk_yazi = diger.ajan_sonuc_kutusu.get("1.0", "end")

    @classmethod
    def tearDownClass(cls):
        cls.pencere.destroy()

    def setUp(self):
        ortak.hasta_bilgisini_sil()
        self.eski_yol = diger.ajan_belge_yolu

    def tearDown(self):
        ortak.hasta_bilgisini_sil()
        diger.ajan_belge_yolu = self.eski_yol

    def calistir(self, hasta=None, karar=None):
        """Hastayı (olgularıyla) ortak duruma yazar, düğmeye basar, ekrandaki yazıyı döndürür."""
        if hasta is not None:
            ortak.hasta_bilgisini_kaydet(hasta, patient_to_facts(hasta), karar or {})
        diger.ajan_peas_goster()
        return diger.ajan_sonuc_kutusu.get("1.0", "end")

    def test_sahte_moduller_dosyasi_kaldirildi(self):
        self.assertIsNone(importlib.util.find_spec("src.gui.sahte_moduller"))
        self.assertFalse(hasattr(diger, "ajan_peas_calistir"))

    def test_sekme_acilinca_peas_ve_hasta_uyarisi_gorunur(self):
        self.assertIn("=== PEAS ANALİZİ: ", self.ilk_yazi)
        self.assertIn("Henüz hasta bilgisi yok", self.ilk_yazi)

    def test_gercek_belge_sonuc_kutusuna_yapisal_olarak_yazilir(self):
        # Gerçek belgenin kelimelerine bağlı kalmamak için yalnızca bölümlerin boş olmadığına bakılır.
        yazi = self.calistir()

        self.assertIn("=== PEAS ANALİZİ: ", yazi)
        self.assertIn("Kaynak belge: docs/PEAS_ORTAM.md", yazi)
        for harf in ("P", "E", "A", "S"):
            with self.subTest(boyut=harf):
                self.assertGreater(len(bolum_satirlari(yazi, harf + " — ")), 0)

        ortam = bolum_satirlari(yazi, "=== ORTAM KARAKTERİZASYONU")
        zincir = bolum_satirlari(yazi, "=== KARAR ZİNCİRİ")
        self.assertGreater(len(ortam), 0)
        self.assertGreater(len(zincir), 0)
        self.assertNotIn("- belgede bulunamadı", ortam)
        self.assertNotIn("- belgede bulunamadı", zincir)
        self.assertNotIn("ornek_veri", yazi)
        self.assertNotIn("**", yazi)

    def test_hasta_yokken_analiz_uyarisi_gosterir(self):
        yazi = self.calistir()

        self.assertIn("BU HASTA İÇİN AJAN DÖNGÜSÜ", yazi)
        self.assertIn("Analiz Et", yazi)
        self.assertNotIn("Sensörlerden algılanan", yazi)

    def test_hasta_varken_sensor_ve_eyleyici_ciktilari_gosterilir(self):
        hasta = PatientData(age=50, temperature=39.5, heart_rate=120, systolic_bp=85, pain_level=8)
        bulanik = evaluate_fuzzy_triage(hasta)

        yazi = self.calistir(hasta, {"decision.review_level": "priority_review"})

        self.assertIn("Sensörlerden algılanan hasta verileri", yazi)
        self.assertIn("Yaş: 50", yazi)
        self.assertIn("Nabız: 120", yazi)
        self.assertIn("Glukoz: bilinmiyor (ölçülmedi)", yazi)
        self.assertIn("Eyleyici çıktıları", yazi)
        self.assertIn("Kritik (critical), skor " + str(bulanik["urgency_score"]) + " / 100", yazi)
        self.assertIn("Öncelikli inceleme adayı (priority_review)", yazi)
        self.assertNotIn("Henüz hasta bilgisi yok", yazi)

    def test_kural_karari_yoksa_uretilemedi_yazar(self):
        yazi = self.calistir(PatientData(age=30, temperature=36.8), {})

        self.assertIn("Ön tanı / inceleme düzeyi (Modül 4, kural tabanı): üretilemedi", yazi)
        self.assertIn("Yetersiz veri (insufficient_data)", yazi)

    def test_belge_okunamazsa_hata_gosterir(self):
        with tempfile.TemporaryDirectory() as klasor:
            diger.ajan_belge_yolu = os.path.join(klasor, "yok.md")
            yazi = self.calistir()

        self.assertTrue(yazi.startswith("Hata: PEAS belgesi okunamadı"))

    def test_ornek_belge_sonuc_kutusuna_birebir_yazilir(self):
        # Sekme belgeyi her seferinde dosyadan okur; geçici örnek belgeyle içerik birebir denetlenir.
        with tempfile.TemporaryDirectory() as klasor:
            diger.ajan_belge_yolu = gecici_belge_yaz(klasor, ORNEK_PEAS_BELGESI)
            yazi = self.calistir()

        self.assertIn("=== PEAS ANALİZİ: Deneme Ajanı ===", yazi)
        self.assertIn("P — Başarı Ölçütü:", yazi)
        self.assertEqual(bolum_satirlari(yazi, "P — "), ["Deneme başarı ölçütü."])
        self.assertEqual(bolum_satirlari(yazi, "E — "), ["Deneme ortamı."])
        self.assertEqual(bolum_satirlari(yazi, "A — "), ["Deneme eyleyicisi."])
        self.assertEqual(bolum_satirlari(yazi, "S — "), ["Deneme sensörü."])
        self.assertEqual(
            bolum_satirlari(yazi, "=== ORTAM KARAKTERİZASYONU"),
            ["Gözlemlenebilirlik: Tam. Deneme gerekçesi."],
        )
        self.assertEqual(
            bolum_satirlari(yazi, "=== KARAR ZİNCİRİ"),
            ["1. [Modül 9] Deneme adımı → deneme çıktısı"],
        )
        self.assertNotIn("**", yazi)

    def test_sonuc_kutusu_salt_okunurdur(self):
        self.calistir()

        self.assertEqual(str(diger.ajan_sonuc_kutusu.cget("state")), "disabled")


# ---------------------------------------------------------------------------
# Gömülü grafikler (src/gui/grafikler.py, FigureCanvasTkAgg)
# ---------------------------------------------------------------------------

BES_ALGORITMA = ["BFS", "DFS", "UCS", "Greedy", "A*"]


def grafik_gerekli():
    """matplotlib kurulu değilse grafik testini atlar."""
    if not grafikler.MATPLOTLIB_VAR:
        raise unittest.SkipTest("matplotlib kurulu değil: " + grafikler.MATPLOTLIB_HATASI)


def gid_ile_bul(eksen, gid):
    """Eksendeki çizgi, yazı, çubuk ve alanlardan gid değeri verilenleri sırasıyla döndürür."""
    bulunanlar = []
    for oge in eksen.get_children():
        if oge.get_gid() == gid:
            bulunanlar.append(oge)
    return bulunanlar


def sayilara_cevir(dizi):
    """matplotlib verisini (numpy dizisi olabilir) düz float listesine çevirir."""
    return [float(deger) for deger in dizi]


def dugum_konumu(dugum):
    """Düğümün (x, y) koordinatı (hospital_graph.nodes)."""
    return (hospital_graph.nodes[dugum]["x"], hospital_graph.nodes[dugum]["y"])


def rota_koordinatlari(dugum_listesi):
    """Düğüm listesinin x ve y koordinat listeleri."""
    xler = [dugum_konumu(d)[0] for d in dugum_listesi]
    yler = [dugum_konumu(d)[1] for d in dugum_listesi]
    return xler, yler


def yonsuz_kenarlar(graf):
    """Graftaki çift yönlü kenarlar: {frozenset({u, v}): süre}."""
    kenarlar = {}
    for dugum, komsular in graf.items():
        for komsu, sure in komsular.items():
            kenarlar[frozenset([dugum, komsu])] = sure
    return kenarlar


def bes_algoritmanin_sonuclari(baslangic, hedef, sezgisel):
    """Beklenen değerler: beş algoritma GUI kodundan bağımsız, doğrudan arama modüllerinden."""
    return {
        "BFS": bfs(hospital_graph.create_scenario(), baslangic, hedef),
        "DFS": dfs(hospital_graph.create_scenario(), baslangic, hedef),
        "UCS": ucs(hospital_graph.create_scenario(), baslangic, hedef),
        "Greedy": greedy_best_first(hospital_graph.create_scenario(), baslangic, hedef, sezgisel),
        "A*": a_star(hospital_graph.create_scenario(), baslangic, hedef, sezgisel),
    }


class AramaGrafikleriTesti(unittest.TestCase):
    """Arama sekmesi: hastane grafı (rota vurgulu) ve 5 algoritmanın düğüm sayısı çubukları."""

    @classmethod
    def setUpClass(cls):
        grafik_gerekli()
        cls.pencere = tk_penceresi_ac()
        cls.pencere.withdraw()
        cls.notebook = ttk.Notebook(cls.pencere)
        arama.arama_sekmesi_olustur(cls.notebook)

    @classmethod
    def tearDownClass(cls):
        cls.pencere.destroy()

    def calistir(self, algoritma, sezgisel="manhattan", baslangic="ACIL", hedef="LAB"):
        """Kutuları seçip 'Rotayı Bul' düğmesinin fonksiyonunu çalıştırır, sonuç yazısını döndürür."""
        arama.arama_kutulari["baslangic"].set(baslangic)
        arama.arama_kutulari["hedef"].set(hedef)
        arama.arama_kutulari["algoritma"].set(algoritma)
        arama.arama_kutulari["sezgisel"].set(sezgisel)
        arama.aramayi_calistir()
        return arama.sonuc_kutusu.get("1.0", "end")

    def graf_ekseni(self):
        return arama.graf_tuvali.figure.axes[0]

    def cubuk_ekseni(self):
        return arama.dugum_tuvali.figure.axes[0]

    def test_iki_grafik_figurecanvastkagg_ile_sekmeye_gomulur(self):
        for tuval in (arama.graf_tuvali, arama.dugum_tuvali):
            self.assertIsInstance(tuval, grafikler.FigureCanvasTkAgg)
            self.assertIsInstance(tuval.figure, grafikler.Figure)
            # Ayrı bir pencere değil: tuval, sekmenin içindeki bir tkinter bileşeni.
            self.assertTrue(str(tuval.get_tk_widget()).startswith(str(self.notebook) + "."))
            tuval.draw()
        self.assertNotIn("matplotlib.pyplot", sys.modules)

    def test_ilk_gorunumde_rotasiz_graf_ve_bilgi_mesaji_vardir(self):
        arama.arama_sekmesi_olustur(self.notebook)  # henüz düğmeye basılmamış yeni sekme
        graf = self.graf_ekseni()

        self.assertEqual(graf.get_title(loc="left"), grafikler.GRAF_BASLIGI)
        self.assertEqual(gid_ile_bul(graf, "rota"), [])
        self.assertEqual(len(gid_ile_bul(graf, "baslangic")), 1)
        self.assertEqual(len(gid_ile_bul(graf, "hedef")), 1)
        self.assertEqual(len(gid_ile_bul(self.cubuk_ekseni(), "bilgi_mesaji")), 1)
        self.assertEqual(gid_ile_bul(self.cubuk_ekseni(), "cubuk"), [])

    def test_hastane_grafi_tum_dugum_ve_kenarlari_dogru_koordinatlarla_cizer(self):
        self.calistir("UCS")
        graf = self.graf_ekseni()

        dugum_isaretleri = gid_ile_bul(graf, "dugumler")[0]
        xler, yler = rota_koordinatlari(sorted(hospital_graph.nodes))
        self.assertEqual(sayilara_cevir(dugum_isaretleri.get_xdata()), xler)
        self.assertEqual(sayilara_cevir(dugum_isaretleri.get_ydata()), yler)
        adlar = sorted(yazi.get_text() for yazi in gid_ile_bul(graf, "dugum_adi"))
        self.assertEqual(adlar, sorted(hospital_graph.nodes))

        beklenen_kenarlar = yonsuz_kenarlar(hospital_graph.graph)
        cizilen_kenarlar = set()
        for cizgi in gid_ile_bul(graf, "kenar"):
            x, y = sayilara_cevir(cizgi.get_xdata()), sayilara_cevir(cizgi.get_ydata())
            cizilen_kenarlar.add(frozenset([(x[0], y[0]), (x[1], y[1])]))
        beklenen_koordinatlar = set()
        for kenar in beklenen_kenarlar:
            u, v = sorted(kenar)
            beklenen_koordinatlar.add(frozenset([dugum_konumu(u), dugum_konumu(v)]))
        self.assertEqual(len(gid_ile_bul(graf, "kenar")), len(beklenen_kenarlar))
        self.assertEqual(cizilen_kenarlar, beklenen_koordinatlar)

        sureler = sorted(int(yazi.get_text()) for yazi in gid_ile_bul(graf, "kenar_suresi"))
        self.assertEqual(sureler, sorted(beklenen_kenarlar.values()))

    def test_bulunan_rota_vurgulanir_ve_metindeki_sonucla_ayni(self):
        yazi = self.calistir("A*", "manhattan")
        beklenen = a_star(hospital_graph.create_scenario(), "ACIL", "LAB", "manhattan")
        graf = self.graf_ekseni()

        rota = gid_ile_bul(graf, "rota")
        self.assertEqual(len(rota), 1)
        xler, yler = rota_koordinatlari(beklenen["path"])
        self.assertEqual(sayilara_cevir(rota[0].get_xdata()), xler)
        self.assertEqual(sayilara_cevir(rota[0].get_ydata()), yler)
        ara_dugumler = gid_ile_bul(graf, "rota_dugumleri")[0]
        self.assertEqual(sayilara_cevir(ara_dugumler.get_xdata()), xler[1:-1])

        baslangic = gid_ile_bul(graf, "baslangic")[0]
        hedef = gid_ile_bul(graf, "hedef")[0]
        self.assertEqual((float(baslangic.get_xdata()[0]), float(baslangic.get_ydata()[0])), dugum_konumu("ACIL"))
        self.assertEqual((float(hedef.get_xdata()[0]), float(hedef.get_ydata()[0])), dugum_konumu("LAB"))

        alt_baslik = gid_ile_bul(graf, "alt_baslik")[0].get_text()
        self.assertIn(" → ".join(beklenen["path"]), alt_baslik)
        self.assertIn("toplam maliyet: " + str(beklenen["total_cost"]), alt_baslik)
        self.assertIn("total_cost: " + str(beklenen["total_cost"]), yazi)

    def test_secim_degisince_rota_guncellenir(self):
        self.calistir("A*")
        ilk_rota = sayilara_cevir(gid_ile_bul(self.graf_ekseni(), "rota")[0].get_xdata())

        self.calistir("DFS", baslangic="DEPO", hedef="AMELIYATHANE")
        beklenen = dfs(hospital_graph.create_scenario(), "DEPO", "AMELIYATHANE")
        graf = self.graf_ekseni()
        rota = gid_ile_bul(graf, "rota")[0]
        xler, yler = rota_koordinatlari(beklenen["path"])

        self.assertEqual(sayilara_cevir(rota.get_xdata()), xler)
        self.assertEqual(sayilara_cevir(rota.get_ydata()), yler)
        self.assertNotEqual(sayilara_cevir(rota.get_xdata()), ilk_rota)
        baslangic = gid_ile_bul(graf, "baslangic")[0]
        self.assertEqual((float(baslangic.get_xdata()[0]), float(baslangic.get_ydata()[0])), dugum_konumu("DEPO"))

    def test_cubuklar_bes_algoritmanin_gercek_dugum_sayilarini_gosterir(self):
        self.calistir("A*", "manhattan")
        beklenen = bes_algoritmanin_sonuclari("ACIL", "LAB", "manhattan")
        eksen = self.cubuk_ekseni()

        cubuklar = gid_ile_bul(eksen, "cubuk")
        self.assertEqual(len(cubuklar), 5)
        self.assertEqual(
            sayilara_cevir(c.get_height() for c in cubuklar),
            sayilara_cevir(beklenen[ad]["expanded_nodes"] for ad in BES_ALGORITMA),
        )
        etiketler = [yazi.get_text().split("\n") for yazi in eksen.get_xticklabels()]
        self.assertEqual([satirlar[0] for satirlar in etiketler], BES_ALGORITMA)
        self.assertEqual(
            [satirlar[1] for satirlar in etiketler],
            ["maliyet " + str(beklenen[ad]["total_cost"]) for ad in BES_ALGORITMA],
        )
        degerler = [yazi.get_text() for yazi in gid_ile_bul(eksen, "deger_etiketi")]
        self.assertEqual(degerler, [str(beklenen[ad]["expanded_nodes"]) for ad in BES_ALGORITMA])

    def test_secili_algoritma_vurgulanir_ve_metindeki_sayiyla_ayni(self):
        from matplotlib.colors import to_rgba

        yazi = self.calistir("Greedy", "sld")
        eksen = self.cubuk_ekseni()
        cubuklar = gid_ile_bul(eksen, "cubuk")
        secili_sira = BES_ALGORITMA.index("Greedy")

        for sira, cubuk in enumerate(cubuklar):
            beklenen_renk = grafikler.MAVI if sira == secili_sira else grafikler.EKSEN
            self.assertEqual(cubuk.get_facecolor(), to_rgba(beklenen_renk))
        self.assertEqual(eksen.get_xticklabels()[secili_sira].get_fontweight(), "bold")

        metindeki_sayi = int(re.search(r"expanded_nodes: (\d+)", yazi).group(1))
        self.assertEqual(cubuklar[secili_sira].get_height(), metindeki_sayi)

    def test_sezgisel_degisince_cubuklar_guncellenir(self):
        self.calistir("A*", "manhattan")
        manhattan = sayilara_cevir(c.get_height() for c in gid_ile_bul(self.cubuk_ekseni(), "cubuk"))

        self.calistir("A*", "sld")
        eksen = self.cubuk_ekseni()
        sld = sayilara_cevir(c.get_height() for c in gid_ile_bul(eksen, "cubuk"))
        beklenen = bes_algoritmanin_sonuclari("ACIL", "LAB", "sld")

        self.assertEqual(sld, sayilara_cevir(beklenen[ad]["expanded_nodes"] for ad in BES_ALGORITMA))
        self.assertEqual(sld[:3], manhattan[:3])  # BFS, DFS ve UCS sezgisel kullanmaz
        self.assertIn("sezgiseli: sld", gid_ile_bul(eksen, "alt_baslik")[0].get_text())

    def test_gecersiz_dugumde_grafikler_bilgi_gosterir(self):
        yazi = self.calistir("A*", baslangic="YOK")

        self.assertTrue(yazi.startswith("Hata:"))
        graf = self.graf_ekseni()
        self.assertEqual(gid_ile_bul(graf, "rota"), [])
        self.assertIn("Arama yapılamadı", gid_ile_bul(graf, "alt_baslik")[0].get_text())
        self.assertEqual(len(gid_ile_bul(self.cubuk_ekseni(), "bilgi_mesaji")), 1)
        self.assertEqual(gid_ile_bul(self.cubuk_ekseni(), "cubuk"), [])

    def test_rota_bulunamazsa_vurgu_cizilmez(self):
        # K5-LAB koridoru kapalıyken LAB'a ulaşılamaz.
        kapali_graf = hospital_graph.create_scenario([("K5", "LAB")])
        sonuc = bfs(kapali_graf, "ACIL", "LAB")
        self.assertFalse(sonuc["found"])

        grafikler.hastane_grafini_ciz(
            arama.graf_tuvali, kapali_graf, hospital_graph.nodes, "ACIL", "LAB",
            sonuc["path"], arama.rota_alt_basligi(sonuc, "ACIL", "LAB"),
        )
        graf = self.graf_ekseni()

        self.assertEqual(gid_ile_bul(graf, "rota"), [])
        self.assertEqual(len(gid_ile_bul(graf, "kenar")), len(yonsuz_kenarlar(hospital_graph.graph)) - 1)
        self.assertIn("rota bulunamadı", gid_ile_bul(graf, "alt_baslik")[0].get_text())


class KararZinciriEntegrasyonTesti(unittest.TestCase):
    """Hasta Girişi'nde analiz edilen hastanın Arama ve Minimax sekmelerine taşınması.

    Karar zinciri: kural tabanı (Modül 4) ve bulanık triyaj (Modül 5) kararları
    src/agent/koordinator.py üzerinden arama hedefine (Modül 2) ve kaynak
    paylaşım oyununun hasta girdisine (Modül 3) dönüşür.
    """

    @classmethod
    def setUpClass(cls):
        cls.pencere = tk_penceresi_ac()
        cls.pencere.withdraw()
        cls.notebook = ttk.Notebook(cls.pencere)
        arama.arama_sekmesi_olustur(cls.notebook)
        diger.minimax_sekmesi_olustur(cls.notebook)

    @classmethod
    def tearDownClass(cls):
        ortak.hasta_bilgisini_sil()
        cls.pencere.destroy()

    def setUp(self):
        ortak.hasta_bilgisini_sil()

    def hastayi_kaydet(self):
        """Yaş 70 + düşük tansiyon hastasını gerçek modüllerle analiz edip ortak duruma yazar."""
        hasta = PatientData(
            age=70, temperature=37.0, heart_rate=80, systolic_bp=85,
            diastolic_bp=70, pain_level=2, chest_pain=False, lab_results={},
        )
        sonuc = evaluate_rule_based_triage(hasta)
        ortak.hasta_bilgisini_kaydet(
            hasta, patient_to_facts(hasta), sonuc["final_result"]["decision"]["facts"],
        )
        return hasta

    def test_hasta_yokken_rota_dugmesi_uyari_verir(self):
        arama.hastanin_rotasini_bul()

        self.assertIn("Hasta Girişi", arama.hedef_gerekce_etiketi.cget("text"))

    def test_hasta_varken_hedef_ve_baslangic_koordinatorden_gelir(self):
        self.hastayi_kaydet()

        arama.hastanin_rotasini_bul()

        self.assertEqual(arama.arama_kutulari["baslangic"].get(), "ACIL")
        self.assertEqual(arama.arama_kutulari["hedef"].get(), "YOGUN_BAKIM")
        self.assertIn("YOGUN_BAKIM", arama.hedef_gerekce_etiketi.cget("text"))

    def test_rota_dugmesi_aramayi_da_calistirir(self):
        self.hastayi_kaydet()

        arama.hastanin_rotasini_bul()

        yazi = arama.sonuc_kutusu.get("1.0", "end")
        self.assertIn("YOGUN_BAKIM", yazi)

    def test_minimax_hasta_senaryosu_hasta_yokken_hata_gosterir(self):
        diger.minimax_kutulari["senaryo"].set(diger.HASTA_SENARYOSU)
        diger.minimax_kutulari["derinlik"].set("2")

        diger.minimax_karsilastir()

        self.assertTrue(diger.minimax_sonuc_kutusu.get("1.0", "end").startswith("Hata:"))

    def test_minimax_hasta_senaryosu_hastayi_oyuna_katar(self):
        self.hastayi_kaydet()

        sonuc = diger.minimax_sonucu_olustur(diger.HASTA_SENARYOSU, 3)

        self.assertEqual(sonuc["senaryo"], diger.HASTA_SENARYOSU)
        self.assertIn("hasta_notu", sonuc)
        self.assertIn("HASTA", sonuc["hasta_notu"])
        self.assertEqual(sonuc["minimax"]["en_iyi_hamle"], sonuc["alfa_beta"]["en_iyi_hamle"])

    def test_sabit_senaryolar_hastadan_etkilenmez(self):
        self.hastayi_kaydet()
        sabit = "Örnek (4 yatak, 3+3 hasta)"

        sonuc = diger.minimax_sonucu_olustur(sabit, 20)
        gercek = compare_algorithms(get_scenarios()[sabit], 20)

        self.assertEqual(sonuc["minimax"]["gezilen_dugum"], gercek["minimax"]["visited_nodes"])
        self.assertNotIn("hasta_notu", sonuc)


class MinimaxGrafigiTesti(unittest.TestCase):
    """Minimax / Alfa-Beta sekmesi: derinliğe göre gezilen düğüm sayısı grafiği."""

    @classmethod
    def setUpClass(cls):
        grafik_gerekli()
        cls.pencere = tk_penceresi_ac()
        cls.pencere.withdraw()
        cls.notebook = ttk.Notebook(cls.pencere)
        diger.minimax_sekmesi_olustur(cls.notebook)
        # Düğmeye basılmadan önceki görünüm (eksen sonra temizlendiği için şimdi kaydedilir).
        ilk_eksen = diger.minimax_grafik_tuvali.figure.axes[0]
        cls.ilk_gidler = [oge.get_gid() for oge in ilk_eksen.get_children()]

    @classmethod
    def tearDownClass(cls):
        cls.pencere.destroy()

    def calistir(self, senaryo, derinlik):
        """Kutuları seçip 'Karşılaştır' düğmesinin fonksiyonunu çalıştırır, sonuç yazısını döndürür."""
        diger.minimax_kutulari["senaryo"].set(senaryo)
        diger.minimax_kutulari["derinlik"].set(derinlik)
        diger.minimax_karsilastir()
        return diger.minimax_sonuc_kutusu.get("1.0", "end")

    def eksen(self):
        return diger.minimax_grafik_tuvali.figure.axes[0]

    def test_grafik_figurecanvastkagg_ile_sekmeye_gomulur(self):
        tuval = diger.minimax_grafik_tuvali

        self.assertIsInstance(tuval, grafikler.FigureCanvasTkAgg)
        self.assertIsInstance(tuval.figure, grafikler.Figure)
        self.assertTrue(str(tuval.get_tk_widget()).startswith(str(self.notebook) + "."))
        self.assertIn("bilgi_mesaji", self.ilk_gidler)
        self.assertNotIn("matplotlib.pyplot", sys.modules)

    def test_derinlik_verileri_gercek_karsilastirma_ile_ayni(self):
        for senaryo, durum in get_scenarios().items():
            with self.subTest(senaryo=senaryo):
                veriler = diger.derinlige_gore_dugum_sayilari(senaryo)
                derinlikler = veriler["derinlikler"]

                self.assertEqual(derinlikler, list(range(1, len(derinlikler) + 1)))
                for sira, derinlik in enumerate(derinlikler):
                    gercek = compare_algorithms(durum, derinlik)
                    self.assertEqual(veriler["minimax"][sira], gercek["minimax"]["visited_nodes"])
                    self.assertEqual(veriler["alfa_beta"][sira], gercek["alpha_beta"]["visited_nodes"])
                    self.assertLessEqual(veriler["alfa_beta"][sira], veriler["minimax"][sira])

                # Son nokta tam oyun ağacıdır ve tam ağaca ilk ulaşılan derinlikte durulur.
                tam_agac = compare_algorithms(durum, diger.TAM_AGAC_DERINLIGI)
                self.assertEqual(veriler["minimax"][-1], tam_agac["minimax"]["visited_nodes"])
                self.assertEqual(veriler["alfa_beta"][-1], tam_agac["alpha_beta"]["visited_nodes"])
                if len(derinlikler) > 1:
                    self.assertLess(veriler["minimax"][-2], veriler["minimax"][-1])

    def test_cizgiler_dogru_veri_noktalariyla_cizilir(self):
        senaryo = "Orta (6 yatak, 4+4 hasta)"
        self.calistir(senaryo, "4")
        veriler = diger.derinlige_gore_dugum_sayilari(senaryo)
        eksen = self.eksen()

        for gid in ("minimax", "alfa_beta"):
            with self.subTest(seri=gid):
                cizgiler = gid_ile_bul(eksen, gid)
                self.assertEqual(len(cizgiler), 1)
                self.assertEqual(sayilara_cevir(cizgiler[0].get_xdata()), veriler["derinlikler"])
                self.assertEqual(sayilara_cevir(cizgiler[0].get_ydata()), veriler[gid])
        self.assertEqual(len(gid_ile_bul(eksen, "budanan_alan")), 1)
        aciklamalar = [yazi.get_text() for yazi in eksen.get_legend().get_texts()]
        self.assertIn("Minimax", aciklamalar)
        self.assertIn("Alfa-Beta", aciklamalar)
        self.assertEqual(eksen.get_title(loc="left"), grafikler.DERINLIK_GRAFIGI_BASLIGI)

    def test_secili_derinlik_isaretlenir_ve_metinle_ayni(self):
        senaryo = "Orta (6 yatak, 4+4 hasta)"
        yazi = self.calistir(senaryo, "3")
        sonuc = diger.minimax_sonucu_olustur(senaryo, 3)
        eksen = self.eksen()

        secili_cizgi = gid_ile_bul(eksen, "secili_derinlik")[0]
        self.assertEqual(sayilara_cevir(secili_cizgi.get_xdata()), [3, 3])
        noktalar = gid_ile_bul(eksen, "secili_nokta")
        self.assertEqual(
            [float(nokta.get_ydata()[0]) for nokta in noktalar],
            [sonuc["minimax"]["gezilen_dugum"], sonuc["alfa_beta"]["gezilen_dugum"]],
        )
        alt_baslik = gid_ile_bul(eksen, "alt_baslik")[0].get_text()
        self.assertIn("Minimax " + str(sonuc["minimax"]["gezilen_dugum"]), alt_baslik)
        self.assertIn("Alfa-Beta " + str(sonuc["alfa_beta"]["gezilen_dugum"]), alt_baslik)
        self.assertIn("gezilen_dugum: " + str(sonuc["minimax"]["gezilen_dugum"]), yazi)

    def test_tam_agactan_derin_secim_son_noktada_isaretlenir(self):
        senaryo = "Örnek (4 yatak, 3+3 hasta)"
        self.calistir(senaryo, "20")
        son_derinlik = diger.derinlige_gore_dugum_sayilari(senaryo)["derinlikler"][-1]
        eksen = self.eksen()

        secili_cizgi = gid_ile_bul(eksen, "secili_derinlik")[0]
        self.assertEqual(sayilara_cevir(secili_cizgi.get_xdata()), [son_derinlik, son_derinlik])
        self.assertIn("tam ağaç", gid_ile_bul(eksen, "alt_baslik")[0].get_text())
        self.assertIn("tam ağaç", eksen.get_xticklabels()[-1].get_text())

    def test_senaryo_degisince_grafik_guncellenir(self):
        self.calistir("Örnek (4 yatak, 3+3 hasta)", "4")
        ilk = sayilara_cevir(gid_ile_bul(self.eksen(), "minimax")[0].get_ydata())

        self.calistir("Büyük (8 yatak, 5+5 hasta)", "4")
        eksen = self.eksen()
        yeni = sayilara_cevir(gid_ile_bul(eksen, "minimax")[0].get_ydata())
        beklenen = diger.derinlige_gore_dugum_sayilari("Büyük (8 yatak, 5+5 hasta)")

        self.assertEqual(yeni, beklenen["minimax"])
        self.assertNotEqual(yeni, ilk)
        self.assertIn("Büyük (8 yatak, 5+5 hasta)", gid_ile_bul(eksen, "alt_baslik")[0].get_text())

    def test_gecersiz_girdide_grafik_bilgi_mesaji_gosterir(self):
        for senaryo, derinlik in (
            ("Örnek (4 yatak, 3+3 hasta)", "abc"),
            ("Örnek (4 yatak, 3+3 hasta)", "-1"),
            ("Olmayan senaryo", "2"),
        ):
            with self.subTest(senaryo=senaryo, derinlik=derinlik):
                yazi = self.calistir(senaryo, derinlik)

                self.assertTrue(yazi.startswith("Hata:"))
                self.assertEqual(len(gid_ile_bul(self.eksen(), "bilgi_mesaji")), 1)
                self.assertEqual(gid_ile_bul(self.eksen(), "minimax"), [])


# matplotlib kurulu değilmiş gibi ayrı bir Python sürecinde arayüzü kurar.
MATPLOTLIB_YOK_BETIGI = """
import sys
import time
sys.modules["matplotlib"] = None  # matplotlib kurulu degilmis gibi davran
import tkinter as tk
from src.gui import grafikler
from src.gui import arama_sekmesi as arama
from src.gui import diger_sekmeler as diger
from src.gui.ana_pencere import pencere_olustur

pencere = None
for _ in range(3):
    try:
        pencere = pencere_olustur()
        break
    except tk.TclError:
        time.sleep(0.3)
if pencere is None:
    print("TK_YOK")
    sys.exit(0)
pencere.withdraw()
arama.aramayi_calistir()
diger.minimax_karsilastir()
_, etiket = grafikler.grafik_alani_olustur(pencere, 4, 3)
print("MATPLOTLIB_VAR=" + str(grafikler.MATPLOTLIB_VAR))
print("TUVALLER=" + str([arama.graf_tuvali, arama.dugum_tuvali, diger.minimax_grafik_tuvali]))
print("ETIKET_TURU=" + type(etiket).__name__)
print("ETIKET=" + str(etiket.cget("text")).splitlines()[0])
print("ARAMA=" + arama.sonuc_kutusu.get("1.0", "end").splitlines()[0])
print("MINIMAX=" + diger.minimax_sonuc_kutusu.get("1.0", "end").splitlines()[0])
pencere.destroy()
"""


class GrafikKorumasiTesti(unittest.TestCase):
    """matplotlib kurulu değilse arayüz çökmez; grafik alanında bilgi mesajı gösterilir."""

    def test_tuval_yoksa_cizim_fonksiyonlari_hata_vermez(self):
        grafikler.bilgi_mesaji_ciz(None, "Başlık", "mesaj")
        grafikler.hastane_grafini_ciz(None, hospital_graph.graph, hospital_graph.nodes, "ACIL", "LAB", ["ACIL", "K1"])
        grafikler.dugum_sayisi_grafigini_ciz(None, ["BFS"], [1], [10], "BFS", "")
        grafikler.derinlik_grafigini_ciz(None, [1, 2], [4, 13], [4, 9], 2, "Örnek")

    def test_matplotlib_yokken_arayuz_cokmez_ve_bilgi_mesaji_gosterir(self):
        ortam = dict(os.environ, PYTHONIOENCODING="utf-8")
        surec = subprocess.run(
            [sys.executable, "-c", MATPLOTLIB_YOK_BETIGI], cwd=KOK_KLASOR, env=ortam,
            capture_output=True, text=True, encoding="utf-8", timeout=120,
        )
        self.assertEqual(surec.returncode, 0, surec.stderr)
        if "TK_YOK" in surec.stdout:
            self.skipTest("Tk penceresi açılamadı (ekran yok)")

        self.assertIn("MATPLOTLIB_VAR=False", surec.stdout)
        self.assertIn("TUVALLER=[None, None, None]", surec.stdout)
        self.assertIn("ETIKET_TURU=Label", surec.stdout)
        self.assertIn("ETIKET=Grafik gösterilemiyor: matplotlib kurulu değil.", surec.stdout)
        self.assertIn("ARAMA=algorithm: UCS", surec.stdout)
        self.assertIn("MINIMAX=senaryo: Örnek (4 yatak, 3+3 hasta)", surec.stdout)


if __name__ == "__main__":
    unittest.main()

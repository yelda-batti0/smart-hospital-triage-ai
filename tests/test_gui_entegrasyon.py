"""GUI entegrasyon testleri (Rol 10): ortak durum, form doğrulama ve çıkarım çıktıları.

Yalnızca standart unittest kullanır. Form testleri gerçek bir Tk penceresi
gerekir (gizli açılır); ekran yoksa bu sınıf atlanır.
Çıkarım çıktıları gerçek Rol 8 motorundan (src/rules/inference_engine.py) gelir.
"""

import tkinter as tk
import unittest
from tkinter import ttk

from src.gui import ortak_durum as ortak
from src.gui import hasta_girisi_sekmesi as sekme
from src.rules.patient_model import PatientData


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
        try:
            cls.pencere = tk.Tk()
        except tk.TclError:
            raise unittest.SkipTest("Tk penceresi açılamadı (ekran yok).")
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
        self.assertEqual(
            ortak.ortak_durum["karar_olgulari"],
            {"decision.review_level": "priority_review"},
        )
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
        self.assertEqual(
            ortak.ortak_durum["karar_olgulari"],
            {"decision.review_level": "priority_review"},
        )

    def test_rapor_salt_okunurdur(self):
        sekme.ornek_hasta_doldur()
        sekme.analiz_et()

        self.assertEqual(str(sekme.sonuc_kutusu.cget("state")), "disabled")


if __name__ == "__main__":
    unittest.main()

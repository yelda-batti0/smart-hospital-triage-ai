"""GUI entegrasyon testleri (Rol 10): ortak durum, form doğrulama, çıkarım çıktıları,
Minimax / Alfa-Beta sekmesi, bilgili arama (Greedy, A*), Bulanık Mantık sekmesi
ve Ajan / PEAS sekmesi (docs/PEAS_ORTAM.md okuyucusu).

Yalnızca standart unittest kullanır. Form testleri gerçek bir Tk penceresi
gerekir (gizli açılır); ekran yoksa bu sınıf atlanır.
Çıkarım çıktıları gerçek Rol 8 motorundan (src/rules/inference_engine.py) gelir.
"""

import importlib.util
import os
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
from src.gui import peas_belgesi
from src.rules.patient_model import PatientData, patient_to_facts
from src.search import hospital_graph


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
        self.assertEqual(
            list(diger.minimax_kutulari["senaryo"]["values"]),
            list(get_scenarios()),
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


if __name__ == "__main__":
    unittest.main()

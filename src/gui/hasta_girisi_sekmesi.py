"""Sekme 1: Hasta Girişi ve Kural Karar ekranı.

Akış:
    1. Kullanıcı formu doldurur.
    2. Form değerlerinden PatientData oluşturulur (doğrulamayı PatientData yapar).
    3. patient_to_facts ile olgular çıkarılır.
    4. Çıkarım zinciri (şimdilik SAHTE) uygulanabilir kural kimliklerini verir.
    5. Bu kimliklere ait gerçek kurallar get_rules ile alınır.
    6. Gerçek resolve_conflicts, adaylar arasından kararı seçer.

Boş bırakılan alan "bilinmiyor" demektir ve PatientData'ya None olarak gider.
Bu ekran tıbbi karar üretmez; yalnızca eğitim simülasyonudur.
"""

import tkinter as tk
from tkinter import ttk

from src.rules.patient_model import PatientData, patient_to_facts
from src.rules.knowledge_base import get_rules
from src.rules.conflict_resolution import resolve_conflicts
from src.gui.sahte_moduller import cikarim_zinciri_calistir
from src.gui.yazi_yardimci import sozlugu_yaziya_cevir, metin_kutusuna_yaz
from src.gui.ortak_durum import hasta_bilgisini_kaydet, hasta_bilgisini_sil


# Sayısal alanlar: (anahtar, hata mesajında görünen ad, form etiketi, tür)
SAYISAL_ALANLAR = [
    ("age", "Yaş", "Yaş (0-120) *", "tam"),
    ("temperature", "Sıcaklık", "Vücut sıcaklığı (°C, 30-45)", "ondalik"),
    ("heart_rate", "Nabız", "Nabız (bpm, 20-250)", "tam"),
    ("systolic_bp", "Sistolik tansiyon", "Sistolik tansiyon (mmHg, 40-300)", "tam"),
    ("diastolic_bp", "Diyastolik tansiyon", "Diyastolik tansiyon (mmHg, 20-200)", "tam"),
    ("pain_level", "Ağrı puanı", "Ağrı puanı (0-10)", "tam"),
    ("glucose", "Glukoz", "Glukoz (mg/dL, 0-1000)", "ondalik"),
    ("crp", "CRP", "CRP (mg/L, 0-500)", "ondalik"),
]

# Seçim kutularındaki yazının karşılığı olan değerler (None = bilinmiyor)
GOGUS_AGRISI_SECENEKLERI = {"Bilinmiyor": None, "Evet": True, "Hayır": False}
TROPONIN_SECENEKLERI = {"Bilinmiyor": None, "Pozitif": True, "Negatif": False}

KARAR_ADLARI = {
    "priority_review": "Öncelikli inceleme adayı",
    "routine_review": "Rutin inceleme adayı",
}

# Ekrandaki kutuları burada tutuyoruz ki fonksiyonlar onlara ulaşabilsin.
giris_kutulari = {}
sonuc_kutusu = None
durum_etiketi = None


def sayi_oku(metin, ad, tur):
    """Kutudaki yazıyı sayıya çevirir. Boşsa None (bilinmiyor) döndürür."""
    metin = metin.strip()
    if metin == "":
        return None

    if tur == "tam":
        try:
            return int(metin)
        except ValueError:
            raise ValueError(ad + ": tam sayı olmalıdır.")

    # Ondalık sayıda virgül yazılırsa noktaya çevir (38,5 -> 38.5)
    metin = metin.replace(",", ".")
    try:
        return float(metin)
    except ValueError:
        raise ValueError(ad + ": sayı olmalıdır.")


def hasta_olustur():
    """Formdaki değerlerden PatientData üretir. Hata olursa ValueError/TypeError verir."""
    degerler = {}
    for anahtar, ad, etiket, tur in SAYISAL_ALANLAR:
        degerler[anahtar] = sayi_oku(giris_kutulari[anahtar].get(), ad, tur)

    if degerler["age"] is None:
        raise ValueError("Yaş: zorunlu alandır.")

    gogus_agrisi = GOGUS_AGRISI_SECENEKLERI[giris_kutulari["chest_pain"].get()]
    troponin = TROPONIN_SECENEKLERI[giris_kutulari["troponin_positive"].get()]

    # Girilmeyen tahliller sözlüğe hiç konmaz (eksik = bilinmiyor).
    tahliller = {}
    if degerler["glucose"] is not None:
        tahliller["glucose"] = degerler["glucose"]
    if degerler["crp"] is not None:
        tahliller["crp"] = degerler["crp"]
    if troponin is not None:
        tahliller["troponin_positive"] = troponin

    hasta = PatientData(
        age=degerler["age"],
        temperature=degerler["temperature"],
        heart_rate=degerler["heart_rate"],
        systolic_bp=degerler["systolic_bp"],
        diastolic_bp=degerler["diastolic_bp"],
        pain_level=degerler["pain_level"],
        chest_pain=gogus_agrisi,
        lab_results=tahliller,
    )
    return hasta


def rapor_olustur(olgular, zincir, adaylar, karar):
    """Ekranda gösterilecek sonuç yazısını hazırlar."""
    satirlar = []

    satirlar.append("=== HASTA OLGULARI (patient_to_facts) ===")
    satirlar.append(sozlugu_yaziya_cevir(olgular))

    satirlar.append("")
    satirlar.append("=== ÇIKARIM ZİNCİRİ ===")
    satirlar.append("(ÖRNEK VERİ: Çıkarım zinciri modülü henüz bağlı değil,")
    satirlar.append(" aşağıdaki adımlar hastanın girdisine göre hesaplanmadı.)")
    satirlar.append(sozlugu_yaziya_cevir(zincir["adimlar"]))

    satirlar.append("")
    satirlar.append("=== UYGULANABİLİR KURAL ADAYLARI ===")
    for kural in adaylar:
        satirlar.append(
            kural["id"] + " - " + kural["name"] + " (öncelik " + str(kural["priority"]) + ")"
        )

    satirlar.append("")
    satirlar.append("=== ÇAKIŞMA ÇÖZÜMÜ (gerçek resolve_conflicts) ===")
    satirlar.append("Seçilen olgular:")
    satirlar.append(sozlugu_yaziya_cevir(karar["facts"], 1))

    satirlar.append("Destekleyen kurallar:")
    satirlar.append(sozlugu_yaziya_cevir(karar["supporting_rules"], 1))

    satirlar.append("Elenen kurallar:")
    elenen_var = False
    for olgu_adi in karar["rejected"]:
        for kural in karar["rejected"][olgu_adi]:
            elenen_var = True
            satirlar.append(
                "  " + olgu_adi + ": " + kural["id"] + " (" + str(kural["conclusion"]["value"]) + ") elendi"
            )
    if not elenen_var:
        satirlar.append("  Elenen kural yok.")

    satirlar.append("")
    satirlar.append("=== SONUÇ ===")
    if "decision.review_level" in karar["facts"]:
        seviye = karar["facts"]["decision.review_level"]
        kazanan = karar["winners"]["decision.review_level"]
        satirlar.append("İnceleme düzeyi: " + KARAR_ADLARI.get(seviye, seviye))
        satirlar.append("Kazanan kural: " + kazanan["id"] + " - " + kazanan["name"])
        satirlar.append("Açıklama: " + kazanan["explanation"])
    else:
        satirlar.append("İnceleme düzeyi üretilemedi (karar olgusu yok).")

    satirlar.append("")
    satirlar.append("Bu çıktı eğitim simülasyonudur; tıbbi tanı veya tedavi önerisi değildir.")

    return "\n".join(satirlar)


def analiz_et():
    """Analiz et düğmesine basılınca çalışır."""
    try:
        hasta = hasta_olustur()
        olgular = patient_to_facts(hasta)
        zincir = cikarim_zinciri_calistir(olgular)

        # Zincirin uygulanabilir dediği kuralları gerçek katalogdan seç.
        adaylar = []
        for kural in get_rules():
            if kural["id"] in zincir["uygulanabilir_kural_idleri"]:
                adaylar.append(kural)

        karar = resolve_conflicts(adaylar)
    except (TypeError, ValueError) as hata:
        durum_etiketi.config(text="Hata: " + str(hata), foreground="red")
        return

    # Diğer sekmelerin (Ajan/PEAS, Bulanık Mantık) kullanması için kaydet.
    hasta_bilgisini_kaydet(hasta, olgular, karar["facts"])

    yazi = rapor_olustur(olgular, zincir, adaylar, karar)
    metin_kutusuna_yaz(sonuc_kutusu, yazi)
    durum_etiketi.config(
        text="Analiz tamamlandı. Hasta bilgisi Ajan/PEAS ve Bulanık Mantık sekmelerine aktarıldı.",
        foreground="green",
    )


def ornek_hasta_doldur():
    """Denemeyi kolaylaştırmak için forma örnek değerler koyar."""
    temizle()
    giris_kutulari["age"].insert(0, "70")
    giris_kutulari["temperature"].insert(0, "38.6")
    giris_kutulari["heart_rate"].insert(0, "112")
    giris_kutulari["systolic_bp"].insert(0, "128")
    giris_kutulari["diastolic_bp"].insert(0, "82")
    giris_kutulari["pain_level"].insert(0, "4")
    giris_kutulari["glucose"].insert(0, "110")
    giris_kutulari["crp"].insert(0, "24")
    giris_kutulari["chest_pain"].set("Hayır")
    giris_kutulari["troponin_positive"].set("Negatif")


def temizle():
    """Formu ve sonuç kutusunu boşaltır."""
    for anahtar, ad, etiket, tur in SAYISAL_ALANLAR:
        giris_kutulari[anahtar].delete(0, tk.END)
    giris_kutulari["chest_pain"].set("Bilinmiyor")
    giris_kutulari["troponin_positive"].set("Bilinmiyor")
    metin_kutusuna_yaz(sonuc_kutusu, "")
    durum_etiketi.config(text="", foreground="black")
    hasta_bilgisini_sil()


def hasta_girisi_sekmesi_olustur(notebook):
    """Sekmenin çerçevesini oluşturup döndürür (notebook'a eklemeyi çağıran yapar)."""
    global sonuc_kutusu, durum_etiketi

    sekme = ttk.Frame(notebook, padding=10)
    sekme.columnconfigure(1, weight=1)
    sekme.rowconfigure(0, weight=1)

    # --- Sol taraf: hasta formu ---
    form = ttk.LabelFrame(sekme, text="Hasta Bilgileri", padding=10)
    form.grid(row=0, column=0, sticky="ns", padx=(0, 10))

    satir = 0
    for anahtar, ad, etiket, tur in SAYISAL_ALANLAR:
        ttk.Label(form, text=etiket).grid(row=satir, column=0, sticky="w", pady=2)
        kutu = ttk.Entry(form, width=12)
        kutu.grid(row=satir, column=1, sticky="w", padx=(8, 0), pady=2)
        giris_kutulari[anahtar] = kutu
        satir += 1

    ttk.Label(form, text="Göğüs ağrısı").grid(row=satir, column=0, sticky="w", pady=2)
    gogus_kutusu = ttk.Combobox(
        form, values=list(GOGUS_AGRISI_SECENEKLERI), state="readonly", width=10
    )
    gogus_kutusu.set("Bilinmiyor")
    gogus_kutusu.grid(row=satir, column=1, sticky="w", padx=(8, 0), pady=2)
    giris_kutulari["chest_pain"] = gogus_kutusu
    satir += 1

    ttk.Label(form, text="Troponin").grid(row=satir, column=0, sticky="w", pady=2)
    troponin_kutusu = ttk.Combobox(
        form, values=list(TROPONIN_SECENEKLERI), state="readonly", width=10
    )
    troponin_kutusu.set("Bilinmiyor")
    troponin_kutusu.grid(row=satir, column=1, sticky="w", padx=(8, 0), pady=2)
    giris_kutulari["troponin_positive"] = troponin_kutusu
    satir += 1

    ttk.Label(form, text="* zorunlu alan. Boş bırakılan alan = bilinmiyor.").grid(
        row=satir, column=0, columnspan=2, sticky="w", pady=(8, 4)
    )
    satir += 1

    ttk.Button(form, text="Analiz Et", command=analiz_et).grid(
        row=satir, column=0, columnspan=2, sticky="ew", pady=2
    )
    satir += 1
    ttk.Button(form, text="Örnek Hasta Doldur", command=ornek_hasta_doldur).grid(
        row=satir, column=0, columnspan=2, sticky="ew", pady=2
    )
    satir += 1
    ttk.Button(form, text="Temizle", command=temizle).grid(
        row=satir, column=0, columnspan=2, sticky="ew", pady=2
    )
    satir += 1

    durum_etiketi = ttk.Label(form, text="", wraplength=260)
    durum_etiketi.grid(row=satir, column=0, columnspan=2, sticky="w", pady=(8, 0))

    # --- Sağ taraf: sonuç kutusu ---
    sonuc_cercevesi = ttk.LabelFrame(sekme, text="Kural Karar Sonucu", padding=6)
    sonuc_cercevesi.grid(row=0, column=1, sticky="nsew")
    sonuc_cercevesi.columnconfigure(0, weight=1)
    sonuc_cercevesi.rowconfigure(0, weight=1)

    sonuc_kutusu = tk.Text(
        sonuc_cercevesi, width=70, height=25, wrap="word",
        font=("Consolas", 10), state="disabled",
    )
    sonuc_kutusu.grid(row=0, column=0, sticky="nsew")

    kaydirma = ttk.Scrollbar(sonuc_cercevesi, orient="vertical", command=sonuc_kutusu.yview)
    kaydirma.grid(row=0, column=1, sticky="ns")
    sonuc_kutusu.config(yscrollcommand=kaydirma.set)

    return sekme

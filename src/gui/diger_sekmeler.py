"""Sekme 3, 4 ve 5: Ajan/PEAS, Minimax/Alfa-Beta ve Bulanık Mantık.

Minimax / Alfa-Beta sekmesi GERÇEK modülü kullanır: src/adversarial/comparison.py
(compare_algorithms, get_scenarios), minimax.py ve alpha_beta.py.

Bulanık Mantık sekmesi GERÇEK modülü kullanır: src/fuzzy/controller.py
(evaluate_fuzzy_triage).

Ajan/PEAS modülü henüz main dalına birleştirilmediği için bu sekme
src/gui/sahte_moduller.py içindeki sahte fonksiyonu çağırır. Gerçek modül hazır
olunca yalnızca sahte_moduller.py içindeki ilgili fonksiyon değiştirilecek.

Ajan/PEAS ve Bulanık Mantık sekmeleri hasta bilgisine ihtiyaç duyar. Bu bilgi
Hasta Girişi sekmesinde "Analiz Et" yapılınca src/gui/ortak_durum.py içine
yazılır; buradaki sekmeler düğmeye basıldığında oradan okur.
"""

from tkinter import ttk
import tkinter as tk

from src.adversarial.comparison import compare_algorithms, get_scenarios
from src.fuzzy.controller import evaluate_fuzzy_triage
from src.gui.sahte_moduller import ajan_peas_calistir
from src.gui.yazi_yardimci import sozlugu_yaziya_cevir, metin_kutusuna_yaz
from src.gui.ortak_durum import ortak_durum, hasta_var_mi

# Minimax sekmesindeki derinlik seçenekleri. 20, örnek senaryolardaki en uzun
# oyundan büyük olduğu için tam oyun ağacını kapsar.
DERINLIK_SECENEKLERI = ("1", "2", "3", "4", "6", "20")

# Minimax sekmesindeki kutular (fonksiyonların ulaşabilmesi için burada tutulur).
minimax_kutulari = {}
minimax_sonuc_kutusu = None

# Bulanık Mantık sekmesinin sonuç kutusu.
bulanik_sonuc_kutusu = None

# Bulanık modülün döndürdüğü İngilizce adların ekrandaki Türkçe karşılıkları.
ACILIYET_ADLARI = {
    "low": "Düşük",
    "moderate": "Orta",
    "high": "Yüksek",
    "critical": "Kritik",
    "insufficient_data": "Yetersiz veri",
}
OLCUM_ADLARI = {
    "temperature": "Vücut sıcaklığı",
    "heart_rate": "Nabız",
    "systolic_bp": "Sistolik tansiyon",
    "pain_level": "Ağrı düzeyi",
}


HASTA_YOK_MESAJI = (
    "Henüz hasta bilgisi yok.\n"
    "Önce 'Hasta Girişi / Kural Karar' sekmesinde bir hasta girip 'Analiz Et' düğmesine basın."
)


def sahte_sekme_olustur(notebook, aciklama, calistir_fonksiyonu, hasta_gerekli):
    """Açıklama, bir düğme ve sonuç kutusu olan basit bir sekme çerçevesi döndürür.

    calistir_fonksiyonu: sözlük döndüren (şimdilik sahte) modül fonksiyonu.
    hasta_gerekli: True ise fonksiyon (olgular, karar_olgulari) ile çağrılır,
                   False ise argümansız çağrılır.
    """
    sekme = ttk.Frame(notebook, padding=10)
    sekme.columnconfigure(0, weight=1)
    sekme.rowconfigure(2, weight=1)

    ttk.Label(sekme, text=aciklama, wraplength=700).grid(row=0, column=0, sticky="w")

    sonuc_kutusu = tk.Text(sekme, height=20, wrap="word", font=("Consolas", 10), state="disabled")
    sonuc_kutusu.grid(row=2, column=0, sticky="nsew", pady=(8, 0))

    def calistir():
        if hasta_gerekli:
            if not hasta_var_mi():
                metin_kutusuna_yaz(sonuc_kutusu, HASTA_YOK_MESAJI)
                return
            sonuc = calistir_fonksiyonu(ortak_durum["olgular"], ortak_durum["karar_olgulari"])
        else:
            sonuc = calistir_fonksiyonu()
        metin_kutusuna_yaz(sonuc_kutusu, sozlugu_yaziya_cevir(sonuc))

    ttk.Button(sekme, text="Çalıştır (örnek veri)", command=calistir).grid(
        row=1, column=0, sticky="w", pady=(8, 0)
    )

    return sekme


def ajan_sekmesi_olustur(notebook):
    aciklama = (
        "Ajan / PEAS: Ajanın performans ölçütü, çevresi, eyleyicileri ve algılayıcıları. "
        "Hasta Girişi sekmesindeki hasta bilgisini algılar. "
        "(Modül henüz bağlı değil, örnek veri gösterilir.)"
    )
    return sahte_sekme_olustur(notebook, aciklama, ajan_peas_calistir, True)


def minimax_sonucu_olustur(senaryo_adi, derinlik):
    """Seçilen senaryoda Minimax ve Alfa-Beta'yı çalıştırıp okunaklı sözlük döndürür.

    senaryo_adi: comparison.get_scenarios() içindeki senaryo adı (yazı).
    derinlik: derinlik sınırı (tam sayı).
    Geçersiz senaryo adı KeyError, geçersiz derinlik TypeError/ValueError verir.
    """
    durum = get_scenarios()[senaryo_adi]
    karsilastirma = compare_algorithms(durum, derinlik)
    minimax = karsilastirma["minimax"]
    alfa_beta = karsilastirma["alpha_beta"]

    return {
        "senaryo": senaryo_adi,
        "derinlik_siniri": karsilastirma["depth_limit"],
        "minimax": {
            "en_iyi_hamle": minimax["best_move"],
            "deger": minimax["value"],
            "gezilen_dugum": minimax["visited_nodes"],
            "sure_ms": round(minimax["execution_time"] * 1000, 3),
        },
        "alfa_beta": {
            "en_iyi_hamle": alfa_beta["best_move"],
            "deger": alfa_beta["value"],
            "gezilen_dugum": alfa_beta["visited_nodes"],
            "kesme_sayisi": karsilastirma["cutoffs"],
            "sure_ms": round(alfa_beta["execution_time"] * 1000, 3),
        },
        "ayni_karar_mi": karsilastirma["same_decision"],
        "budanan_dugum": karsilastirma["pruned_nodes"],
        "tasarruf_yuzde": karsilastirma["savings_percent"],
    }


def minimax_karsilastir():
    """Düğmeye basılınca: seçilen senaryo ve derinlikle iki algoritmayı karşılaştırır."""
    senaryo_adi = minimax_kutulari["senaryo"].get()
    derinlik_yazisi = minimax_kutulari["derinlik"].get()

    try:
        sonuc = minimax_sonucu_olustur(senaryo_adi, int(derinlik_yazisi))
    except (KeyError, TypeError, ValueError) as hata:
        metin_kutusuna_yaz(minimax_sonuc_kutusu, "Hata: " + str(hata))
        return

    metin_kutusuna_yaz(minimax_sonuc_kutusu, sozlugu_yaziya_cevir(sonuc))


def minimax_sekmesi_olustur(notebook):
    """Minimax / Alfa-Beta sekmesinin çerçevesini oluşturup döndürür."""
    global minimax_sonuc_kutusu

    sekme = ttk.Frame(notebook, padding=10)
    sekme.columnconfigure(0, weight=1)
    sekme.rowconfigure(2, weight=1)

    aciklama = (
        "Minimax / Alfa-Beta: Kaynak paylaşım oyununda (yatak dağıtımı) iki algoritmanın "
        "aynı derinlikte en iyi hamle, değer ve gezilen düğüm sayısı karşılaştırması. "
        "Hasta bilgisi kullanmaz. Gerçek modül: src/adversarial/."
    )
    ttk.Label(sekme, text=aciklama, wraplength=900).grid(row=0, column=0, sticky="w")

    ust = ttk.Frame(sekme)
    ust.grid(row=1, column=0, sticky="w", pady=(8, 0))

    senaryo_adlari = list(get_scenarios())
    ttk.Label(ust, text="Senaryo:").grid(row=0, column=0)
    senaryo_kutusu = ttk.Combobox(ust, values=senaryo_adlari, state="readonly", width=28)
    senaryo_kutusu.set(senaryo_adlari[0])
    senaryo_kutusu.grid(row=0, column=1, padx=(4, 12))
    minimax_kutulari["senaryo"] = senaryo_kutusu

    ttk.Label(ust, text="Derinlik sınırı:").grid(row=0, column=2)
    derinlik_kutusu = ttk.Combobox(ust, values=list(DERINLIK_SECENEKLERI), state="readonly", width=5)
    derinlik_kutusu.set("4")
    derinlik_kutusu.grid(row=0, column=3, padx=(4, 12))
    minimax_kutulari["derinlik"] = derinlik_kutusu

    ttk.Button(ust, text="Karşılaştır", command=minimax_karsilastir).grid(row=0, column=4)

    minimax_sonuc_kutusu = tk.Text(sekme, height=20, wrap="word", font=("Consolas", 10), state="disabled")
    minimax_sonuc_kutusu.grid(row=2, column=0, sticky="nsew", pady=(8, 0))

    return sekme


def olcum_listesi_yaz(alan_adlari):
    """Ölçüm alan adlarını '  - Nabız (heart_rate)' biçiminde satırlara çevirir."""
    if not alan_adlari:
        return ["  - yok"]
    satirlar = []
    for alan in alan_adlari:
        satirlar.append("  - " + OLCUM_ADLARI.get(alan, alan) + " (" + alan + ")")
    return satirlar


def bulanik_sonuc_yazisi_olustur(sonuc, kural_karari):
    """evaluate_fuzzy_triage sonucunu ekranda gösterilecek Türkçe yazıya çevirir.

    sonuc: evaluate_fuzzy_triage çıktısı (sözleşme §5 anahtarları).
    kural_karari: Hasta Girişi sekmesindeki kural tabanlı inceleme düzeyi (karşılaştırma için).
    """
    seviye = sonuc["urgency_level"]
    satirlar = []

    satirlar.append("=== BULANIK TRİYAJ SONUCU ===")
    satirlar.append("Aciliyet seviyesi: " + ACILIYET_ADLARI.get(seviye, seviye) + " (" + seviye + ")")

    if seviye == "insufficient_data":
        # Sözleşme §5: karar üretilemediyse eksik ölçümler açıkça listelenir.
        satirlar.append("Aciliyet skoru: hesaplanamadı")
        satirlar.append("")
        satirlar.append("Karar üretilemedi: girilen ölçümlerle hiçbir bulanık kural ateşlenmedi.")
        satirlar.append("Eksik ölçümler (Hasta Girişi sekmesinde doldurup tekrar 'Analiz Et' yapın):")
        satirlar.extend(olcum_listesi_yaz(sonuc["missing_inputs"]))
    else:
        satirlar.append("Aciliyet skoru: " + str(sonuc["urgency_score"]) + " / 100")

    satirlar.append("Kural tabanlı karar (karşılaştırma): " + str(kural_karari))

    satirlar.append("")
    satirlar.append("=== HESABA KATILAN ÖLÇÜMLER ===")
    satirlar.extend(olcum_listesi_yaz(sonuc["used_inputs"]))

    if seviye != "insufficient_data":
        satirlar.append("")
        satirlar.append("=== EKSİK ÖLÇÜMLER ===")
        satirlar.extend(olcum_listesi_yaz(sonuc["missing_inputs"]))

    satirlar.append("")
    satirlar.append("=== ÜYELİK DERECELERİ ===")
    if sonuc["memberships"]:
        satirlar.append(sozlugu_yaziya_cevir(sonuc["memberships"], 1))
    else:
        satirlar.append("  - yok")

    satirlar.append("")
    satirlar.append("=== ATEŞLENEN BULANIK KURALLAR ===")
    if sonuc["fired_rules"]:
        for kural in sonuc["fired_rules"]:
            satirlar.append(
                "  " + str(kural["id"]) + " (güç " + str(kural["strength"]) + " -> "
                + str(kural["consequent"]) + "): " + str(kural["description"])
            )
    else:
        satirlar.append("  - yok")

    satirlar.append("")
    satirlar.append("Bu çıktı eğitim simülasyonudur; tıbbi tanı veya tedavi önerisi değildir.")
    return "\n".join(satirlar)


def bulanik_mantigi_calistir():
    """Düğmeye basılınca: ortak durumdaki hastayla gerçek bulanık modülü çalıştırır."""
    if not hasta_var_mi() or ortak_durum["hasta"] is None:
        metin_kutusuna_yaz(bulanik_sonuc_kutusu, HASTA_YOK_MESAJI)
        return

    try:
        sonuc = evaluate_fuzzy_triage(ortak_durum["hasta"])
    except (TypeError, ValueError) as hata:
        metin_kutusuna_yaz(bulanik_sonuc_kutusu, "Hata: " + str(hata))
        return

    kural_karari = ortak_durum["karar_olgulari"].get("decision.review_level", "yok")
    metin_kutusuna_yaz(bulanik_sonuc_kutusu, bulanik_sonuc_yazisi_olustur(sonuc, kural_karari))


def bulanik_sekmesi_olustur(notebook):
    """Bulanık Mantık sekmesinin çerçevesini oluşturup döndürür."""
    global bulanik_sonuc_kutusu

    sekme = ttk.Frame(notebook, padding=10)
    sekme.columnconfigure(0, weight=1)
    sekme.rowconfigure(2, weight=1)

    aciklama = (
        "Bulanık Mantık: Sıcaklık, nabız, sistolik tansiyon ve ağrı düzeyinden "
        "üyelik dereceleri ve 0-100 arası bulanık aciliyet skoru. "
        "Hasta bilgisini Hasta Girişi sekmesinden alır. Gerçek modül: src/fuzzy/."
    )
    ttk.Label(sekme, text=aciklama, wraplength=900).grid(row=0, column=0, sticky="w")

    ttk.Button(sekme, text="Çalıştır", command=bulanik_mantigi_calistir).grid(
        row=1, column=0, sticky="w", pady=(8, 0)
    )

    bulanik_sonuc_kutusu = tk.Text(sekme, height=20, wrap="word", font=("Consolas", 10), state="disabled")
    bulanik_sonuc_kutusu.grid(row=2, column=0, sticky="nsew", pady=(8, 0))

    return sekme

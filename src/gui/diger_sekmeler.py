"""Sekme 3, 4 ve 5: Ajan/PEAS, Minimax/Alfa-Beta ve Bulanık Mantık.

Minimax / Alfa-Beta sekmesi GERÇEK modülü kullanır: src/adversarial/comparison.py
(compare_algorithms, get_scenarios), minimax.py ve alpha_beta.py.

Ajan/PEAS ve Bulanık Mantık modülleri henüz main dalına birleştirilmediği için bu iki sekme
src/gui/sahte_moduller.py içindeki sahte fonksiyonları çağırır. Gerçek modül hazır
olunca yalnızca sahte_moduller.py içindeki ilgili fonksiyon değiştirilecek.

Ajan/PEAS ve Bulanık Mantık sekmeleri hasta bilgisine ihtiyaç duyar. Bu bilgi
Hasta Girişi sekmesinde "Analiz Et" yapılınca src/gui/ortak_durum.py içine
yazılır; buradaki sekmeler düğmeye basıldığında oradan okur.
"""

from tkinter import ttk
import tkinter as tk

from src.adversarial.comparison import compare_algorithms, get_scenarios
from src.gui.sahte_moduller import (
    ajan_peas_calistir,
    bulanik_mantik_calistir,
)
from src.gui.yazi_yardimci import sozlugu_yaziya_cevir, metin_kutusuna_yaz
from src.gui.ortak_durum import ortak_durum, hasta_var_mi

# Minimax sekmesindeki derinlik seçenekleri. 20, örnek senaryolardaki en uzun
# oyundan büyük olduğu için tam oyun ağacını kapsar.
DERINLIK_SECENEKLERI = ("1", "2", "3", "4", "6", "20")

# Minimax sekmesindeki kutular (fonksiyonların ulaşabilmesi için burada tutulur).
minimax_kutulari = {}
minimax_sonuc_kutusu = None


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


def bulanik_sekmesi_olustur(notebook):
    aciklama = (
        "Bulanık Mantık: Üyelik dereceleri ve bulanık risk skoru. "
        "Sıcaklık ve nabzı Hasta Girişi sekmesinden alır. "
        "(Modül henüz bağlı değil, örnek veri gösterilir.)"
    )
    return sahte_sekme_olustur(notebook, aciklama, bulanik_mantik_calistir, True)

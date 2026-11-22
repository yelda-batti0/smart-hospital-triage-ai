"""Sekme 3, 4 ve 5: Ajan/PEAS, Minimax/Alfa-Beta ve Bulanık Mantık.

Bu üç modül henüz yazılmadığı için sekmeler src/gui/sahte_moduller.py içindeki
sahte fonksiyonları çağırır. Gerçek modül hazır olunca yalnızca sahte_moduller.py
içindeki ilgili fonksiyon değiştirilecek; bu dosyaya dokunmak gerekmeyecek.

Ajan/PEAS ve Bulanık Mantık sekmeleri hasta bilgisine ihtiyaç duyar. Bu bilgi
Hasta Girişi sekmesinde "Analiz Et" yapılınca src/gui/ortak_durum.py içine
yazılır; buradaki sekmeler düğmeye basıldığında oradan okur.
"""

from tkinter import ttk
import tkinter as tk

from src.gui.sahte_moduller import (
    ajan_peas_calistir,
    minimax_calistir,
    bulanik_mantik_calistir,
)
from src.gui.yazi_yardimci import sozlugu_yaziya_cevir, metin_kutusuna_yaz
from src.gui.ortak_durum import ortak_durum, hasta_var_mi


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


def minimax_sekmesi_olustur(notebook):
    aciklama = (
        "Minimax / Alfa-Beta: İki algoritmanın hamle ve düğüm sayısı karşılaştırması. "
        "Hasta bilgisi kullanmaz. (Modül henüz bağlı değil, örnek veri gösterilir.)"
    )
    return sahte_sekme_olustur(notebook, aciklama, minimax_calistir, False)


def bulanik_sekmesi_olustur(notebook):
    aciklama = (
        "Bulanık Mantık: Üyelik dereceleri ve bulanık risk skoru. "
        "Sıcaklık ve nabzı Hasta Girişi sekmesinden alır. "
        "(Modül henüz bağlı değil, örnek veri gösterilir.)"
    )
    return sahte_sekme_olustur(notebook, aciklama, bulanik_mantik_calistir, True)

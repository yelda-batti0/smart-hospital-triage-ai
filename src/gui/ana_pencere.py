"""Ana pencere: 5 sekmeli ttk.Notebook.

Sekmeler:
    1. Hasta Girişi / Kural Karar  (kural tabanı + çıkarım zinciri adımı)
    2. Arama                       (BFS, DFS, UCS, Greedy, A* + hastane grafı ve düğüm sayısı grafiği)
    3. Ajan / PEAS                 (gerçek belge: docs/PEAS_ORTAM.md)
    4. Minimax / Alfa-Beta         (gerçek modül: src/adversarial/ + derinliğe göre düğüm grafiği)
    5. Bulanık Mantık              (gerçek modül: src/fuzzy/)

Grafikler matplotlib ile pencerenin içine gömülüdür (FigureCanvasTkAgg, src/gui/grafikler.py);
matplotlib kurulu değilse grafik alanlarında bilgi mesajı gösterilir.

Çalıştırma (proje kök klasöründen):
    python -m src.gui.ana_pencere

main.py'den çağırmak istenirse:
    from src.gui.ana_pencere import arayuzu_baslat
"""

import os
import sys

# Dosya doğrudan çalıştırılırsa "src" paketinin bulunabilmesi için kök klasörü ekle.
KOK_KLASOR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if KOK_KLASOR not in sys.path:
    sys.path.insert(0, KOK_KLASOR)

import tkinter as tk
from tkinter import ttk

from src.gui.hasta_girisi_sekmesi import hasta_girisi_sekmesi_olustur
from src.gui.arama_sekmesi import arama_sekmesi_olustur
from src.gui.diger_sekmeler import (
    ajan_sekmesi_olustur,
    minimax_sekmesi_olustur,
    bulanik_sekmesi_olustur,
)

# Grafiklerin metin çıktılarıyla yan yana rahat görüneceği pencere boyutu.
PENCERE_GENISLIGI = 1320
PENCERE_YUKSEKLIGI = 800


def pencere_boyutunu_ayarla(pencere):
    """Pencereyi grafikler için uygun boyuta getirir; ekran daha küçükse ekrana sığdırır."""
    genislik = min(PENCERE_GENISLIGI, pencere.winfo_screenwidth() - 40)
    yukseklik = min(PENCERE_YUKSEKLIGI, pencere.winfo_screenheight() - 90)
    pencere.geometry(str(genislik) + "x" + str(yukseklik))
    pencere.minsize(min(960, genislik), min(600, yukseklik))


def pencere_olustur():
    """Pencereyi ve sekmeleri kurar, mainloop başlatmadan pencereyi döndürür."""
    pencere = tk.Tk()
    pencere.title("Akıllı Hastane ve Otonom Acil Müdahale Sistemi")
    pencere_boyutunu_ayarla(pencere)

    sekmeler = ttk.Notebook(pencere)
    sekmeler.pack(fill="both", expand=True, padx=6, pady=6)

    sekmeler.add(hasta_girisi_sekmesi_olustur(sekmeler), text="Hasta Girişi / Kural Karar")
    sekmeler.add(arama_sekmesi_olustur(sekmeler), text="Arama")
    sekmeler.add(ajan_sekmesi_olustur(sekmeler), text="Ajan / PEAS")
    sekmeler.add(minimax_sekmesi_olustur(sekmeler), text="Minimax / Alfa-Beta")
    sekmeler.add(bulanik_sekmesi_olustur(sekmeler), text="Bulanık Mantık")

    return pencere


def arayuzu_baslat():
    """Arayüzü açar ve pencere kapanana kadar bekler."""
    pencere = pencere_olustur()
    pencere.mainloop()


if __name__ == "__main__":
    arayuzu_baslat()

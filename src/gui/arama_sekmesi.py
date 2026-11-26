"""Sekme 2: Hastane Navigasyonu (arama algoritmaları).

Gerçek modülleri kullanır: src/search/hospital_graph.py,
src/search/uninformed_search.py (bfs, dfs, ucs) ve
src/search/informed_search.py (greedy_best_first, a_star).
"""

import tkinter as tk
from tkinter import ttk

from src.search import hospital_graph
from src.search.uninformed_search import bfs, dfs, ucs
from src.search.informed_search import greedy_best_first, a_star
from src.gui.yazi_yardimci import sozlugu_yaziya_cevir, metin_kutusuna_yaz


ALGORITMALAR = {
    "BFS": bfs,
    "DFS": dfs,
    "UCS": ucs,
    "Greedy": greedy_best_first,
    "A*": a_star,
}

# Yalnızca bu algoritmalar sezgisel fonksiyon (h) kullanır.
BILGILI_ALGORITMALAR = ("Greedy", "A*")
SEZGISEL_SECENEKLERI = ("manhattan", "sld")

# Ekrandaki kutuları burada tutuyoruz ki fonksiyonlar onlara ulaşabilsin.
arama_kutulari = {}
sonuc_kutusu = None


def aramayi_calistir():
    """Seçilen algoritmayı seçilen başlangıç ve hedefle çalıştırır."""
    baslangic = arama_kutulari["baslangic"].get()
    hedef = arama_kutulari["hedef"].get()
    algoritma_adi = arama_kutulari["algoritma"].get()

    # Ana grafı bozmamak için bağımsız kopya ile çalış.
    graf = hospital_graph.create_scenario()

    try:
        if algoritma_adi in BILGILI_ALGORITMALAR:
            sezgisel = arama_kutulari["sezgisel"].get()
            sonuc = ALGORITMALAR[algoritma_adi](graf, baslangic, hedef, sezgisel)
        else:
            sonuc = ALGORITMALAR[algoritma_adi](graf, baslangic, hedef)
    except ValueError as hata:
        metin_kutusuna_yaz(sonuc_kutusu, "Hata: " + str(hata))
        return

    metin_kutusuna_yaz(sonuc_kutusu, sozlugu_yaziya_cevir(sonuc))


def arama_sekmesi_olustur(notebook):
    """Sekmenin çerçevesini oluşturup döndürür."""
    global sonuc_kutusu

    sekme = ttk.Frame(notebook, padding=10)
    sekme.columnconfigure(0, weight=1)
    sekme.rowconfigure(1, weight=1)

    ust = ttk.Frame(sekme)
    ust.grid(row=0, column=0, sticky="w")

    dugum_adlari = sorted(hospital_graph.graph)

    ttk.Label(ust, text="Başlangıç:").grid(row=0, column=0)
    baslangic_kutusu = ttk.Combobox(ust, values=dugum_adlari, state="readonly", width=14)
    baslangic_kutusu.set(hospital_graph.start)
    baslangic_kutusu.grid(row=0, column=1, padx=(4, 12))
    arama_kutulari["baslangic"] = baslangic_kutusu

    ttk.Label(ust, text="Hedef:").grid(row=0, column=2)
    hedef_kutusu = ttk.Combobox(ust, values=dugum_adlari, state="readonly", width=14)
    hedef_kutusu.set(hospital_graph.goal)
    hedef_kutusu.grid(row=0, column=3, padx=(4, 12))
    arama_kutulari["hedef"] = hedef_kutusu

    ttk.Label(ust, text="Algoritma:").grid(row=0, column=4)
    algoritma_kutusu = ttk.Combobox(ust, values=list(ALGORITMALAR), state="readonly", width=8)
    algoritma_kutusu.set("UCS")
    algoritma_kutusu.grid(row=0, column=5, padx=(4, 12))
    arama_kutulari["algoritma"] = algoritma_kutusu

    ttk.Button(ust, text="Rotayı Bul", command=aramayi_calistir).grid(row=0, column=6)

    # İkinci satır: sezgisel fonksiyon (yalnızca Greedy ve A* için kullanılır).
    ttk.Label(ust, text="Sezgisel (Greedy/A*):").grid(row=1, column=2, columnspan=2, sticky="e", pady=(6, 0))
    sezgisel_kutusu = ttk.Combobox(ust, values=list(SEZGISEL_SECENEKLERI), state="readonly", width=10)
    sezgisel_kutusu.set("manhattan")
    sezgisel_kutusu.grid(row=1, column=4, padx=(4, 12), pady=(6, 0), sticky="w")
    arama_kutulari["sezgisel"] = sezgisel_kutusu

    sonuc_kutusu = tk.Text(sekme, height=20, wrap="word", font=("Consolas", 10), state="disabled")
    sonuc_kutusu.grid(row=1, column=0, sticky="nsew", pady=(8, 0))

    return sekme

"""Sekme 2: Hastane Navigasyonu (arama algoritmaları).

Gerçek modülleri kullanır: src/search/hospital_graph.py,
src/search/uninformed_search.py (bfs, dfs, ucs) ve
src/search/informed_search.py (greedy_best_first, a_star).

"Rotayı Bul" düğmesi beş algoritmayı aynı başlangıç, hedef ve sezgiselle çalıştırır:
    - solda seçili algoritmanın sonucu yazı olarak gösterilir,
    - sağ üstte hastane grafı, seçili algoritmanın bulduğu rota vurgulanarak çizilir,
    - sağ altta beş algoritmanın genişlettiği düğüm sayısı çubuk grafikle karşılaştırılır.
Grafikler src/gui/grafikler.py ile çizilir; matplotlib yoksa yerlerinde bilgi mesajı çıkar.

"Bu Hastanın Rotası" düğmesi hedefi elle seçtirmez: Hasta Girişi sekmesinde analiz
edilen hastanın kural kararını (Modül 4) ve bulanık aciliyet seviyesini (Modül 5)
src/agent/koordinator.py üzerinden okuyup hedef birimi belirler, sonra aramayı
çalıştırır. Hedefin neden seçildiği kutuların altında yazar.
"""

import tkinter as tk
from tkinter import ttk

from src.search import hospital_graph
from src.search.uninformed_search import bfs, dfs, ucs
from src.search.informed_search import greedy_best_first, a_star
from src.agent.koordinator import koordinator_plani
from src.fuzzy.controller import evaluate_fuzzy_triage
from src.gui import grafikler
from src.gui.ortak_durum import ortak_durum, hasta_var_mi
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

HASTA_YOK_MESAJI = (
    "Önce Hasta Girişi sekmesinde bir hasta analiz edin; hedef birim o hastanın "
    "kural kararından ve bulanık aciliyet seviyesinden seçilir."
)

# Ekrandaki kutuları burada tutuyoruz ki fonksiyonlar onlara ulaşabilsin.
arama_kutulari = {}
sonuc_kutusu = None
hedef_gerekce_etiketi = None

# Grafik tuvalleri (FigureCanvasTkAgg); matplotlib yoksa None kalır.
graf_tuvali = None
dugum_tuvali = None


def algoritmayi_calistir(algoritma_adi, baslangic, hedef, sezgisel):
    """Tek bir algoritmayı ana grafın bağımsız bir kopyası üzerinde çalıştırıp sonucunu döndürür."""
    # Ana grafı bozmamak için bağımsız kopya ile çalış.
    graf = hospital_graph.create_scenario()
    if algoritma_adi in BILGILI_ALGORITMALAR:
        return ALGORITMALAR[algoritma_adi](graf, baslangic, hedef, sezgisel)
    return ALGORITMALAR[algoritma_adi](graf, baslangic, hedef)


def tum_algoritmalari_calistir(baslangic, hedef, sezgisel):
    """Beş algoritmayı aynı başlangıç, hedef ve sezgiselle çalıştırır: {algoritma adı: sonuç}.

    Geçersiz düğüm ValueError verir.
    """
    sonuclar = {}
    for algoritma_adi in ALGORITMALAR:
        sonuclar[algoritma_adi] = algoritmayi_calistir(algoritma_adi, baslangic, hedef, sezgisel)
    return sonuclar


def rota_alt_basligi(sonuc, baslangic, hedef):
    """Hastane grafı için alt başlık: algoritma, uçlar, toplam maliyet ve rota."""
    ust_satir = sonuc["algorithm"] + " · " + baslangic + " → " + hedef
    if not sonuc["found"]:
        return ust_satir + " · rota bulunamadı"
    return (
        ust_satir + " · toplam maliyet: " + str(sonuc["total_cost"])
        + "\nRota: " + " → ".join(sonuc["path"])
    )


def grafikleri_guncelle(sonuclar, algoritma_adi, baslangic, hedef, sezgisel):
    """Arama bittikten sonra hastane grafını ve çubuk grafiğini yeni sonuçlarla çizer."""
    sonuc = sonuclar[algoritma_adi]
    grafikler.hastane_grafini_ciz(
        graf_tuvali, hospital_graph.graph, hospital_graph.nodes, baslangic, hedef,
        sonuc["path"], rota_alt_basligi(sonuc, baslangic, hedef),
    )

    adlar = list(sonuclar)
    dugum_sayilari = []
    maliyetler = []
    for ad in adlar:
        dugum_sayilari.append(sonuclar[ad]["expanded_nodes"])
        maliyetler.append(sonuclar[ad]["total_cost"])
    alt_baslik = (
        baslangic + " → " + hedef + " · Greedy ve A* sezgiseli: " + sezgisel
        + " · seçili algoritma: " + algoritma_adi
    )
    grafikler.dugum_sayisi_grafigini_ciz(dugum_tuvali, adlar, dugum_sayilari, maliyetler, algoritma_adi, alt_baslik)


def aramayi_calistir():
    """Rotayı Bul: seçili algoritmanın sonucunu yazar, grafikler için beş algoritmayı da çalıştırır."""
    baslangic = arama_kutulari["baslangic"].get()
    hedef = arama_kutulari["hedef"].get()
    algoritma_adi = arama_kutulari["algoritma"].get()
    sezgisel = arama_kutulari["sezgisel"].get()

    try:
        sonuclar = tum_algoritmalari_calistir(baslangic, hedef, sezgisel)
    except ValueError as hata:
        metin_kutusuna_yaz(sonuc_kutusu, "Hata: " + str(hata))
        grafikler.hastane_grafini_ciz(
            graf_tuvali, hospital_graph.graph, hospital_graph.nodes,
            alt_baslik="Arama yapılamadı: " + str(hata),
        )
        grafikler.bilgi_mesaji_ciz(dugum_tuvali, grafikler.DUGUM_GRAFIGI_BASLIGI, "Arama yapılamadı.")
        return

    metin_kutusuna_yaz(sonuc_kutusu, sozlugu_yaziya_cevir(sonuclar[algoritma_adi]))
    grafikleri_guncelle(sonuclar, algoritma_adi, baslangic, hedef, sezgisel)


def hastanin_plani():
    """Ortak durumdaki hasta için koordinatör planını döndürür; hasta yoksa None."""
    if not hasta_var_mi() or ortak_durum["hasta"] is None:
        return None
    try:
        bulanik = evaluate_fuzzy_triage(ortak_durum["hasta"])
    except (TypeError, ValueError):
        bulanik = None
    return koordinator_plani(ortak_durum["karar_olgulari"], bulanik)


def hastanin_rotasini_bul():
    """Bu Hastanın Rotası: hedefi koordinatörden alır, kutulara yazar ve aramayı çalıştırır."""
    plan = hastanin_plani()
    if plan is None:
        hedef_gerekce_etiketi.config(text=HASTA_YOK_MESAJI, foreground="red")
        metin_kutusuna_yaz(sonuc_kutusu, HASTA_YOK_MESAJI)
        return

    arama_kutulari["baslangic"].set(plan["baslangic"])
    arama_kutulari["hedef"].set(plan["hedef"])
    hedef_gerekce_etiketi.config(
        text="Hedef " + plan["hedef"] + " seçildi. " + plan["gerekce"], foreground="black",
    )
    aramayi_calistir()


def arama_sekmesi_olustur(notebook):
    """Sekmenin çerçevesini oluşturup döndürür.

    Yerleşim: üstte seçim kutuları; altta solda sonuç yazısı, sağda üst üste iki grafik.
    """
    global sonuc_kutusu, graf_tuvali, dugum_tuvali, hedef_gerekce_etiketi

    sekme = ttk.Frame(notebook, padding=10)
    sekme.columnconfigure(0, weight=1)   # sonuç yazısı
    sekme.columnconfigure(1, weight=3)   # grafikler
    sekme.rowconfigure(1, weight=1)

    ust = ttk.Frame(sekme)
    ust.grid(row=0, column=0, columnspan=2, sticky="w")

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

    # Hedefi hastadan alan düğme: karar zincirini Modül 4 ve 5'ten Modül 2'ye bağlar.
    ttk.Button(ust, text="Bu Hastanın Rotası", command=hastanin_rotasini_bul).grid(
        row=1, column=5, columnspan=2, pady=(6, 0), sticky="w",
    )

    hedef_gerekce_etiketi = ttk.Label(ust, text=HASTA_YOK_MESAJI, wraplength=880)
    hedef_gerekce_etiketi.grid(row=2, column=0, columnspan=7, sticky="w", pady=(6, 0))

    sonuc_kutusu = tk.Text(sekme, width=40, height=20, wrap="word", font=("Consolas", 10), state="disabled")
    sonuc_kutusu.grid(row=1, column=0, sticky="nsew", pady=(8, 0), padx=(0, 8))

    # Sağ taraf: üstte hastane grafı (daha büyük), altta çubuk grafiği.
    grafik_cercevesi = ttk.Frame(sekme)
    grafik_cercevesi.grid(row=1, column=1, sticky="nsew", pady=(8, 0))
    grafik_cercevesi.columnconfigure(0, weight=1)
    grafik_cercevesi.rowconfigure(0, weight=3)
    grafik_cercevesi.rowconfigure(1, weight=2)

    graf_tuvali, graf_alani = grafikler.grafik_alani_olustur(grafik_cercevesi, 6.6, 4.0)
    graf_alani.grid(row=0, column=0, sticky="nsew")
    dugum_tuvali, dugum_alani = grafikler.grafik_alani_olustur(grafik_cercevesi, 6.6, 2.7)
    dugum_alani.grid(row=1, column=0, sticky="nsew", pady=(8, 0))

    # İlk görünüm: rotasız hastane grafı; çubuk grafiği düğmeye basılınca dolar.
    grafikler.hastane_grafini_ciz(
        graf_tuvali, hospital_graph.graph, hospital_graph.nodes, hospital_graph.start,
        hospital_graph.goal, None, "Rotayı görmek için 'Rotayı Bul' düğmesine basın.",
    )
    grafikler.bilgi_mesaji_ciz(
        dugum_tuvali, grafikler.DUGUM_GRAFIGI_BASLIGI,
        "Beş algoritmanın karşılaştırması için 'Rotayı Bul' düğmesine basın.",
    )

    return sekme

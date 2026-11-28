"""Arayüzdeki grafikler: matplotlib Figure + FigureCanvasTkAgg ile tkinter içine gömülü.

pyplot ve plt.show() kullanılmaz, ayrı bir grafik penceresi açılmaz. Her grafik bir
matplotlib.figure.Figure nesnesine çizilir ve FigureCanvasTkAgg ile sekmenin içine
yerleştirilir. Pencere büyüyüp küçüldükçe grafikler de birlikte boyutlanır.

matplotlib kurulu değilse arayüz çökmez: MATPLOTLIB_VAR False olur, grafik alanında
bilgi mesajı gösterilir ve metin çıktıları çalışmaya devam eder.

Grafikler (çizen fonksiyon -> sekme):
    hastane_grafini_ciz         -> Arama: düğümler, kenarlar ve bulunan rota
    dugum_sayisi_grafigini_ciz  -> Arama: 5 algoritmanın genişlettiği düğüm sayısı
    derinlik_grafigini_ciz      -> Minimax / Alfa-Beta: derinliğe göre gezilen düğüm sayısı

Testler çizilen öğeleri bulabilsin diye her öğeye bir gid verilir (ör. "rota", "minimax").
"""

from tkinter import ttk

try:
    from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
    from matplotlib.figure import Figure
    from matplotlib.ticker import MaxNLocator

    MATPLOTLIB_VAR = True
    MATPLOTLIB_HATASI = ""
except ImportError as hata:  # matplotlib kurulu degilse grafikler yerine bilgi mesaji gosterilir
    FigureCanvasTkAgg = None
    Figure = None
    MaxNLocator = None
    MATPLOTLIB_VAR = False
    MATPLOTLIB_HATASI = str(hata)


# Renkler: açık tema; renk körlüğüne uygunluğu doğrulanmış paletin ilk üç rengi ve nötr griler.
# Yazılar hiçbir zaman veri rengini almaz; kimlik, yazının yanındaki renkli işaretten gelir.
YUZEY = "#fcfcfb"           # grafik zemini
BIRINCIL_YAZI = "#0b0b0b"   # başlık, düğüm adları, seçili değerler
IKINCIL_YAZI = "#52514e"    # alt başlık, değer etiketleri
SOLUK_YAZI = "#898781"      # eksen yazıları, kenar süreleri, sıradan düğümler
IZGARA = "#e1e0d9"          # ince yatay ızgara çizgileri
EKSEN = "#c3c2b7"           # eksen çizgisi, graf kenarları, seçili olmayan çubuklar
MAVI = "#2a78d6"            # bulunan rota, seçili algoritma, Minimax
TURUNCU = "#eb6834"         # hedef düğüm, Alfa-Beta
SU_YESILI = "#1baf7a"       # başlangıç düğümü (kare işaret + adıyla birlikte)

GRAFIK_DPI = 100

GRAF_BASLIGI = "Hastane grafı"
DUGUM_GRAFIGI_BASLIGI = "5 arama algoritmasının genişlettiği düğüm sayısı"
DERINLIK_GRAFIGI_BASLIGI = "Minimax ve Alfa-Beta: derinliğe göre gezilen düğüm sayısı"

MATPLOTLIB_YOK_MESAJI = (
    "Grafik gösterilemiyor: matplotlib kurulu değil.\n"
    "Kurmak için: pip install matplotlib\n"
    "Metin çıktıları bu durumda da çalışır."
)


def grafik_alani_olustur(ust_cerceve, genislik, yukseklik):
    """ust_cerceve içinde bir grafik alanı hazırlar ve (tuval, alan) ikilisini döndürür.

    genislik, yukseklik: inç cinsinden başlangıç boyutu (100 dpi); pencereyle birlikte değişir.
    matplotlib varsa tuval bir FigureCanvasTkAgg, alan onun tkinter bileşenidir.
    matplotlib yoksa tuval None, alan ise bilgi mesajı gösteren bir ttk.Label olur.
    Alanı yerleştirmek (grid) çağıran fonksiyonun işidir.
    """
    if not MATPLOTLIB_VAR:
        etiket = ttk.Label(
            ust_cerceve, text=MATPLOTLIB_YOK_MESAJI, anchor="center", justify="center",
            foreground=IKINCIL_YAZI,
        )
        return None, etiket

    figur = Figure(figsize=(genislik, yukseklik), dpi=GRAFIK_DPI, facecolor=YUZEY, layout="constrained")
    tuval = FigureCanvasTkAgg(figur, master=ust_cerceve)
    return tuval, tuval.get_tk_widget()


def eksen_hazirla(tuval, baslik, alt_baslik):
    """Grafiği temizleyip tek eksen ekler; kalın başlığı ve gri alt başlığı yazıp ekseni döndürür."""
    figur = tuval.figure
    figur.clear()
    eksen = figur.add_subplot()
    eksen.set_facecolor(YUZEY)

    # Alt başlık, başlığın boşluğuna (pad) yerleşir; satır sayısı kadar yer ayrılır.
    satir_sayisi = alt_baslik.count("\n") + 1 if alt_baslik else 0
    eksen.set_title(
        baslik, loc="left", fontsize=10, fontweight="bold", color=BIRINCIL_YAZI,
        pad=6 + 12 * satir_sayisi,
    )
    if alt_baslik:
        eksen.annotate(
            alt_baslik, xy=(0, 1), xycoords="axes fraction", xytext=(0, 5),
            textcoords="offset points", ha="left", va="bottom", fontsize=8.5,
            color=IKINCIL_YAZI, annotation_clip=False, gid="alt_baslik",
        )
    return eksen


def sade_eksen_bicimi(eksen):
    """Çubuk ve çizgi grafikleri için sakin görünüm: ince yatay ızgara, yalnızca alt eksen çizgisi."""
    eksen.spines["top"].set_visible(False)
    eksen.spines["right"].set_visible(False)
    eksen.spines["left"].set_visible(False)
    eksen.spines["bottom"].set_color(EKSEN)
    eksen.tick_params(axis="both", length=0, labelsize=8, labelcolor=SOLUK_YAZI)
    eksen.tick_params(axis="x", labelcolor=IKINCIL_YAZI)
    eksen.grid(axis="y", color=IZGARA, linewidth=0.8)
    eksen.set_axisbelow(True)
    eksen.yaxis.set_major_locator(MaxNLocator(integer=True))


def bilgi_mesaji_ciz(tuval, baslik, mesaj):
    """Grafik alanını temizler ve ortasına kısa bir bilgi yazısı koyar (ör. 'düğmeye basın')."""
    if tuval is None:
        return
    eksen = eksen_hazirla(tuval, baslik, "")
    eksen.set_axis_off()
    eksen.text(
        0.5, 0.5, mesaj, transform=eksen.transAxes, ha="center", va="center",
        fontsize=9, color=SOLUK_YAZI, wrap=True, gid="bilgi_mesaji",
    )
    tuval.draw()


def hastane_grafini_ciz(tuval, graf, dugumler, baslangic=None, hedef=None, rota=None, alt_baslik=""):
    """Hastane grafını çizer; rota (düğüm listesi) verilirse kenarlarını ve düğümlerini vurgular.

    graf: {düğüm: {komşu: geçiş süresi}}; çift yönlü her kenar bir kez çizilir.
    dugumler: {düğüm: {"x": ..., "y": ...}} (hospital_graph.nodes).
    baslangic, hedef: işaretlenecek uç düğümler (dugumler içinde yoksa işaretlenmez).
    """
    if tuval is None:
        return
    eksen = eksen_hazirla(tuval, GRAF_BASLIGI, alt_baslik)
    eksen.set_axis_off()
    eksen.set_aspect("equal", adjustable="datalim")

    # 1. Kenarlar ve geçiş süreleri (A-B ile B-A aynı kenardır, bir kez çizilir).
    cizilen_kenarlar = []
    for dugum in sorted(graf):
        for komsu in sorted(graf[dugum]):
            kenar = tuple(sorted((dugum, komsu)))
            if kenar in cizilen_kenarlar:
                continue
            cizilen_kenarlar.append(kenar)
            x1, y1 = dugumler[dugum]["x"], dugumler[dugum]["y"]
            x2, y2 = dugumler[komsu]["x"], dugumler[komsu]["y"]
            eksen.plot([x1, x2], [y1, y2], color=EKSEN, linewidth=1.2, zorder=1, gid="kenar")
            eksen.text(
                (x1 + x2) / 2, (y1 + y2) / 2, str(graf[dugum][komsu]), fontsize=7,
                color=SOLUK_YAZI, ha="center", va="center", zorder=3, gid="kenar_suresi",
                bbox={"boxstyle": "round,pad=0.15", "facecolor": YUZEY, "edgecolor": "none"},
            )

    # 2. Bulunan rota: kenarların üstünde kalın mavi çizgi.
    rota = rota or []
    if len(rota) >= 2:
        eksen.plot(
            [dugumler[d]["x"] for d in rota], [dugumler[d]["y"] for d in rota],
            color=MAVI, linewidth=2.6, solid_capstyle="round", solid_joinstyle="round",
            zorder=2, gid="rota", label="Bulunan rota",
        )

    # 3. Düğümler: hepsi gri; rotanın ara düğümleri mavi; başlangıç kare, hedef baklava.
    #    Her işaretin çevresinde zemin renginde halka vardır (çizgilerin üstünde okunur kalır).
    adlar = sorted(dugumler)
    eksen.plot(
        [dugumler[d]["x"] for d in adlar], [dugumler[d]["y"] for d in adlar],
        linestyle="none", marker="o", markersize=7, color=SOLUK_YAZI,
        markeredgecolor=YUZEY, markeredgewidth=1.5, zorder=4, gid="dugumler", label="Düğüm",
    )
    ara_dugumler = rota[1:-1]
    if ara_dugumler:
        eksen.plot(
            [dugumler[d]["x"] for d in ara_dugumler], [dugumler[d]["y"] for d in ara_dugumler],
            linestyle="none", marker="o", markersize=7, color=MAVI,
            markeredgecolor=YUZEY, markeredgewidth=1.5, zorder=5, gid="rota_dugumleri",
        )
    if baslangic in dugumler:
        eksen.plot(
            [dugumler[baslangic]["x"]], [dugumler[baslangic]["y"]], linestyle="none",
            marker="s", markersize=10, color=SU_YESILI, markeredgecolor=YUZEY,
            markeredgewidth=1.5, zorder=6, gid="baslangic", label="Başlangıç",
        )
    if hedef in dugumler:
        eksen.plot(
            [dugumler[hedef]["x"]], [dugumler[hedef]["y"]], linestyle="none",
            marker="D", markersize=9, color=TURUNCU, markeredgecolor=YUZEY,
            markeredgewidth=1.5, zorder=6, gid="hedef", label="Hedef",
        )

    # 4. Düğüm adları (koyu yazı, işaretin sağ üstünde; dikey kenarlardaki süre yazılarıyla çakışmaz).
    for ad in adlar:
        eksen.annotate(
            ad, (dugumler[ad]["x"], dugumler[ad]["y"]), xytext=(5, 5), textcoords="offset points",
            ha="left", va="bottom", fontsize=8, color=BIRINCIL_YAZI, zorder=7, gid="dugum_adi",
            bbox={"boxstyle": "round,pad=0.1", "facecolor": YUZEY, "edgecolor": "none", "alpha": 0.85},
        )

    eksen.margins(0.12)
    # Harita kare olduğu için yanda boş yer kalır; açıklama oraya konur, harita dikeyde büyür.
    tuval.figure.legend(loc="outside right upper", ncols=1, fontsize=8, frameon=False)
    tuval.draw()


def dugum_sayisi_grafigini_ciz(tuval, algoritma_adlari, dugum_sayilari, maliyetler, secili_algoritma, alt_baslik):
    """Algoritmaların genişlettiği düğüm sayısını çubuklarla gösterir.

    Seçili algoritmanın çubuğu mavi, adı ve değeri kalın yazılır; diğerleri gridir.
    maliyetler: her algoritmanın bulduğu rotanın toplam maliyeti (rota yoksa None);
                çubuğun altında algoritma adının yanında gösterilir.
    """
    if tuval is None:
        return
    eksen = eksen_hazirla(tuval, DUGUM_GRAFIGI_BASLIGI, alt_baslik)
    sade_eksen_bicimi(eksen)

    sira = list(range(len(algoritma_adlari)))
    renkler = []
    for ad in algoritma_adlari:
        renkler.append(MAVI if ad == secili_algoritma else EKSEN)
    eksen.bar(sira, dugum_sayilari, width=0.15, color=renkler, zorder=2, gid="cubuk")

    # Değer etiketleri çubuk uçlarında (beş çubuk olduğu için hepsi yazılır).
    for konum, sayi, ad in zip(sira, dugum_sayilari, algoritma_adlari):
        secili = ad == secili_algoritma
        eksen.annotate(
            str(sayi), (konum, sayi), xytext=(0, 3), textcoords="offset points",
            ha="center", va="bottom", fontsize=8, gid="deger_etiketi",
            fontweight="bold" if secili else "normal",
            color=BIRINCIL_YAZI if secili else IKINCIL_YAZI,
        )

    # Alt eksen: algoritma adı ve bulduğu rotanın maliyeti.
    etiketler = []
    for ad, maliyet in zip(algoritma_adlari, maliyetler):
        maliyet_yazisi = "rota yok" if maliyet is None else "maliyet " + str(maliyet)
        etiketler.append(ad + "\n" + maliyet_yazisi)
    eksen.set_xticks(sira, etiketler)
    for etiket, ad in zip(eksen.get_xticklabels(), algoritma_adlari):
        if ad == secili_algoritma:
            etiket.set_fontweight("bold")
            etiket.set_color(BIRINCIL_YAZI)

    eksen.set_xlim(-0.6, len(sira) - 0.4)
    eksen.set_ylim(0, max(list(dugum_sayilari) + [1]) * 1.2)
    eksen.set_ylabel("Genişletilen düğüm", fontsize=8, color=SOLUK_YAZI)
    tuval.draw()


def derinlik_grafigini_ciz(tuval, derinlikler, minimax_dugumleri, alfa_beta_dugumleri, secili_derinlik, senaryo_adi):
    """Minimax ve Alfa-Beta'nın derinliğe göre gezdiği düğüm sayısını çizgilerle gösterir.

    derinlikler: 1'den tam oyun ağacı derinliğine kadar ardışık derinlikler.
    secili_derinlik: arayüzde seçilen derinlik sınırı. Tam ağaç derinliğinden büyükse son
                     noktada işaretlenir (daha derine inmek sonucu değiştirmez).
    İki çizgi arasındaki gri alan, Alfa-Beta'nın budadığı düğümlerdir.
    """
    if tuval is None:
        return
    son_derinlik = derinlikler[-1]
    isaret = max(derinlikler[0], min(secili_derinlik, son_derinlik))
    sira = derinlikler.index(isaret)
    minimax_sayisi = minimax_dugumleri[sira]
    alfa_beta_sayisi = alfa_beta_dugumleri[sira]

    secim_yazisi = "Seçili derinlik " + str(secili_derinlik)
    if secili_derinlik >= son_derinlik:
        secim_yazisi = secim_yazisi + " (tam ağaç " + str(son_derinlik) + ". derinlikte tamamlanır)"
    alt_baslik = (
        senaryo_adi + "\n" + secim_yazisi + ": Minimax " + str(minimax_sayisi)
        + ", Alfa-Beta " + str(alfa_beta_sayisi) + " düğüm"
    )
    eksen = eksen_hazirla(tuval, DERINLIK_GRAFIGI_BASLIGI, alt_baslik)
    sade_eksen_bicimi(eksen)

    eksen.fill_between(
        derinlikler, alfa_beta_dugumleri, minimax_dugumleri, color=SOLUK_YAZI, alpha=0.12,
        linewidth=0, zorder=1, label="Budanan düğümler", gid="budanan_alan",
    )
    for veriler, renk, ad, gid in (
        (minimax_dugumleri, MAVI, "Minimax", "minimax"),
        (alfa_beta_dugumleri, TURUNCU, "Alfa-Beta", "alfa_beta"),
    ):
        eksen.plot(
            derinlikler, veriler, color=renk, linewidth=1.5, marker="o", markersize=6,
            markeredgecolor=YUZEY, markeredgewidth=1.5, solid_capstyle="round",
            solid_joinstyle="round", zorder=3, label=ad, gid=gid,
        )

    # Seçili derinlik: ince dikey çizgi ve iki seride büyütülmüş nokta.
    eksen.axvline(isaret, color=SOLUK_YAZI, linewidth=0.8, zorder=2, gid="secili_derinlik")
    for sayi, renk in ((minimax_sayisi, MAVI), (alfa_beta_sayisi, TURUNCU)):
        eksen.plot(
            [isaret], [sayi], linestyle="none", marker="o", markersize=9, color=renk,
            markeredgecolor=YUZEY, markeredgewidth=2, zorder=4, gid="secili_nokta",
        )

    # Çizgilerin sonunda tam ağaçtaki değerler (iki değer aynıysa tek etiket).
    uc_degerleri = [minimax_dugumleri[-1]]
    if alfa_beta_dugumleri[-1] != minimax_dugumleri[-1]:
        uc_degerleri.append(alfa_beta_dugumleri[-1])
    for sayi in uc_degerleri:
        eksen.annotate(
            str(sayi), (son_derinlik, sayi), xytext=(8, 0), textcoords="offset points",
            ha="left", va="center", fontsize=8, color=IKINCIL_YAZI, gid="uc_etiketi",
        )

    etiketler = [str(d) for d in derinlikler]
    etiketler[-1] = etiketler[-1] + "\n(tam ağaç)"
    eksen.set_xticks(derinlikler, etiketler)
    eksen.set_xlim(derinlikler[0] - 0.4, son_derinlik + 0.9)
    eksen.set_ylim(0, max(minimax_dugumleri) * 1.1)
    eksen.set_xlabel("Derinlik sınırı", fontsize=8, color=SOLUK_YAZI)
    eksen.set_ylabel("Gezilen düğüm", fontsize=8, color=SOLUK_YAZI)
    eksen.legend(loc="upper left", fontsize=8, frameon=True, facecolor=YUZEY, edgecolor="none", framealpha=1)
    tuval.draw()

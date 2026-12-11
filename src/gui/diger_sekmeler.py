"""Sekme 3, 4 ve 5: Ajan/PEAS, Minimax/Alfa-Beta ve Bulanık Mantık.

Minimax / Alfa-Beta sekmesi GERÇEK modülü kullanır: src/adversarial/comparison.py
(compare_algorithms, get_scenarios), minimax.py ve alpha_beta.py. Sonuç yazısının
yanında, iki algoritmanın derinliğe göre gezdiği düğüm sayısı grafiği bulunur
(src/gui/grafikler.py; matplotlib yoksa yerinde bilgi mesajı çıkar).

Bulanık Mantık sekmesi GERÇEK modülü kullanır: src/fuzzy/controller.py
(evaluate_fuzzy_triage).

Ajan / PEAS sekmesi PEAS tanımlarını sistem seviyesi PEAS belgesinden
(docs/PEAS_ORTAM.md) src/gui/peas_belgesi.py ile her seferinde okur; sahte veri yoktur.

Ajan/PEAS ve Bulanık Mantık sekmeleri hasta bilgisine ihtiyaç duyar. Bu bilgi
Hasta Girişi sekmesinde "Analiz Et" yapılınca src/gui/ortak_durum.py içine
yazılır; buradaki sekmeler düğmeye basıldığında oradan okur.
"""

from tkinter import ttk
import tkinter as tk

from src.adversarial.comparison import compare_algorithms, get_scenarios
from src.agent.koordinator import hasta_oyun_durumu, koordinator_plani
from src.fuzzy.controller import evaluate_fuzzy_triage
from src.gui import grafikler
from src.gui.peas_belgesi import PEAS_BELGE_YOLU, peas_bilgisini_oku
from src.gui.hasta_girisi_sekmesi import KARAR_ADLARI
from src.gui.yazi_yardimci import sozlugu_yaziya_cevir, metin_kutusuna_yaz
from src.gui.ortak_durum import ortak_durum, hasta_var_mi

# Minimax sekmesindeki derinlik seçenekleri. 20, örnek senaryolardaki en uzun
# oyundan büyük olduğu için tam oyun ağacını kapsar.
DERINLIK_SECENEKLERI = ("1", "2", "3", "4", "6", "20")
# Hasta Girişi sekmesinde analiz edilen hastanın oyuna katıldığı senaryo.
HASTA_SENARYOSU = "Bu hasta (Hasta Girişi'nden)"
TAM_AGAC_DERINLIGI = 20  # en büyük seçenek; grafikte daha derine bakılmaz

# Minimax sekmesindeki kutular (fonksiyonların ulaşabilmesi için burada tutulur).
minimax_kutulari = {}
minimax_sonuc_kutusu = None
minimax_grafik_tuvali = None  # FigureCanvasTkAgg; matplotlib yoksa None kalır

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


# Ajan / PEAS sekmesi: okunacak belge (testler başka bir dosya gösterebilsin diye değişken)
# ve sonuç kutusu.
ajan_belge_yolu = PEAS_BELGE_YOLU
ajan_sonuc_kutusu = None

# Ajanın sensörlerinden gelen hasta olgularının (patient_to_facts anahtarları) ekrandaki adları.
ALGI_ADLARI = {
    "age": "Yaş",
    "temperature": "Vücut sıcaklığı",
    "heart_rate": "Nabız",
    "systolic_bp": "Sistolik tansiyon",
    "diastolic_bp": "Diyastolik tansiyon",
    "pain_level": "Ağrı düzeyi",
    "chest_pain": "Göğüs ağrısı",
    "lab.glucose": "Glukoz",
    "lab.crp": "CRP",
    "lab.troponin_positive": "Troponin pozitif",
}


def peas_yazisi_olustur(bilgi):
    """peas_bilgisini_oku sonucunu (belgedeki PEAS, ortam ve karar zinciri) yazıya çevirir."""
    satirlar = []
    satirlar.append("=== PEAS ANALİZİ: " + bilgi["ajan"] + " ===")
    satirlar.append("Kaynak belge: docs/PEAS_ORTAM.md")
    for harf in ("P", "E", "A", "S"):
        boyut = bilgi["peas"][harf]
        satirlar.append("")
        satirlar.append(boyut["ad"] + ":")
        satirlar.append("  " + boyut["tanim"])

    satirlar.append("")
    satirlar.append("=== ORTAM KARAKTERİZASYONU ===")
    if bilgi["ortam_ozellikleri"]:
        for ozellik, aciklama in bilgi["ortam_ozellikleri"]:
            satirlar.append("  " + ozellik + ": " + aciklama)
    else:
        satirlar.append("  - belgede bulunamadı")

    satirlar.append("")
    satirlar.append("=== KARAR ZİNCİRİ (eyleyicilerin devreye giriş sırası) ===")
    if bilgi["karar_zinciri"]:
        for sira, adim in enumerate(bilgi["karar_zinciri"], start=1):
            satirlar.append("  " + str(sira) + ". " + adim)
    else:
        satirlar.append("  - belgede bulunamadı")
    return "\n".join(satirlar)


def hasta_ajan_yazisi_olustur():
    """Ortak durumdaki hastayı ajanın sensör girdisi ve eyleyici çıktısı olarak yazıya çevirir.

    Hasta yoksa Hasta Girişi sekmesinde analiz yapılması gerektiğini söyler.
    """
    satirlar = ["=== BU HASTA İÇİN AJAN DÖNGÜSÜ ==="]
    if not hasta_var_mi():
        satirlar.append(HASTA_YOK_MESAJI)
        return "\n".join(satirlar)

    olgular = ortak_durum["olgular"]
    satirlar.append("S — Sensörlerden algılanan hasta verileri (Hasta Girişi sekmesi):")
    for anahtar, ad in ALGI_ADLARI.items():
        if anahtar in olgular:
            satirlar.append("  - " + ad + ": " + str(olgular[anahtar]))
        else:
            satirlar.append("  - " + ad + ": bilinmiyor (ölçülmedi)")
    for anahtar in olgular:
        if anahtar not in ALGI_ADLARI:
            satirlar.append("  - " + anahtar + ": " + str(olgular[anahtar]))

    satirlar.append("")
    satirlar.append("A — Eyleyici çıktıları (karar zincirinin bu hasta için ürettikleri):")

    # 1. eylem: aciliyet derecesi atamak (Modül 5, bulanık triyaj).
    bulanik = None
    try:
        bulanik = evaluate_fuzzy_triage(ortak_durum["hasta"])
        seviye = bulanik["urgency_level"]
        aciliyet = ACILIYET_ADLARI.get(seviye, seviye) + " (" + seviye + ")"
        if bulanik["urgency_score"] is not None:
            aciliyet = aciliyet + ", skor " + str(bulanik["urgency_score"]) + " / 100"
    except (TypeError, ValueError) as hata:
        aciliyet = "hesaplanamadı (" + str(hata) + ")"
    satirlar.append("  - Aciliyet derecesi (Modül 5, bulanık triyaj): " + aciliyet)

    # 2. eylem: ön tanı / risk uyarısı (Modül 4, kural tabanlı çıkarım).
    karar = (ortak_durum["karar_olgulari"] or {}).get("decision.review_level")
    if karar is None:
        karar_yazisi = "üretilemedi (girilen değerlerle hiçbir nihai kural sağlanmadı)"
    else:
        karar_yazisi = KARAR_ADLARI.get(karar, karar) + " (" + karar + ")"
    satirlar.append("  - Ön tanı / inceleme düzeyi (Modül 4, kural tabanı): " + karar_yazisi)
    satirlar.append("  - Açıklama zinciri: Hasta Girişi / Kural Karar sekmesinde gösterilir.")

    # 3. ve 4. eylem: sevk hedefi (Modül 2) ve yatak talebi (Modül 3).
    # Koordinatör, yukarıdaki iki kararı birleştirip bu eylemleri üretir.
    try:
        plan = koordinator_plani(ortak_durum["karar_olgulari"], bulanik)
        satirlar.append(
            "  - Sevk hedefi (Modül 2, arama): " + plan["baslangic"] + " → " + plan["hedef"]
        )
        satirlar.append("      Gerekçe: " + plan["gerekce"])
        if plan["oyun_puani"] is None:
            yatak_yazisi = "bulanık skor üretilemediği için hasta oyuna katılamıyor"
        else:
            yatak_yazisi = (
                str(plan["yatak_ihtiyaci"]) + " yatak, oyun puanı "
                + str(plan["oyun_puani"]) + " (bulanık aciliyet skorundan)"
            )
        satirlar.append("  - Yatak talebi (Modül 3, kaynak paylaşımı): " + yatak_yazisi)
        satirlar.append(
            "      Rota Arama sekmesinde, yatak paylaşımı Minimax / Alfa-Beta "
            "sekmesinde bu hastayla çalıştırılır."
        )
    except (TypeError, ValueError) as hata:
        satirlar.append("  - Sevk hedefi ve yatak talebi: hesaplanamadı (" + str(hata) + ")")
    return "\n".join(satirlar)


def ajan_peas_goster():
    """Düğmeye basılınca: PEAS belgesini okur, hastayla ilişkilendirip sonuç kutusuna yazar."""
    try:
        bilgi = peas_bilgisini_oku(ajan_belge_yolu)
    except (OSError, ValueError) as hata:
        metin_kutusuna_yaz(ajan_sonuc_kutusu, "Hata: PEAS belgesi okunamadı: " + str(hata))
        return

    yazi = peas_yazisi_olustur(bilgi) + "\n\n" + hasta_ajan_yazisi_olustur()
    yazi = yazi + "\n\nBu çıktı eğitim simülasyonudur; tıbbi tanı veya tedavi önerisi değildir."
    metin_kutusuna_yaz(ajan_sonuc_kutusu, yazi)


def ajan_sekmesi_olustur(notebook):
    """Ajan / PEAS sekmesinin çerçevesini oluşturup döndürür."""
    global ajan_sonuc_kutusu

    sekme = ttk.Frame(notebook, padding=10)
    sekme.columnconfigure(0, weight=1)
    sekme.rowconfigure(2, weight=1)

    aciklama = (
        "Ajan / PEAS: Sistemin bütününü temsil eden ajanın başarı ölçütü, ortamı, eyleyicileri "
        "ve sensörleri (kaynak: docs/PEAS_ORTAM.md). Hasta Girişi sekmesinde analiz edilen "
        "hasta, ajanın sensör girdisi ve eyleyici çıktısı olarak gösterilir."
    )
    ttk.Label(sekme, text=aciklama, wraplength=900).grid(row=0, column=0, sticky="w")

    ttk.Button(sekme, text="Çalıştır", command=ajan_peas_goster).grid(
        row=1, column=0, sticky="w", pady=(8, 0)
    )

    ajan_sonuc_kutusu = tk.Text(sekme, height=20, wrap="word", font=("Consolas", 10), state="disabled")
    ajan_sonuc_kutusu.grid(row=2, column=0, sticky="nsew", pady=(8, 0))

    # Sekme açılır açılmaz PEAS tanımları görünsün (hasta yoksa uyarı da görünür).
    ajan_peas_goster()

    return sekme


def senaryo_durumu_al(senaryo_adi):
    """Senaryo adından oyun durumunu üretir.

    HASTA_SENARYOSU seçildiyse durum, Hasta Girişi sekmesinde analiz edilen
    hastadan üretilir: yatak ihtiyacını kural kararı (Modül 4), oyun puanını
    bulanık aciliyet skoru (Modül 5) belirler. Diğer senaryolar sabittir.
    Geçersiz senaryo adı KeyError, hasta yoksa ValueError verir.
    """
    if senaryo_adi != HASTA_SENARYOSU:
        return get_scenarios()[senaryo_adi]

    if not hasta_var_mi() or ortak_durum["hasta"] is None:
        raise ValueError(
            "Bu senaryo için önce Hasta Girişi sekmesinde bir hasta analiz edilmelidir."
        )
    bulanik = evaluate_fuzzy_triage(ortak_durum["hasta"])
    return hasta_oyun_durumu(ortak_durum["karar_olgulari"], bulanik)


def hasta_senaryo_notu(senaryo_adi):
    """HASTA_SENARYOSU için hastanın oyuna hangi puan ve yatakla katıldığını yazar."""
    if senaryo_adi != HASTA_SENARYOSU:
        return None
    bulanik = evaluate_fuzzy_triage(ortak_durum["hasta"])
    plan = koordinator_plani(ortak_durum["karar_olgulari"], bulanik)
    return (
        "Hasta oyuna HASTA kimliğiyle katıldı: puan "
        + str(plan["oyun_puani"]) + " (bulanık aciliyet skoru), yatak ihtiyacı "
        + str(plan["yatak_ihtiyaci"]) + "."
    )


def minimax_sonucu_olustur(senaryo_adi, derinlik):
    """Seçilen senaryoda Minimax ve Alfa-Beta'yı çalıştırıp okunaklı sözlük döndürür.

    senaryo_adi: comparison.get_scenarios() içindeki senaryo adı (yazı).
    derinlik: derinlik sınırı (tam sayı).
    Geçersiz senaryo adı KeyError, geçersiz derinlik TypeError/ValueError verir.
    """
    durum = senaryo_durumu_al(senaryo_adi)
    karsilastirma = compare_algorithms(durum, derinlik)
    minimax = karsilastirma["minimax"]
    alfa_beta = karsilastirma["alpha_beta"]

    sonuc = {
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
    not_yazisi = hasta_senaryo_notu(senaryo_adi)
    if not_yazisi is not None:
        sonuc["hasta_notu"] = not_yazisi
    return sonuc


def derinlige_gore_dugum_sayilari(senaryo_adi):
    """Senaryoda her derinlik sınırı için iki algoritmanın gezdiği düğüm sayısını döndürür.

    Dönüş: {"derinlikler": [1, 2, ...], "minimax": [...], "alfa_beta": [...]}.
    1'den başlar ve oyun ağacının tamamının gezildiği ilk derinlikte durur; daha derin
    sınırlar aynı sonucu verir. Geçersiz senaryo adı KeyError verir.
    """
    durum = senaryo_durumu_al(senaryo_adi)
    tam_agac_dugumu = compare_algorithms(durum, TAM_AGAC_DERINLIGI)["minimax"]["visited_nodes"]

    veriler = {"derinlikler": [], "minimax": [], "alfa_beta": []}
    for derinlik in range(1, TAM_AGAC_DERINLIGI + 1):
        karsilastirma = compare_algorithms(durum, derinlik)
        veriler["derinlikler"].append(derinlik)
        veriler["minimax"].append(karsilastirma["minimax"]["visited_nodes"])
        veriler["alfa_beta"].append(karsilastirma["alpha_beta"]["visited_nodes"])
        if karsilastirma["minimax"]["visited_nodes"] == tam_agac_dugumu:
            break  # Bu derinlikte oyun ağacının tamamı gezildi.
    return veriler


def minimax_karsilastir():
    """Düğmeye basılınca: seçilen senaryo ve derinlikle iki algoritmayı karşılaştırır,
    sonucu yazar ve derinlik grafiğini günceller."""
    senaryo_adi = minimax_kutulari["senaryo"].get()
    derinlik_yazisi = minimax_kutulari["derinlik"].get()

    try:
        derinlik = int(derinlik_yazisi)
        sonuc = minimax_sonucu_olustur(senaryo_adi, derinlik)
        veriler = derinlige_gore_dugum_sayilari(senaryo_adi)
    except (KeyError, TypeError, ValueError) as hata:
        metin_kutusuna_yaz(minimax_sonuc_kutusu, "Hata: " + str(hata))
        grafikler.bilgi_mesaji_ciz(
            minimax_grafik_tuvali, grafikler.DERINLIK_GRAFIGI_BASLIGI,
            "Karşılaştırma yapılamadı: " + str(hata),
        )
        return

    metin_kutusuna_yaz(minimax_sonuc_kutusu, sozlugu_yaziya_cevir(sonuc))
    grafikler.derinlik_grafigini_ciz(
        minimax_grafik_tuvali, veriler["derinlikler"], veriler["minimax"],
        veriler["alfa_beta"], derinlik, senaryo_adi,
    )


def minimax_sekmesi_olustur(notebook):
    """Minimax / Alfa-Beta sekmesinin çerçevesini oluşturup döndürür.

    Yerleşim: üstte açıklama ve seçim kutuları; altta solda sonuç yazısı, sağda derinlik grafiği.
    """
    global minimax_sonuc_kutusu, minimax_grafik_tuvali

    sekme = ttk.Frame(notebook, padding=10)
    sekme.columnconfigure(0, weight=1)   # sonuç yazısı
    sekme.columnconfigure(1, weight=3)   # grafik
    sekme.rowconfigure(2, weight=1)

    aciklama = (
        "Minimax / Alfa-Beta: Kaynak paylaşım oyununda (yatak dağıtımı) iki algoritmanın "
        "aynı derinlikte en iyi hamle, değer ve gezilen düğüm sayısı karşılaştırması. "
        "\"Bu hasta\" senaryosunda, Hasta Girişi sekmesinde analiz edilen hasta acil taraf "
        "hastası olarak oyuna katılır; puanı bulanık aciliyet skorundan (Modül 5), yatak "
        "ihtiyacı kural kararından (Modül 4) gelir. Gerçek modül: src/adversarial/."
    )
    ttk.Label(sekme, text=aciklama, wraplength=900).grid(row=0, column=0, columnspan=2, sticky="w")

    ust = ttk.Frame(sekme)
    ust.grid(row=1, column=0, columnspan=2, sticky="w", pady=(8, 0))

    sabit_senaryolar = list(get_scenarios())
    senaryo_adlari = [HASTA_SENARYOSU] + sabit_senaryolar
    ttk.Label(ust, text="Senaryo:").grid(row=0, column=0)
    senaryo_kutusu = ttk.Combobox(ust, values=senaryo_adlari, state="readonly", width=30)
    # Varsayilan secim sabit senaryo: uygulama hasta analiz edilmeden de calisir durumda acilir.
    senaryo_kutusu.set(sabit_senaryolar[0])
    senaryo_kutusu.grid(row=0, column=1, padx=(4, 12))
    minimax_kutulari["senaryo"] = senaryo_kutusu

    ttk.Label(ust, text="Derinlik sınırı:").grid(row=0, column=2)
    derinlik_kutusu = ttk.Combobox(ust, values=list(DERINLIK_SECENEKLERI), state="readonly", width=5)
    derinlik_kutusu.set("4")
    derinlik_kutusu.grid(row=0, column=3, padx=(4, 12))
    minimax_kutulari["derinlik"] = derinlik_kutusu

    ttk.Button(ust, text="Karşılaştır", command=minimax_karsilastir).grid(row=0, column=4)

    minimax_sonuc_kutusu = tk.Text(sekme, width=40, height=20, wrap="word", font=("Consolas", 10), state="disabled")
    minimax_sonuc_kutusu.grid(row=2, column=0, sticky="nsew", pady=(8, 0), padx=(0, 8))

    minimax_grafik_tuvali, grafik_alani = grafikler.grafik_alani_olustur(sekme, 6.6, 4.6)
    grafik_alani.grid(row=2, column=1, sticky="nsew", pady=(8, 0))
    grafikler.bilgi_mesaji_ciz(
        minimax_grafik_tuvali, grafikler.DERINLIK_GRAFIGI_BASLIGI,
        "Derinliğe göre karşılaştırma için 'Karşılaştır' düğmesine basın.",
    )

    return sekme


def olcum_listesi_yaz(alan_adlari):
    """Ölçüm alan adlarını '  - Nabız (heart_rate)' biçiminde satırlara çevirir."""
    if not alan_adlari:
        return ["  - yok"]
    satirlar = []
    for alan in alan_adlari:
        satirlar.append("  - " + OLCUM_ADLARI.get(alan, alan) + " (" + alan + ")")
    return satirlar


def aktif_uyelikleri_ayikla(uyelikler):
    """Üyelik derecelerinden yalnızca 0'dan büyük olanları bırakır.

    uyelikler: {"temperature": {"normal": 1.0, "hipotermi": 0.0, ...}, ...}
    Hiç aktif terimi kalmayan ölçüm sonuçtan tamamen çıkarılır; hiçbiri kalmazsa {} döner.
    """
    aktifler = {}
    for alan, dereceler in uyelikler.items():
        alan_aktifleri = {}
        for terim, derece in dereceler.items():
            if derece > 0:
                alan_aktifleri[terim] = derece
        if alan_aktifleri:
            aktifler[alan] = alan_aktifleri
    return aktifler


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
    satirlar.append("=== AKTİF ÜYELİK DERECELERİ (yalnızca 0'dan büyük olanlar) ===")
    aktif_uyelikler = aktif_uyelikleri_ayikla(sonuc["memberships"])
    if aktif_uyelikler:
        satirlar.append(sozlugu_yaziya_cevir(aktif_uyelikler, 1))
    else:
        satirlar.append("  - Aktif üyelik derecesi yok (tüm dereceler 0).")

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

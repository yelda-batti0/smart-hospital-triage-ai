"""Ajan / PEAS sekmesi için docs/PEAS_ORTAM.md belgesini okuyan yardımcı fonksiyonlar.

Belgedeki bilgiler koda kopyalanmaz; sekme her çalıştığında Markdown dosyası okunur
ve şu bölümler ayıklanır:
    "## 1. PEAS Analizi — <ajan adı>"   tablosu -> P, E, A, S tanımları
    "## 2. Ortam Karakterizasyonu"       tablosu -> ortam özellikleri
    "## 4. Karar Zinciri"                kod bloğu -> "[Modül N] ..." satırları

Belge değişirse arayüz de kendiliğinden güncel kalır. Yalnızca standart kütüphane kullanır.
"""

import os

KOK_KLASOR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PEAS_BELGE_YOLU = os.path.join(KOK_KLASOR, "docs", "PEAS_ORTAM.md")


def belgeyi_oku(yol):
    """Belgeyi UTF-8 olarak okuyup yazı döndürür. Dosya yoksa OSError verir."""
    with open(yol, encoding="utf-8") as dosya:
        return dosya.read()


def bolumu_bul(metin, baslik_basi):
    """'## ' ile başlayan ve baslik_basi ile başlayan bölümün (başlık, satırlar) ikilisini döndürür.

    Bölüm, bir sonraki '## ' başlığına kadar sürer. Bulunamazsa (None, []) döner.
    """
    baslik = None
    satirlar = []
    for satir in metin.splitlines():
        if satir.startswith("## "):
            if baslik is not None:
                break
            if satir[3:].strip().startswith(baslik_basi):
                baslik = satir[3:].strip()
            continue
        if baslik is not None:
            satirlar.append(satir)
    return baslik, satirlar


def kalin_yaziyi_temizle(yazi):
    """Markdown kalın yazı işaretlerini (**) siler ve boşlukları kırpar.

    Tek yıldız silinmez; böylece "A*" gibi algoritma adları bozulmaz.
    """
    return yazi.replace("**", "").strip()


def tablo_satirlarini_ayikla(satirlar):
    """'| sol | sag |' biçimindeki tablo satırlarını [(sol, sag), ...] listesine çevirir.

    Başlık satırı (ilk satır) ve '|---|' ayırıcı satırı atlanır.
    """
    tablo = []
    baslik_gecildi = False
    for satir in satirlar:
        satir = satir.strip()
        if not satir.startswith("|"):
            continue
        hucreler = [hucre.strip() for hucre in satir.strip("|").split("|")]
        if set("".join(hucreler)) <= set("-: "):
            continue  # |---|---| ayırıcı satırı
        if not baslik_gecildi:
            baslik_gecildi = True
            continue
        if len(hucreler) >= 2:
            tablo.append((kalin_yaziyi_temizle(hucreler[0]), kalin_yaziyi_temizle(hucreler[1])))
    return tablo


def peas_harfini_bul(boyut_adi):
    """'P — Başarı Ölçütü (...)' gibi bir addan baştaki harfi (P/E/A/S) döndürür."""
    return boyut_adi.split("—")[0].strip()


def karar_zincirini_ayikla(satirlar):
    """Karar zinciri kod bloğundaki '[Modül N] ... → ...' satırlarını sırayla döndürür."""
    adimlar = []
    for satir in satirlar:
        satir = satir.strip()
        if satir.startswith("[Modül"):
            adimlar.append(" ".join(satir.split()))
    return adimlar


def peas_bilgisini_oku(yol=PEAS_BELGE_YOLU):
    """Belgeyi okuyup PEAS bilgisini sözlük olarak döndürür.

    Dönüş:
        kaynak: okunan dosyanın yolu
        ajan: PEAS tablosunun ait olduğu ajanın adı
        peas: {"P": {"ad": ..., "tanim": ...}, "E": ..., "A": ..., "S": ...}
        ortam_ozellikleri: [(özellik, sınıflandırma ve gerekçe), ...]
        karar_zinciri: ["[Modül 5] Bulanık triyaj → aciliyet katsayısı", ...]

    Dosya yoksa OSError, PEAS tablosu bulunamazsa ValueError verir.
    """
    metin = belgeyi_oku(yol)

    peas_basligi, peas_satirlari = bolumu_bul(metin, "1. PEAS")
    if peas_basligi is None:
        raise ValueError("PEAS belgesinde '## 1. PEAS ...' bölümü bulunamadı: " + yol)

    ajan = peas_basligi.split("—")[-1].strip() if "—" in peas_basligi else peas_basligi

    peas = {}
    for boyut_adi, tanim in tablo_satirlarini_ayikla(peas_satirlari):
        peas[peas_harfini_bul(boyut_adi)] = {"ad": boyut_adi, "tanim": tanim}

    for harf in ("P", "E", "A", "S"):
        if harf not in peas:
            raise ValueError("PEAS tablosunda '" + harf + "' boyutu eksik: " + yol)

    _, ortam_satirlari = bolumu_bul(metin, "2. Ortam")
    _, zincir_satirlari = bolumu_bul(metin, "4. Karar")

    return {
        "kaynak": yol,
        "ajan": ajan,
        "peas": peas,
        "ortam_ozellikleri": tablo_satirlarini_ayikla(ortam_satirlari),
        "karar_zinciri": karar_zincirini_ayikla(zincir_satirlari),
    }

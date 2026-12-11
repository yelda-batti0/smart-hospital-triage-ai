"""Koordinatör ajan: beş modülü tek karar zincirinde birleştiren katman (Rol 1).

Hasta Girişi sekmesinde analiz edilen hasta için:
    - Modül 4'ün (kural tabanlı çıkarım) ürettiği karar olgularını,
    - Modül 5'in (bulanık triyaj) ürettiği aciliyet skorunu okur,
    - hastanın sevk edileceği hedef birimi seçer; Modül 2 (arama) rotayı bu
      hedefe göre hesaplar,
    - hastayı kıt kaynak paylaşım oyununa acil taraf hastası olarak ekler;
      Modül 3 (Minimax / Alfa-Beta) yatağı bu hastayı da hesaba katarak paylaştırır.

Bu modül kendi başına tıbbi bir karar üretmez. Diğer modüllerin ürettiği
kararları birleştirip eyleme (sevk hedefi, yatak talebi) çevirir; PEAS
belgesindeki Acil Müdahale Koordinatörü ajanının eyleyici tarafıdır.

Bu çıktılar eğitim simülasyonudur; tıbbi sevk veya tedavi kararı değildir.
"""

# Numune ve hasta hareketleri acil serviste başlar (src/search/hospital_graph.py).
BASLANGIC_BIRIMI = "ACIL"

# Karar üretilemediğinde hasta tetkik için laboratuvara yönlendirilir.
VARSAYILAN_HEDEF = "LAB"

# Oyunda hastanın kimliği; comparison.get_scenarios() içindeki A1/P1 kimlikleriyle çakışmaz.
HASTA_OYUNCU_KIMLIGI = "HASTA"

# Simülasyon varsayımı: öncelikli inceleme adayı yoğun bakımda izlem gerektirdiği
# için iki yatak kapasitesi tüketir, diğer hastalar bir yatak.
ONCELIKLI_YATAK = 2
RUTIN_YATAK = 1


def hasta_oyun_temeli():
    """Analiz edilen hasta için kıt kaynak durumu üretir.

    comparison.get_scenarios() içindeki sabit senaryolar bu iş için uygun değil:
    oradaki en güçlü acil hastanın puanı 90 ve bulanık triyajın ürettiği gerçekçi
    skorların üzerinde kaldığı için hasta sonucu hiç etkilemiyordu. Buradaki durum
    hastanın puanının gerçekten belirleyici olduğu bir yatak kıtlığı kurar:
    üç yatak, iki rakip acil hasta ve iki planlı hasta.

    Puanlar ve yatak sayıları simülasyon tasarım değerleridir.
    """
    return {
        "remaining_beds": 3,
        "emergency_patients": [
            {"id": "A1", "score": 60, "beds": 1},
            {"id": "A2", "score": 45, "beds": 1},
        ],
        "planned_patients": [
            {"id": "P1", "score": 70, "beds": 2},
            {"id": "P2", "score": 50, "beds": 1},
        ],
        "allocated_emergency": [],
        "allocated_planned": [],
        "current_player": "MAX",
    }


def _olgu(karar_olgulari, ad):
    """Karar olguları sözlüğünden tek bir olguyu güvenle okur (sözlük None olabilir)."""
    if not karar_olgulari:
        return None
    return karar_olgulari.get(ad)


def _aciliyet_seviyesi(bulanik_sonuc):
    """Bulanık sonuçtan aciliyet seviyesini okur; sonuç yoksa None döndürür."""
    if not bulanik_sonuc:
        return None
    return bulanik_sonuc.get("urgency_level")


def hedef_birim_sec(karar_olgulari, bulanik_sonuc):
    """Hastanın sevk edileceği hedef birimi ve gerekçesini seçer.

    Parametreler:
        karar_olgulari: resolve_conflicts sonucundaki "facts" sözlüğü (None olabilir).
        bulanik_sonuc: evaluate_fuzzy_triage çıktısı (None olabilir).

    Döndürür:
        (hedef_dugum, gerekce) ikilisi. Hedef, hospital_graph.nodes içinde
        bulunan bir düğüm adıdır.

    Kurallar sırayla denenir; ilk uyan kazanır. Sıra bilinçlidir: göğüs ağrısı
    ve troponin göstergesinin birlikte bulunması, aciliyet skorundan önce gelir.
    """
    karar = _olgu(karar_olgulari, "decision.review_level")
    seviye = _aciliyet_seviyesi(bulanik_sonuc)

    if _olgu(karar_olgulari, "indicator.chest_troponin_pattern") == "present":
        return "AMELIYATHANE", (
            "Göğüs ağrısı ve troponin göstergesi birlikte bulundu (Modül 4); "
            "hasta doğrudan ameliyathaneye yönlendirildi."
        )

    if seviye == "critical":
        return "YOGUN_BAKIM", (
            "Bulanık triyaj aciliyet seviyesi kritik (Modül 5); "
            "hasta yoğun bakıma yönlendirildi."
        )

    if karar == "priority_review":
        return "YOGUN_BAKIM", (
            "Kural tabanı öncelikli inceleme adayı kararı üretti (Modül 4); "
            "hasta yoğun bakıma yönlendirildi."
        )

    if karar == "routine_review":
        return VARSAYILAN_HEDEF, (
            "Kural tabanı rutin inceleme adayı kararı üretti (Modül 4); "
            "hasta tetkik için laboratuvara yönlendirildi."
        )

    return VARSAYILAN_HEDEF, (
        "Nihai karar üretilemedi; hasta varsayılan olarak tetkik için "
        "laboratuvara yönlendirildi."
    )


def hasta_oyuncu_puani(bulanik_sonuc):
    """Bulanık aciliyet skorunu kaynak paylaşım oyununun puanına çevirir.

    Oyun tamsayı puanla çalıştığı için 0-100 aralığındaki skor yuvarlanır.
    Skor üretilemediyse (ölçümler yetersiz) None döner ve hasta oyuna katılmaz.
    """
    if not bulanik_sonuc:
        return None
    skor = bulanik_sonuc.get("urgency_score")
    if skor is None:
        return None
    return int(round(skor))


def hasta_yatak_ihtiyaci(karar_olgulari):
    """Hastanın oyunda talep ettiği yatak sayısını döndürür."""
    if _olgu(karar_olgulari, "decision.review_level") == "priority_review":
        return ONCELIKLI_YATAK
    return RUTIN_YATAK


def hasta_oyun_durumu(karar_olgulari, bulanik_sonuc, temel_durum=None):
    """Analiz edilen hastayı acil taraf hastası olarak ekleyen oyun durumu döndürür.

    Parametreler:
        karar_olgulari: kural tabanının karar olguları (yatak ihtiyacını belirler).
        bulanik_sonuc: bulanık triyaj çıktısı (hastanın oyun puanını belirler).
        temel_durum: üzerine eklenecek oyun durumu; verilmezse hasta_oyun_temeli() kullanılır.

    Döndürür:
        resource_game durumu sözlüğü.

    Hatalar:
        ValueError: bulanık aciliyet skoru üretilemediyse hasta oyuna katılamaz.
    """
    puan = hasta_oyuncu_puani(bulanik_sonuc)
    if puan is None:
        raise ValueError(
            "Bulanık aciliyet skoru üretilemediği için hasta kaynak paylaşım "
            "oyununa katılamıyor. Hasta Girişi sekmesinde en az bir vital ölçüm girin."
        )

    durum = temel_durum if temel_durum is not None else hasta_oyun_temeli()
    # Giriş durumunu bozmamak için acil hasta listesinin kopyası üzerinde çalışılır.
    acil_hastalar = [dict(hasta) for hasta in durum["emergency_patients"]]
    acil_hastalar.insert(0, {
        "id": HASTA_OYUNCU_KIMLIGI,
        "score": puan,
        "beds": hasta_yatak_ihtiyaci(karar_olgulari),
    })

    yeni_durum = dict(durum)
    yeni_durum["emergency_patients"] = acil_hastalar
    yeni_durum["planned_patients"] = [dict(h) for h in durum["planned_patients"]]
    yeni_durum["allocated_emergency"] = list(durum["allocated_emergency"])
    yeni_durum["allocated_planned"] = list(durum["allocated_planned"])
    return yeni_durum


def koordinator_plani(karar_olgulari, bulanik_sonuc):
    """Hasta için koordinatörün bütün kararlarını tek sözlükte toplar.

    Arama sekmesi "baslangic" ve "hedef" alanlarını, Minimax sekmesi
    "oyun_puani" ve "yatak_ihtiyaci" alanlarını kullanır.
    """
    hedef, gerekce = hedef_birim_sec(karar_olgulari, bulanik_sonuc)
    return {
        "baslangic": BASLANGIC_BIRIMI,
        "hedef": hedef,
        "gerekce": gerekce,
        "karar": _olgu(karar_olgulari, "decision.review_level"),
        "aciliyet_seviyesi": _aciliyet_seviyesi(bulanik_sonuc),
        "oyun_puani": hasta_oyuncu_puani(bulanik_sonuc),
        "yatak_ihtiyaci": hasta_yatak_ihtiyaci(karar_olgulari),
    }

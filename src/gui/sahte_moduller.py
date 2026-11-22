"""Henüz yazılmamış modüller için GEÇİCİ (sahte veri) fonksiyonlar.

Her fonksiyon sabit bir örnek sözlük döndürür. Gerçek modül tamamlanınca
yalnızca ilgili fonksiyonun içi, gerçek modülü çağıracak şekilde değiştirilir.
Fonksiyon adları ve döndürdükleri sözlüğün anahtarları arayüz tarafından
kullanıldığı için mümkün olduğunca aynı kalmalıdır.

Bu dosyadaki hiçbir değer gerçek bir hesaplamanın sonucu değildir.
"""


def cikarim_zinciri_calistir(olgular):
    """Çıkarım zinciri (Rol 8) için sahte sonuç.

    Gerçek halinde: hasta olgularından başlayıp kuralları sırayla çalıştırır,
    koşulları sağlanan kuralların kimliklerini ve üretilen ara olguları verir.
    Şimdilik girdiden bağımsız, sabit bir örnek döndürür.
    """
    sonuc = {
        "ornek_veri": True,
        "girdi_olgulari": dict(olgular),
        "adimlar": [
            {"adim": 1, "kural": "R002", "uretilen_olgu": "risk.fever"},
            {"adim": 2, "kural": "R004", "uretilen_olgu": "risk.fast_heart_rate"},
            {"adim": 3, "kural": "R012", "uretilen_olgu": "risk.inflammation_marker"},
            {"adim": 4, "kural": "R014", "uretilen_olgu": "risk.combined_inflammation"},
            {"adim": 5, "kural": "R017", "uretilen_olgu": "decision.review_level"},
        ],
        "uygulanabilir_kural_idleri": ["R002", "R004", "R012", "R014", "R017"],
    }
    return sonuc


def ajan_peas_calistir(olgular, karar_olgulari):
    """Ajan / PEAS modülü için sahte sonuç.

    olgular: Hasta Girişi sekmesindeki patient_to_facts çıktısı.
    karar_olgulari: Kural kararındaki olgular (decision.review_level dahil olabilir).
    Gerçek halinde ajan bu bilgileri algılayıcı girdisi olarak kullanacak.
    Şimdilik yalnızca algıladığı bilgiyi geri yazar; eylem sabittir.
    """
    sonuc = {
        "ornek_veri": True,
        "algilanan_hasta_olgulari": dict(olgular),
        "algilanan_kural_karari": karar_olgulari.get("decision.review_level", "yok"),
        "ajan_tipi": "Model tabanlı refleks ajanı (örnek)",
        "peas": {
            "performans_olcutu": ["Bekleme süresi", "Doğru yönlendirme oranı"],
            "cevre": ["Acil servis", "Hasta kuyruğu", "Hastane koridorları"],
            "eyleyiciler": ["Hasta yönlendirme", "Numune taşıma robotu"],
            "algilayicilar": ["Hasta bilgileri", "Koridor durumu"],
        },
        "secilen_eylem": "Hastayı öncelikli inceleme kuyruğuna al",
    }
    return sonuc


def minimax_calistir():
    """Minimax / Alfa-Beta modülü için sahte sonuç."""
    sonuc = {
        "ornek_veri": True,
        "oyun": "Kaynak paylaşımı (örnek)",
        "minimax": {"en_iyi_hamle": "A2", "deger": 5, "gezilen_dugum": 25},
        "alfa_beta": {"en_iyi_hamle": "A2", "deger": 5, "gezilen_dugum": 11},
        "kesilen_dal_sayisi": 14,
    }
    return sonuc


def bulanik_mantik_calistir(olgular, karar_olgulari):
    """Bulanık mantık modülü için sahte sonuç.

    olgular: Hasta Girişi sekmesindeki patient_to_facts çıktısı.
    karar_olgulari: Kural kararındaki olgular (karşılaştırma için gösterilir).
    Gerçek halinde sıcaklık ve nabız gibi değerler üyelik fonksiyonlarına girecek.
    Şimdilik girdiler hastadan alınır, ama üyelik dereceleri ve skor sabittir.
    """
    sonuc = {
        "ornek_veri": True,
        "girdiler": {
            "temperature": olgular.get("temperature", "bilinmiyor"),
            "heart_rate": olgular.get("heart_rate", "bilinmiyor"),
        },
        "kural_tabanli_karar": karar_olgulari.get("decision.review_level", "yok"),
        "uyelik_dereceleri": {
            "ates": {"normal": 0.0, "yuksek": 0.8},
            "nabiz": {"normal": 0.1, "hizli": 0.7},
        },
        "bulanik_risk_skoru": 0.72,
        "bulanik_etiket": "Yüksek",
    }
    return sonuc

"""Henüz yazılmamış modüller için GEÇİCİ (sahte veri) fonksiyonlar.

Her fonksiyon sabit bir örnek sözlük döndürür. Gerçek modül tamamlanınca
yalnızca ilgili fonksiyonun içi, gerçek modülü çağıracak şekilde değiştirilir.
Fonksiyon adları ve döndürdükleri sözlüğün anahtarları arayüz tarafından
kullanıldığı için mümkün olduğunca aynı kalmalıdır.

Bu dosyadaki hiçbir değer gerçek bir hesaplamanın sonucu değildir.
"""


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

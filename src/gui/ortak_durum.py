"""Sekmeler arasında paylaşılan hasta bilgisi.

Hasta Girişi sekmesi başarılı bir analizden sonra buraya yazar; diğer
sekmeler (Ajan/PEAS, Bulanık Mantık) düğmeye basıldığında buradan okur.
Değer None ise henüz hasta analizi yapılmamıştır.
"""

ortak_durum = {
    "hasta": None,            # PatientData nesnesi
    "olgular": None,          # patient_to_facts çıktısı (sözlük)
    "karar_olgulari": None,   # resolve_conflicts sonucundaki "facts" sözlüğü
}


def hasta_bilgisini_kaydet(hasta, olgular, karar_olgulari):
    """Başarılı analizden sonra hasta bilgilerini ortak yere yazar."""
    ortak_durum["hasta"] = hasta
    ortak_durum["olgular"] = olgular
    ortak_durum["karar_olgulari"] = karar_olgulari


def hasta_bilgisini_sil():
    """Form temizlenince paylaşılan hasta bilgisini de siler."""
    ortak_durum["hasta"] = None
    ortak_durum["olgular"] = None
    ortak_durum["karar_olgulari"] = None


def hasta_var_mi():
    """Analiz edilmiş bir hasta olup olmadığını söyler."""
    return ortak_durum["olgular"] is not None

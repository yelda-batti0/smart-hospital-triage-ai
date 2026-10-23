# Smart Hospital & Triage AI

ISE 315 - Yapay Zekaya Giriş dönem projesi: Akıllı Hastane ve Otonom Acil Müdahale Sistemi.
Sistem 5 modülden oluşur: ajan/PEAS, durum uzayında arama, Minimax/Alfa-Beta, kural tabanlı çıkarım ve bulanık triyaj.

## Ekip ve Rol Dağılımı

| No | Rol | İsim | Öğrenci No | GitHub |
|----|-----|------|------------|--------|
| 1 | Proje Koordinatörü & Sistem Mimarı | Yelda Battı | B241200023 | @yelda-batti0 |
| 2 | Ajan & Durum Uzayı Modelleme Uzmanı | Rümeysa Kolukırık | B231200006 | @rumeysakolukirik |
| 3 | Bilgisiz Arama Algoritmaları Sorumlusu | Ela Tunç | B241200003 | @elatunc1 |
| 4 | Bilgili Arama Algoritmaları Sorumlusu | Ziya Coşğun | B241200031 | @Ziyacosgun |
| 5 | Rekabetçi Arama & Minimax Sorumlusu | İbrahim Can Güleç | B241200061 | @ibrahimcangulec |
| 6 | Alfa-Beta Budama & Analiz Sorumlusu | Sude Nur Yurt | B241200068 | @sudenur93 |
| 7 | Mantıksal Bilgi Tabanı Mühendisi | Furkan Uzun | B231200003 | @furkanuzunz |
| 8 | Çıkarım Motoru & Açıklama Modülü Sorumlusu | Şevval Çavuşoğlu | Y255052066 | @Sevvalcvsgl |
| 9 | Bulanık Denetim & Matematiksel Modelleme | Nasuh Erdem | B241200039 | @Nasuhrdm |
| 10 | Arayüz (GUI) & Entegrasyon / Test Sorumlusu | Atalay Durmaz | B221200371 | @Atalaydurmaz |

## Kurulum

```
git clone https://github.com/yelda-batti0/smart-hospital-triage-ai.git
cd smart-hospital-triage-ai
python -m venv .venv
# Windows: .venv\Scripts\activate    |  Mac/Linux: source .venv/bin/activate
pip install -r requirements.txt
```

Python sürümü: **3.11** (herkes aynı sürümü kullanır).

## Çalıştırma

```
python main.py
```

## Klasör Yapısı

| Klasör | İçerik | Sorumlu |
|--------|--------|---------|
| `src/agent/` | PEAS, ortam, ajan tanımı | Rol 2 |
| `src/search/` | Graf, bilgisiz ve bilgili arama | Rol 2, 3, 4 |
| `src/adversarial/` | Minimax, Alfa-Beta | Rol 5, 6 |
| `src/rules/` | Kural tabanı, çıkarım ve açıklama | Rol 7, 8 |
| `src/fuzzy/` | Bulanık denetleyici | Rol 9 |
| `src/gui/` | Arayüz | Rol 10 |
| `tests/` | Modül testleri | Herkes |
| `docs/` | Rapor, PEAS, arayüz sözleşmeleri | Rol 1 + herkes |

## Çalışma Kuralları

Ayrıntılar için [CONTRIBUTING.md](CONTRIBUTING.md) dosyasına bakın. Özet:

1. `main` dalına doğrudan push yok. Herkes kendi `feature/...` dalında çalışır, Pull Request açar.
2. Herkes kendi GitHub hesabıyla, sık ve küçük commit atar.
3. Kendi kodunu kendin yazar ve her satırını açıklayabilirsin.

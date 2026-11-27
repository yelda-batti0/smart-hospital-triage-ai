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

Python sürümü: **3.11 veya üzeri**. Geliştirme 3.11 hedeflenerek yapıldı, 3.14 üzerinde de test edildi.

## Çalıştırma

Arayüzü açmak için:

```
python main.py
```

Testleri çalıştırmak için:

```
python -m pytest tests/
```

Minimax ile Alfa-Beta karşılaştırma tablosunu terminalde görmek için:

```
python -m src.adversarial.comparison
```

## Klasör Yapısı

| Klasör | İçerik | Sorumlu |
|--------|--------|---------|
| `src/agent/` | PEAS ve ortam tanımı (belge: `docs/PEAS_SISTEM.md`) | Rol 1, 2 |
| `src/search/` | Hastane grafı, bilgisiz arama (BFS/DFS/UCS), bilgili arama (Greedy/A*) | Rol 2, 3, 4 |
| `src/adversarial/` | Kaynak paylaşım oyunu, Minimax, Alfa-Beta, karşılaştırma | Rol 5, 6 |
| `src/rules/` | Hasta modeli, kural tabanı, çıkarım motoru, açıklama | Rol 7, 8 |
| `src/fuzzy/` | Bulanık triyaj denetleyicisi (üyelik, Mamdani, centroid) | Rol 9 |
| `src/gui/` | 5 sekmeli Tkinter arayüzü | Rol 10 |
| `tests/` | Modül testleri | Herkes |
| `docs/` | Teknik belgeler, PEAS, arayüz sözleşmeleri | Rol 1 + herkes |

## Çalışma Kuralları

Ayrıntılar için [CONTRIBUTING.md](CONTRIBUTING.md) dosyasına bakın. Özet:

1. `main` dalına doğrudan push yok. Herkes kendi `feature/...` dalında çalışır, Pull Request açar.
2. Herkes kendi GitHub hesabıyla, sık ve küçük commit atar.
3. Kendi kodunu kendin yazar ve her satırını açıklayabilirsin.

## Eşzamanlı Çalışma ve Bağımlılıklar

Modüllerin çoğu birbirinden bağımsızdır, herkes hemen başlayabilir. Sadece aşağıdaki ortak formatlar ilk 2-3 gün içinde yazılı netleştirilmelidir (`docs/ARAYUZ_SOZLESMELERI.md`).

| Önce | Sonra | Neden |
|------|-------|-------|
| Rol 2: graf formatı | Rol 3, 4 | Arama algoritmaları grafı kullanır. Beklerken 5-6 düğümlük deneme grafıyla çalışabilirler. |
| Rol 7: olgu ve kural formatı | Rol 8 | Çıkarım motoru kuralların formatına göre yazılır. |
| Rol 5: oyun durumu ve ağaç | Rol 6 | Alfa-Beta, Minimax ile aynı oyun ağacında karşılaştırılacak. |
| Rol 7, 9: hasta verisi formatı | Rol 8, 9, 10 | Hasta verisi ortak kullanılır. |
| Tüm modüller | Rol 10 gerçek entegrasyon | Arayüz sahte verilerle başlar, modüller bitince bağlanır. |

Hemen paralel başlayabilenler: Rol 2, Rol 3-4 (deneme grafıyla), Rol 5, Rol 7, Rol 9, Rol 10 (iskelet).

Zaman planı: 1. hafta formatlar ve iskelet, 2-3. hafta modüller, 4. hafta entegrasyon, 5. hafta rapor ve testler, 6. hafta sunum provası.

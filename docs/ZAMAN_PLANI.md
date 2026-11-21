# Zaman Planı ve Teslim Takvimi

**Teslim tarihi: 18 Aralık 2026 (Cuma)**
Bu belge 21 Kasım 2026 tarihinde hazırlanmıştır. Kalan süre: 27 gün.

Teslim bileşenleri: kaynak kod deposu, teknik rapor, çalışır canlı demo, sözlü sunum.

---

## 1. Mevcut Durum

| No | Rol | Sorumlu | Durum |
|---|---|---|---|
| 1 | Koordinatör & Sistem Mimarı | Yelda | Repo, sözleşmeler ve sistem PEAS hazır |
| 2 | Ajan & Durum Uzayı | Rümeysa | **Tamamlandı** (graf, PEAS, belgeler, testler) |
| 3 | Bilgisiz Arama | Ela | **Tamamlandı** (BFS, DFS, UCS, veri yapıları, testler) |
| 4 | Bilgili Arama | Ziya | Başlanmadı — **engeli yok, hemen başlayabilir** |
| 5 | Minimax | İbrahim | Başlanmadı — önce oyun modeli kararı |
| 6 | Alfa-Beta | Sude | Başlanmadı — İbrahim'i bekliyor |
| 7 | Kural Tabanı | Furkan | Başlanmadı — **3 kişiyi bekletiyor** |
| 8 | Çıkarım & Açıklama | Şevval | Başlanmadı — Furkan'ı bekliyor |
| 9 | Bulanık Denetim | Nasuh | Başlanmadı — Furkan ile ortak veri formatı gerekiyor |
| 10 | Arayüz & Entegrasyon | Atalay | İskelet hazır, gerçek arayüz için formatları bekliyor |

---

## 2. Aşamalar

### Aşama 0 — Kararların kapatılması: **24 Kasım Salı'ya kadar**

Bu kararlar verilmeden üç kişi çalışmaya başlayamıyor. Kararlar WhatsApp'a yazılacak ve
`docs/ARAYUZ_SOZLESMELERI.md` dosyasına işlenecek.

| Kim | Ne karar verecek |
|---|---|
| Furkan | Hasta olgusunun temsili, kural yapısı (koşul / sonuç / öncelik), çakışma çözüm stratejisi |
| Furkan + Nasuh | Ortak hasta verisi alanları ve birimleri (yaş, ateş, nabız, tansiyon, ağrı, göğüs ağrısı, tahlil) |
| Şevval | İleri mi geri zincirleme, saf Python mu PySwip mi |
| İbrahim | Hangi kaynak üzerinden oyun, iki oyuncu kim, oyun durumu nasıl temsil edilecek |
| Nasuh | Hangi parametreler bulanıklaştırılacak, üyelik fonksiyonu tipi, çıkış aralığı |
| Yelda | Sözleşme §2'ye arama sonucu formatını işlemek, sistem PEAS PR'ını birleştirmek |

### Aşama 1 — Bağımsız modüller: **30 Kasım Pazartesi'ye kadar**

| Kim | Teslim edilecek |
|---|---|
| Ziya | Sezgisel fonksiyon, Greedy Best-First, A\*, birim testleri |
| Furkan | Tıbbi kural tabanı, çakışma önceliklendirmesi, testler |
| İbrahim | Oyun modeli (durum, hamle, son durum) ve Minimax, testler |
| Nasuh | Üyelik fonksiyonları ve bulanıklaştırma, testler |

### Aşama 2 — Bağımlı modüller: **7 Aralık Pazartesi'ye kadar**

| Kim | Teslim edilecek |
|---|---|
| Sude | Alfa-Beta budama, statik değerlendirme fonksiyonu, Minimax ile budama karşılaştırması |
| Şevval | Çıkarım motoru, Modus Ponens işletimi, açıklama mekanizması, testler |
| Nasuh | Mamdani min-max çıkarımı, Centroid durulaştırma, testler |
| Atalay | Gerçek arayüz: hasta girişi, sonuç panelleri, rota gösterimi |

**30 Kasım ve 7 Aralık tarihlerinde bütün modüller `main` dalında birleşmiş olacak.**

### Aşama 3 — Entegrasyon ve ölçüm: **8–11 Aralık**

| Kim | İş |
|---|---|
| Yelda + Atalay | `main.py` karar zinciri: triyaj → ön tanı → kaynak tahsisi → rota |
| Atalay | Karşılaştırma tablolarını üreten betik (5 arama algoritması, birden fazla hedef ve senaryo) |
| Sude | Budama kazanç tablosu (Minimax ile Alfa-Beta, aynı oyun ağacı) |
| Yelda + Atalay | En az 4 farklı demo senaryosu (farklı hasta profilleri, farklı başlangıç-hedef, kapalı koridor) |

### Aşama 4 — Rapor: **12–14 Aralık**

- **12 Aralık:** Herkes kendi modülünün rapor bölümünü yazıp gönderir. Nasuh üyelik
  fonksiyonlarının matematiksel formülasyonunu, Sude budama kazanç sayılarını,
  Ziya ve Ela karşılaştırma metriklerini mutlaka ekler.
- **14 Aralık:** Yelda bölümleri birleştirir, rol tablosunu ve PEAS bölümlerini ekler.

### Aşama 5 — Prova: **15–16 Aralık**

- **15 Aralık:** Sunum provası. 12 dakikalık akış: 0–4 dk mimari ve PEAS, 4–8 dk
  algoritmalar ve budama oranları, 8–12 dk canlı demo.
- **16 Aralık:** Savunma provası. Herkes kendi kodundan soru alır. Cevap veremeyen
  kişinin düzeltmek için iki günü kalır.

### Aşama 6 — Yedek gün: **17 Aralık**

Son düzeltmeler. Bu güne iş bırakılmaz, sadece aksayan bir şey olursa kullanılır.

---

## 3. Kişi Bazında Son Tarihler

| Kim | Karar | Modül | Rapor bölümü |
|---|---|---|---|
| Ziya | — | **30 Kasım** | 12 Aralık |
| Furkan | **24 Kasım** | **30 Kasım** | 12 Aralık |
| İbrahim | **24 Kasım** | **30 Kasım** | 12 Aralık |
| Nasuh | **24 Kasım** | **30 Kasım** (bulanıklaştırma) / **7 Aralık** (tamamı) | 12 Aralık |
| Şevval | **24 Kasım** | **7 Aralık** | 12 Aralık |
| Sude | — | **7 Aralık** | 12 Aralık |
| Atalay | — | **7 Aralık** | 12 Aralık |
| Rümeysa | Tamamlandı | Tamamlandı | 12 Aralık |
| Ela | Tamamlandı | Tamamlandı | 12 Aralık |
| Yelda | **24 Kasım** | 11 Aralık (entegrasyon) | 14 Aralık (birleştirme) |

---

## 4. Çalışma Kuralları

1. **Haftalık kontrol:** Her Pazar akşamı herkes tek cümleyle durumunu yazar.
   Kontrol günleri: 23 Kasım, 30 Kasım, 7 Aralık, 14 Aralık.
2. **Test komutu:** Kod göndermeden önce `python -m pytest tests/` çalıştırılır ve
   bütün testler geçmelidir. `unittest` komutu testlerin bir kısmını sessizce atlıyor,
   kullanılmayacaktır.
3. **Sık commit:** Son güne toplu yükleme yapılmayacak. Commit geçmişi ve katkı dağılımı
   değerlendirmeye dahildir.
4. **PR zorunlu:** `main` dalına doğrudan push yok. Herkes `feature/<konu>-rol<no>`
   dalında çalışır ve inceleme ister.
5. **Gecikme bildirimi:** Son tarihe yetişemeyecek olan, tarih geçmeden önce haber verir.
   Erken haber verilen gecikme çözülür, son gün öğrenilen gecikme çözülemez.
6. **Kendi kodun:** Herkes projeye koyduğu her satırı sözlü savunmada açıklayabilmelidir.
   Bu kriter rubrikte baraj şartıdır; açıklayamayan öğrenci o bölümden sıfır alır.

# Arayüz Sözleşmeleri (TASLAK)

Modüllerin birbirine ne verip ne aldığı burada yazılır. Her sorumlu kendi bölümünü
**ilk 2-3 gün içinde** doldurur, sonra değişiklik için koordinatöre haber verir.
Dil Python 3.11. Aşağıdaki "Karar" satırları boş bırakılmıştır, sorumlusu doldurur.

## 1. Graf formatı (Rol 2 üretir; Rol 3, 4, 10 kullanır)
- Düğüm kimliği türü (str / int): **Karar:**
- Koordinat bilgisi (x, y, kat): **Karar:**
- Kenar bilgisi (kimden, kime, maliyet): **Karar:**
- Yönlü mü, yönsüz mü: **Karar:**
- Başlangıç ve hedef nasıl verilir: **Karar:**

## 2. Arama sonucu formatı (Rol 3, 4 üretir; Rol 10 gösterir)
Her arama fonksiyonu aynı alanları döndürmeli, böylece karşılaştırma tablosu otomatik çıkar:
- yol (düğüm listesi)
- toplam yol maliyeti
- harcanan süre
- genişletilen düğüm sayısı
- OPEN / CLOSED durumu (isteğe bağlı, GUI'de göstermek için)
- **Fonksiyon imzası:** (Rol 3 ve 4 birlikte karar verir)

## 3. Hasta verisi formatı (Rol 7, 8, 9 ortak kullanır)
Alanlar, birimler ve aralıklar: yaş, tansiyon, ateş, nabız, ağrı seviyesi, göğüs ağrısı (var/yok), tahlil sonuçları
- **Karar:** (Rol 7 önerir, Rol 9 ve 8 onaylar)

## 4. Kural / olgu formatı (Rol 7 üretir; Rol 8 işletir)
- Olgu nasıl temsil edilir: **Karar:**
- Kural nasıl temsil edilir (koşullar, sonuç, öncelik): **Karar:**
- Açıklama için hangi bilgi saklanır (tetiklenen kurallar, sıra): **Karar:**

## 5. Bulanık triyaj çıktısı (Rol 9 üretir)
- Çıkış: aciliyet katsayısı (0-100 aralığı gibi): **Karar:**
- Hasta verisini hangi formatta alır: bkz. bölüm 3

## 6. Oyun durumu formatı (Rol 5 üretir; Rol 6 aynısını kullanır)
- Durum (kaynak sayıları, sıra kimde): **Karar:**
- Hamleler: **Karar:**
- Statik değerlendirme fonksiyonu girdisi/çıktısı: **Karar:**
- Not: Minimax ve Alfa-Beta **aynı oyun ağacı** üzerinde karşılaştırılacak.

## 7. Demo akışı (Rol 1 + Rol 10)
Hasta gelir → bulanık triyaj (aciliyet) → kural motoru (ön tanı + açıklama) → kaynak paylaşımı (Minimax/Alfa-Beta) → rota (arama).

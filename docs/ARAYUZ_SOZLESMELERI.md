# Arayüz Sözleşmeleri (TASLAK)

Modüllerin birbirine ne verip ne aldığı burada yazılır. Her sorumlu kendi bölümünü
**ilk 2-3 gün içinde** doldurur, sonra değişiklik için koordinatöre haber verir.
Dil Python 3.11. Aşağıdaki "Karar" satırları boş bırakılmıştır, sorumlusu doldurur.

## 1. Graf formatı (Rol 2 üretir; Rol 3, 4, 10 kullanır)

Bu bölüm numune taşıma robotunun navigasyon verisini tanımlar. Rol 2 taslağıdır; Rol 3, 4, 10 ve koordinatörle entegrasyon öncesinde paylaşılacaktır.

### 1.1. Ortak veri yapıları
- Düğüm kimliği: `str`. Geçerli kimlikler: `ACIL`, `K1`, `K2`, `K3`, `K4`, `K5`, `LAB`, `DEPO`.
- Düğüm bilgileri: `nodes[id] = {"name": str, "x": float, "y": float, "floor": int}`. x ve y metre cinsindedir; bütün düğümlerde floor = 0.
- Graf: `graph[id] = {komsu_id: gecis_suresi}` biçiminde komşuluk sözlüğü. Maliyet saniye cinsinden pozitif bir sayıdır.
- Yön: yönsüz. Her bağlantı iki düğümün komşuluk sözlüğünde aynı maliyetle bulunur. Tablodaki her bağlantı bir kez yazılmıştır.
- Başlangıç ve hedef ayrı `str` değişkenleridir: `start = "ACIL"`, `goal = "LAB"`. Her ikisi de graf içinde bulunmalıdır.
- Navigasyon durumu: robotun bulunduğu düğüm kimliği. Eylem: açık bağlantıyla bağlı bir komşuya geçiş. Hedef testi: mevcut kimliğin goal ile eşitliği.
- Başlangıç grafında tüm düğümler anahtar olarak yer alır. Komşusu kalmayan düğüm boş sözlükle korunur. Bilinmeyen düğüm kimliği geçersiz girdidir.

### 1.2. Düğümler ve koordinatlar
| Kimlik | Konum | x (m) | y (m) | Kat |
|---|---|---:|---:|---:|
| ACIL | Acil servis numune teslim noktası | 0 | 0 | 0 |
| K1 | Acil çıkış kavşağı | 0 | 10 | 0 |
| K2 | Kuzey koridor kavşağı | -10 | 10 | 0 |
| K3 | Orta koridor kavşağı | 10 | 10 | 0 |
| K4 | Güney koridor kavşağı | 10 | 20 | 0 |
| K5 | Laboratuvar yaklaşım kavşağı | 0 | 30 | 0 |
| LAB | Laboratuvar numune kabul noktası | 0 | 40 | 0 |
| DEPO | Malzeme deposu | -20 | 10 | 0 |

### 1.3. Bağlantılar
| Konum 1 | Konum 2 | Süre (s) |
|---|---|---:|
| ACIL | K1 | 10 |
| K1 | K2 | 15 |
| K1 | K3 | 10 |
| K1 | K5 | 65 |
| K2 | K5 | 35 |
| K2 | DEPO | 10 |
| K3 | K4 | 10 |
| K4 | K5 | 20 |
| K5 | LAB | 10 |

Örnek: `graph["ACIL"] = {"K1": 10}` ve `graph["K1"] = {"ACIL": 10, "K2": 15, "K3": 10, "K5": 65}`. Her iki gösterim aynı bağlantıları temsil eder; toplam yol maliyeti geçilen bağlantıların sürelerinin toplamıdır. Bunlar simülasyon değerleridir.

### 1.4. Kapalı bağlantılar ve karşılaştırma
- Ana harita korunur. Her senaryo için bağımsız komşuluk sözlükleri olan bir çalışma kopyası hazırlanır.
- Kapalı koridorun bağlantısı çalışma kopyasından iki yönde de kaldırılır; sonsuz veya negatif maliyet atanmaz.
- Düğüm kayıtları silinmez. Bir arama boyunca graf değişmez.
- Bütün algoritmalar aynı senaryonun eşdeğer, birbirinden bağımsız graf kopyalarını kullanır. Algoritmalar kendilerine verilen grafı değiştirmemelidir.
- Tekrarlanabilir karşılaştırma için komşular kimliğe göre alfabetik sıralanır. Yığın tabanlı DFS'te ziyaret sırasını korumak için ekleme sırasını arama sorumlusu düzenler. Öncelik eşitliklerinin çözümünü Rol 3 ve 4 ortak belirler.
- Algoritma fonksiyon adları, imzaları ve sonuç nesnesi bölüm 2 kapsamında Rol 3 ve 4 tarafından kesinleştirilecektir.

### 1.5. Sezgisel fonksiyonla birim uyumu
Sezgisel fonksiyon Rol 4 sorumluluğundadır. Bu haritada maliyet süre olduğu için metre cinsinden mesafe doğrudan saniyeye eklenmez. Modelin varsayımsal üst hız sınırı `v_max = 1 m/s` olarak seçilmiştir. Bütün kenar süreleri uç noktalar arasındaki Manhattan mesafesi / v_max değerinden küçük olmayacak şekilde tanımlanmıştır.

Önerilen süre alt sınırı: `h(n) = (abs(x_n - x_goal) + abs(y_n - y_goal)) / v_max`. Sonuç saniyedir. Mevcut koordinat ve maliyetlerle bu tahmin tutarlıdır ve gerçek en iyi süreyi aşmaz. Yeni kenar veya maliyet eklenirken koşul yeniden kontrol edilmelidir. Rol 4 isterse aynı birim dönüşümüyle kuş uçuşu mesafeyi kullanabilir.

### 1.6. Kontrol senaryoları
| Senaryo | Kapalı bağlantı | En düşük maliyet / beklenen durum |
|---|---|---|
| Normal | Yok | ACIL → K1 → K3 → K4 → K5 → LAB; 60 s |
| Alternatif | K3 ↔ K4 | ACIL → K1 → K2 → K5 → LAB; 70 s |
| Ulaşılamayan hedef | K5 ↔ LAB | Rota yok |

En az bağlantılı normal rota ACIL → K1 → K5 → LAB olup 3 bağlantı ve 85 saniyedir. Bu, BFS'nin en az bağlantı hedefiyle süre optimizasyonunun farkını gösterir.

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

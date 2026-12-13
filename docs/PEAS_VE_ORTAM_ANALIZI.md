# Numune Taşıma Robotu PEAS ve Ortam Analizi

Bu belge, akıllı hastane sistemi içindeki numune taşıma robotunun **yalnızca navigasyon alt ajanını** tanımlar. Triyaj, kaynak paylaşımı ve mantıksal çıkarım gibi diğer sistem modülleri ile yükleme, boşaltma veya gerçek donanım özellikleri (fiziksel motorlar, tekerlekler, batarya vb.) kapsam dışındadır.

## 1. PEAS Analizi

| Boyut | Tanım |
|---|---|
| **P — Başarı ölçütü (Performance Measure)** | Numuneyi laboratuvara ulaştırmak, yalnızca açık bağlantılardan geçmek, toplam ulaşım süresini azaltmak ve rota yoksa bunu doğru bildirmek. |
| **E — Ortam (Environment)** | Tek katlı hastane bölümü; acil servis, laboratuvar, koridor kavşakları, malzeme deposu, ameliyathane, yoğun bakım ünitesi ve açık/kapalı bağlantılar. Ameliyathane ve yoğun bakım ortak haritanın parçasıdır; robot bu birimlerden geçebilir, ancak görev hedefi laboratuvardır. |
| **A — Eyleyiciler (Actuators)** | Simülasyonda açık bağlantı üzerinden komşu düğüme ilerlemek ve hedefte durmak. |
| **S — Sensörler / Girdiler (Sensors)** | Mevcut konum, hedef, harita, bağlantı süreleri ve kapalı koridor bilgisi. Bu bilgiler simülasyon verilerinden sağlanır. |

## 2. Ortam Karakterizasyonu

Bu sınıflandırma gerçek hastanenin tamamına değil, tanımlanan navigasyon simülasyonuna aittir.

| Ortam Özelliği | Gerekçe |
|---|---|
| **Tam gözlemlenebilir** | Robot mevcut konumunu, hedefi, haritanın tamamını, bağlantı sürelerini ve kapalı bağlantıları arama başlamadan önce bilir. |
| **Deterministik** | Açık bağlantı üzerinden yapılan hareket robotu belirtilen komşu düğüme kesin olarak götürür. Geçiş süreleri sabittir; rastgele hareket hatası veya gecikme modellenmez. |
| **Ardışık** | Her hareket sonraki konumu, kullanılabilecek bağlantıları ve biriken yol maliyetini etkiler. Hareketler birbirinden bağımsız değildir. |
| **Statik** | Bir arama ve rotanın izlenmesi boyunca bağlantı durumları ve süreleri değişmez. Farklı denemeler arasında koridorların açılıp kapanması, tek bir görev içindeki ortamı dinamik yapmaz. |
| **Tek ajanlı** | Navigasyon alt modelinde tek robot vardır. Projenin diğer karar modüllerinin bulunması, bu navigasyon ortamını tek başına çok ajanlı yapmaz. |

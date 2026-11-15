# Numune Taşıma Robotu PEAS ve Ortam Analizi

Bu belge, akıllı hastane sistemi içindeki numune taşıma robotunun **yalnızca navigasyon alt ajanını** tanımlar. Triyaj, kaynak paylaşımı ve mantıksal çıkarım gibi diğer sistem modülleri ile yükleme, boşaltma veya gerçek donanım özellikleri (fiziksel motorlar, tekerlekler, batarya vb.) kapsam dışındadır.

## 1. PEAS Analizi

| Boyut | Tanım |
|---|---|
| **P — Başarı ölçütü (Performance Measure)** | Numuneyi laboratuvara ulaştırmak, yalnızca açık bağlantılardan geçmek, toplam ulaşım süresini azaltmak ve rota yoksa bunu doğru bildirmek. |
| **E — Ortam (Environment)** | Tek katlı hastane bölümü; acil servis, laboratuvar, koridor kavşakları, malzeme deposu ve açık/kapalı bağlantılar. |
| **A — Eyleyiciler (Actuators)** | Simülasyonda açık bağlantı üzerinden komşu düğüme ilerlemek ve hedefte durmak. |
| **S — Sensörler / Girdiler (Sensors)** | Mevcut konum, hedef, harita, bağlantı süreleri ve kapalı koridor bilgisi. Bu bilgiler simülasyon verilerinden sağlanır. |

# Sistem Seviyesi PEAS ve Ortam Analizi

Bu belge, **Akıllı Hastane ve Otonom Acil Müdahale Sistemi**'nin bütününü tek bir karar
verici ajan olarak ele alır ve bu ajanın PEAS analizini sunar.

Sistem, aşağıdaki beş modülü tek bir karar zinciri altında birleştirir:

1. Bulanık triyaj ile aciliyet derecelendirmesi (Modül 5)
2. Kural tabanlı çıkarım ile ön tanı ve açıklama (Modül 4)
3. Rekabetçi arama ile kıt kaynak tahsisi (Modül 3)
4. Durum uzayında arama ile hedef birime rota planlama (Modül 2)
5. Bu zincirin ajan mimarisi olarak formülasyonu (Modül 1)

Sisteme bağlı navigasyon alt ajanının (Otonom İlaç/Sedye Robotu) ayrı PEAS analizi için
bkz. `docs/PEAS_VE_ORTAM_ANALIZI.md`. İki belgenin neden ayrı tutulduğu §3'te açıklanmıştır.

---

## 1. PEAS Analizi — Acil Müdahale Koordinatörü

| Boyut | Tanım |
|---|---|
| **P — Başarı Ölçütü (Performance Measure)** | Hastaya atanan aciliyet derecesinin gerçek klinik durumla tutarlı olması; özellikle yüksek riskli hastanın düşük aciliyetle sınıflandırılmaması. Ön tanının eldeki olgularla ve kural tabanıyla çelişmemesi. Kıt kaynağın (ameliyathane, yoğun bakım yatağı) en çok ihtiyaç duyan hastaya tahsis edilmesi. Her kararın hangi kurallarla üretildiğinin adım adım gösterilebilmesi. Hastanın hedef birime ulaşma süresinin en aza indirilmesi ve rota bulunamadığında bunun doğru bildirilmesi. Kararın kabul edilebilir bir süre içinde üretilmesi. A* ile bulunan rotanın maliyetinin UCS'nin bulduğu optimal maliyetle aynı olması (ACIL→LAB için 60 s).
Alfa-Beta'nın Minimax ile aynı hamleyi, daha az düğüm genişleterek bulması (örnek senaryoda 17'ye karşı 31 düğüm).
Bulanık denetleyicinin ölçüm eksikken karar uydurmaması; eksik girdilerin missing_inputs ile raporlanması. |
| **E — Ortam (Environment)** | Tek katlı hastane yerleşkesi: acil servis, laboratuvar, ameliyathane, yoğun bakım ünitesi, koridor kavşakları ve malzeme deposu. Yerleşke içinde geçişe açık veya kapalı koridorlar bulunur. Ortamda belirsiz zamanlarda gelen hastalar, sınırlı sayıda kritik kaynak ve aynı kaynakları talep eden ikinci bir karar verici (Planlı Operasyon Yönetimi) yer alır. |
| **A — Eyleyiciler (Actuators)** | Hastaya sayısal aciliyet derecesi atamak. Ön tanı ve risk uyarısı üretmek. Karara dayanak oluşturan kural zincirini açıklama olarak sunmak. Kıt kaynağı taraflardan birine tahsis etmek. Tahsis edilen kaynağın haritadaki karşılığını hedef düğüm olarak belirleyip rota isteği oluşturmak. Üretilen bütün sonuçları kullanıcı arayüzünde göstermek. |
| **S — Sensörler / Girdiler (Sensors)** | Hasta verileri: yaş, vücut sıcaklığı, nabız, tansiyon, ağrı seviyesi, göğüs ağrısı bilgisi ve tahlil sonuçları. Kaynak durumu: boş ameliyathane ve yoğun bakım yatağı sayısı. Harita verisi: düğümler, koordinatlar, bağlantı süreleri ve kapalı koridor bilgisi. Hastanın mevcut konumu. Bu girdiler simülasyon verileri ve kullanıcı arayüzü üzerinden sağlanır. |

---

## 2. Ortam Karakterizasyonu

| Ortam Özelliği | Sınıflandırma ve Gerekçe |
|---|---|
| **Gözlemlenebilirlik** | **Kısmi gözlemlenebilir.** Hastanın gerçek klinik durumu doğrudan gözlenemez. Sistem yalnızca ölçülen belirtilere ve tahlil sonuçlarına erişir ve altta yatan duruma bunlar üzerinden çıkarım yapar. Ölçümler eksik veya sınır değerlerde olabilir; bulanık mantık modülünün varlık sebebi de bu belirsizliktir. |
| **Belirlilik** | **Stokastik.** Hastanın ne zaman, hangi şikayet ve hangi vital değerlerle geleceği önceden bilinemez. Burada bir ayrım gereklidir: sistemin *karar verme adımları* (bulanık çıkarım, kural işletimi, arama) verilen girdi için deterministiktir; stokastiklik, ajanın dış dünyadan aldığı girdilerin öngörülemezliğinden kaynaklanır. |
| **Epizodiklik** | **Ardışık.** Bir hastaya tahsis edilen yoğun bakım yatağı veya ameliyathane, sonraki hasta için artık kullanılamaz. Dolayısıyla her karar sonraki kararların seçenek kümesini daraltır; kararlar birbirinden bağımsız epizotlar değildir. |
| **Dinamiklik** | **Dinamik.** Sistem bir hasta üzerinde karar üretirken yeni hastalar gelebilir, kaynak doluluk durumu değişebilir veya bir koridor kapanabilir. Ortam, ajanın karar süresi boyunca sabit kalmaz. |
| **Ajan Sayısı** | **Çok ajanlı ve rekabetçi.** Acil Vaka Triyaj Masası ile Planlı Operasyon Yönetimi aynı kıt kaynağı talep eder ve birinin kazancı diğerinin kaybıdır. Bu yapı, kaynak tahsisinin iki oyunculu sıfır toplamlı bir problem olarak modellenmesini ve Minimax ile Alfa-Beta budamasının kullanılmasını gerektirir. |
| **Ayrıklık** | **Ayrık.** Yerleşke sonlu sayıda düğümle, kaynaklar tamsayı adetlerle, eylemler sonlu bir kümeyle temsil edilir. Vital değerler ve aciliyet katsayısı sürekli büyüklükler olsa da, durulaştırma sonrasında sonlu sayıda aciliyet kategorisine indirgenir. |

---

## 3. Neden İki Ayrı PEAS Tablosu Var

Projede iki farklı ajan tanımı bulunur: sistemin bütününü temsil eden **Acil Müdahale
Koordinatörü** (bu belge) ve sisteme bağlı **numune taşıma robotu** navigasyon alt ajanı
(`docs/PEAS_VE_ORTAM_ANALIZI.md`).

Bu ayrım bir tekrar değildir; iki ajanın ortamı farklı sınıflara girer:

| Ortam Özelliği | Navigasyon Alt Ajanı | Acil Müdahale Koordinatörü |
|---|---|---|
| Gözlemlenebilirlik | Tam | Kısmi |
| Belirlilik | Deterministik | Stokastik |
| Epizodiklik | Ardışık | Ardışık |
| Dinamiklik | Statik | Dinamik |
| Ajan sayısı | Tek ajanlı | Çok ajanlı (rekabetçi) |

Farkın kaynağı, iki ajanın **ne bildiği** ve **neyle karşılaştığıdır.** Navigasyon alt
ajanı arama başlamadan önce haritanın tamamını, bütün bağlantı sürelerini ve kapalı
koridorları bilir; tek bir görev boyunca bu bilgiler değişmez ve haritada onunla yarışan
başka bir ajan yoktur. Koordinatör ise hastanın gerçek durumunu hiçbir zaman doğrudan
göremez, ne zaman yeni hasta geleceğini bilemez ve kıt kaynak üzerinde rakip bir karar
vericiyle karşı karşıyadır.

Bu nedenle navigasyon problemi klasik arama algoritmalarıyla çözülebilirken, sistem
seviyesindeki kaynak tahsisi rekabetçi arama, belirsiz tıbbi değerlendirme ise bulanık
mantık gerektirir. İki tablo, projedeki modül seçimlerinin gerekçesini birlikte oluşturur.

---

## 4. Karar Zinciri

Sistemin eyleyicileri aşağıdaki sırayla devreye girer:

```
Hasta verisi girişi
        │
        ▼
[Modül 5] Bulanık triyaj            → aciliyet katsayısı
        │
        ▼
[Modül 4] Kural tabanlı çıkarım     → ön tanı + açıklama zinciri
        │
        ▼
[Modül 3] Minimax / Alfa-Beta       → kıt kaynak tahsisi (ameliyathane / yoğun bakım)
        │
        ▼
        └─ tahsis edilen kaynak, haritadaki hedef düğüme çevrilir
        │
        ▼
[Modül 2] Arama algoritmaları       → hedef birime en uygun rota
        │
        ▼
[Modül 10] Arayüz                    → aciliyet, ön tanı, açıklama, tahsis ve rota gösterimi
```

Kaynak tahsisi sonucunun rota isteğine dönüştürülmesi (`goal = "AMELIYATHANE"` veya
`goal = "YOGUN_BAKIM"`) proje koordinatörü (Rol 1) ile arayüz sorumlusunun (Rol 10)
ortak sorumluluğundadır. Ortak graf bu hedefleri `docs/ARAYUZ_SOZLESMELERI.md` §1.2
uyarınca desteklemektedir.

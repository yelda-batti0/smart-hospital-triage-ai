# Senaryo ve Varsayımlar

## Kapsam
Bu belge, numune taşıma robotunun navigasyon alt modülünü tanımlar. Projenin triyaj, kaynak paylaşımı ve mantıksal çıkarım modülleri ekipteki diğer sorumlular tarafından geliştirilir. Buradaki varsayımlar bütün hastane sistemine değil, bu navigasyon modeline aittir.

## 1. Senaryo ve amaç
Hastane içinde numune taşıma görevini yerine getiren bir otonom robot modellenmektedir. Robot, acil servis numune teslim noktasındaki numune paketini laboratuvar numune kabul noktasına ulaştırır. Amaç, geçişe açık bağlantıları kullanarak toplam ulaşım süresi en düşük rotayı bulmaktır. Zorunlu arama yöntemlerinin sonuçları bu ortak model üzerinde karşılaştırılacaktır; her yöntemin en düşük maliyetli rotayı bulması beklenmez.

**Rota isteği ayrımı:**
ACIL → LAB senaryosu numune taşıma robotunun örnek görevidir. Ortak hastane grafı, farklı başlangıç ve hedeflere sahip rota istekleri için de kullanılabilir (ör. ACIL → AMELIYATHANE, ACIL → YOGUN_BAKIM). AMELIYATHANE ve YOGUN_BAKIM düğümlerine yönlendirme, numune robotunun hastayı taşıdığı anlamına gelmez; bu düğümler kaynak paylaşım modülünün seçtiği hedeflerin ortak haritadaki karşılığıdır. Bu entegrasyon uygulanmıştır: `src/agent/koordinator.py` kural tabanının kararını ve bulanık aciliyet skorunu birleştirerek sevk hedefini (`AMELIYATHANE`, `YOGUN_BAKIM` veya varsayılan hedef) ve yatak talebini üretir; GUI'deki Arama sekmesi rotayı bu hedefe göre hesaplar, Minimax sekmesi ise oyun puanını ve yatak talebini kullanır.

## 2. Görevin başlangıcı ve tamamlanması
Görev, numune paketi robota yüklenmiş ve robot acil servis teslim noktasındayken başlar. Robot laboratuvar numune kabul noktasına ulaştığında görev tamamlanmış kabul edilir. Yükleme, boşaltma ve numunenin laboratuvarda işlenmesi kapsam dışındadır.

## 3. Ortam ve hareket kuralları
Robot tek katlı bir hastane bölümünde hareket eder. Acil servis, laboratuvar, koridor kavşakları, malzeme deposu, ameliyathane ve yoğun bakım ünitesi grafın düğümleridir. Geçilebilir yollar grafın kenarlarıdır. Robot yalnızca açık bir bağlantıyla bağlı komşu düğüme hareket edebilir. Başlangıç modelindeki bütün bağlantılar çift yönlüdür ve iki yönde aynı maliyete sahiptir.

## 4. Yol maliyeti
Her bağlantıya saniye cinsinden pozitif, sabit bir geçiş süresi atanır. Rota maliyeti, geçilen bağlantıların sürelerinin toplamıdır. Süreler gerçek hastane ölçümleri değil, simülasyon için belirlenen örnek değerlerdir. En az bağlantı içeren yolun en düşük süreli yol olması zorunlu değildir.

## 5. Robotun sahip olduğu bilgiler
Robot arama başlamadan önce haritanın tamamını, kendi konumunu, hedefi, bağlantı sürelerini ve kapalı bağlantıları bilir. Simülasyonda bu bilgiler harita verisi ve kullanıcı girişleriyle sağlanır.

## 6. Kapalı koridorlar ve ortamın değişimi
Kapalı bağlantılar kullanılamaz. Bir rota araması ve rotanın izlenmesi sırasında bağlantı durumları ve süreler değişmez. Farklı denemeler arasında bağlantılar açılıp kapatılabilir. Hedefe açık bir rota bulunmuyorsa sistem hedefe ulaşılamadığını bildirir.

## 7. Modelin sınırları ve hız varsayımı

**Robotun azami hız varsayımı:** Bu modelde robotun azami hızı `v_max = 1 m/s` olarak seçilmiştir.

Bu varsayım, Manhattan sezgiselinin kabul edilebilir (admissible) kalması için gereken kenar maliyet alt sınırını belirler:

```
t(u, v) >= d(u, v) / v_max
```

Burada `d(u, v) = abs(x_u - x_v) + abs(y_u - y_v)` Manhattan mesafesidir (metre), `t(u, v)` ise bağlantı geçiş süresidir (saniye).

**Önemli not:** "v_max = 1 m/s" demek tek başına Manhattan tahminini garanti etmez. Bu modelde Manhattan mesafesinin süre alt sınırı olması, her kenar maliyetinin yukarıdaki koşulu ayrıca sağlamasıyla güvence altına alınmaktadır. Mevcut tüm bağlantılarda ve eklenen yeni bağlantılarda bu koşul doğrulanmıştır.

Sezgisel fonksiyonun önerilen biçimi:
```
h(n) = (abs(x_n - x_goal) + abs(y_n - y_goal)) / v_max
```
Sonuç saniye cinsindendir. Hedef düğümde `h(goal) = 0` olur.

Navigasyon alt modelinde tek robot ve her görevde tek numune paketi vardır. Batarya tüketimi, numune sıcaklığı, bozulma, insanlarla anlık etkileşim ve çoklu teslimat sıralaması modellenmez. Robotun bir komşu düğüme hareketi kesin sonuçlu kabul edilir; rastgele gecikme veya hareket hatası eklenmez.

## 8. Sonraki çalışma ve entegrasyon
Düğüm ve bağlantı listeleri, koordinatlar, geçiş süreleri ve ortak Python veri formatı tanımlanmış olup kullanıma hazırdır. Graf formatı ve sözleşme detayları docs/ARAYUZ_SOZLESMELERI.md dosyasında, Python veri modeli ve senaryo üreticisi ise src/search/hospital_graph.py dosyasında yer almaktadır. Bu aşamada Rol 3 ve 4 (arama algoritmaları) ile Rol 10 (grafik arayüz) sorumlularının entegrasyon incelemesi ve geri bildirimi beklenmektedir.

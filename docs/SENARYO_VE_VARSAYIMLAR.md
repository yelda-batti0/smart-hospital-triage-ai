# Senaryo ve Varsayımlar

## Kapsam
Bu belge, numune taşıma robotunun navigasyon alt modülünü tanımlar. Projenin triyaj, kaynak paylaşımı ve mantıksal çıkarım modülleri ekipteki diğer sorumlular tarafından geliştirilir. Buradaki varsayımlar bütün hastane sistemine değil, bu navigasyon modeline aittir.

## 1. Senaryo ve amaç
Hastane içinde numune taşıma görevini yerine getiren bir otonom robot modellenmektedir. Robot, acil servis numune teslim noktasındaki numune paketini laboratuvar numune kabul noktasına ulaştırır. Amaç, geçişe açık bağlantıları kullanarak toplam ulaşım süresi en düşük rotayı bulmaktır. Zorunlu arama yöntemlerinin sonuçları bu ortak model üzerinde karşılaştırılacaktır; her yöntemin en düşük maliyetli rotayı bulması beklenmez.

## 2. Görevin başlangıcı ve tamamlanması
Görev, numune paketi robota yüklenmiş ve robot acil servis teslim noktasındayken başlar. Robot laboratuvar numune kabul noktasına ulaştığında görev tamamlanmış kabul edilir. Yükleme, boşaltma ve numunenin laboratuvarda işlenmesi kapsam dışındadır.

## 3. Ortam ve hareket kuralları
Robot tek katlı bir hastane bölümünde hareket eder. Acil servis, laboratuvar ve koridor kavşakları grafın düğümleridir. Geçilebilir yollar grafın kenarlarıdır. Robot yalnızca açık bir bağlantıyla bağlı komşu düğüme hareket edebilir. Başlangıç modelindeki bütün bağlantılar çift yönlüdür ve iki yönde aynı maliyete sahiptir.

## 4. Yol maliyeti
Her bağlantıya saniye cinsinden pozitif, sabit bir geçiş süresi atanır. Rota maliyeti, geçilen bağlantıların sürelerinin toplamıdır. Süreler gerçek hastane ölçümleri değil, simülasyon için belirlenen örnek değerlerdir. En az bağlantı içeren yolun en düşük süreli yol olması zorunlu değildir.

## 5. Robotun sahip olduğu bilgiler
Robot arama başlamadan önce haritanın tamamını, kendi konumunu, hedefi, bağlantı sürelerini ve kapalı bağlantıları bilir. Simülasyonda bu bilgiler harita verisi ve kullanıcı girişleriyle sağlanır.

## 6. Kapalı koridorlar ve ortamın değişimi
Kapalı bağlantılar kullanılamaz. Bir rota araması ve rotanın izlenmesi sırasında bağlantı durumları ve süreler değişmez. Farklı denemeler arasında bağlantılar açılıp kapatılabilir. Hedefe açık bir rota bulunmuyorsa sistem hedefe ulaşılamadığını bildirir.

## 7. Modelin sınırları
Navigasyon alt modelinde tek robot ve her görevde tek numune paketi vardır. Batarya tüketimi, numune sıcaklığı, bozulma, insanlarla anlık etkileşim ve çoklu teslimat sıralaması modellenmez. Robotun bir komşu düğüme hareketi kesin sonuçlu kabul edilir; rastgele gecikme veya hareket hatası eklenmez.

## 8. Sonraki çalışma ve entegrasyon
Düğüm ve bağlantı listeleri, koordinatlar, geçiş süreleri ve ortak Python veri formatı tanımlanmış olup kullanıma hazırdır. Graf formatı ve sözleşme detayları docs/ARAYUZ_SOZLESMELERI.md dosyasında, Python veri modeli ve senaryo üreticisi ise src/search/hospital_graph.py dosyasında yer almaktadır. Bu aşamada Rol 3 ve 4 (arama algoritmaları) ile Rol 10 (grafik arayüz) sorumlularının entegrasyon incelemesi ve geri bildirimi beklenmektedir.

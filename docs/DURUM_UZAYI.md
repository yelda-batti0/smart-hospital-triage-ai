# Numune Taşıma Navigasyon Problemi Durum Uzayı ve Problem Formülasyonu

Bu belge, akıllı hastane sistemi içindeki numune taşıma robotunun navigasyon alt modülü için klasik yapay zekâ problem formülasyonunu ve durum uzayı tanımını içerir.

---

## 1. Problem Formülasyonu

| Problem Bileşeni | Tanım ve Açıklama |
|---|---|
| **Durum (State)** | Robotun o an bulunduğu düğüm kimliği (ör. `ACIL`, `K1`). |
| **Durum Uzayı (State Space)** | Graf üzerindeki tüm geçerli düğümler kümesi: `{"ACIL", "K1", "K2", "K3", "K4", "K5", "LAB", "DEPO", "AMELIYATHANE", "YOGUN_BAKIM"}` (Toplam 10 durum). |
| **Başlangıç Durumu (Initial State)** | Varsayılan örnek: `ACIL` (numune taşıma görevi; numune paketi robota yüklenmiş kabul edilir). Genel rota isteklerinde haritadaki geçerli herhangi bir düğüm başlangıç olabilir. |
| **Hedef Durum (Goal State)** | Varsayılan örnek: `LAB` (numune taşıma görevi). Genel rota isteklerinde haritadaki geçerli herhangi bir düğüm hedef olabilir (ör. `AMELIYATHANE`, `YOGUN_BAKIM`). |
| **Hedef Testi (Goal Test)** | Mevcut düğüm kimliğinin hedef kimliğiyle eşit olması (`durum == goal`). |
| **Eylemler (Actions)** | Mevcut düğümden, açık bir bağlantıyla bağlı komşu düğüme geçmek. |
| **Geçiş Modeli (Transition Model)** | `move(u, v)` eylemi sonrasında yeni durum `v` olur; yalnızca `u` ile `v` arasında açık bir bağlantı varsa geçerlidir. |
| **Adım Maliyeti (Step Cost)** | Kullanılan bağlantının saniye cinsinden pozitif ve sabit geçiş süresi. |
| **Yol Maliyeti (Path Cost)** | Başlangıçtan itibaren geçilen bağlantıların sürelerinin toplamı. |
| **Amaç (Objective)** | Geçerli rotalar arasında toplam süreyi en aza indirmek. |
| **Çözüm (Solution)** | Başlangıç durumundan hedefe uzanan geçerli düğüm dizisi. |
| **Çözümsüz Durum (Failure)** | Açık bağlantılarla hedefe ulaşılamaması (rota bulunamaması). |

---

## 2. Konum Bilgisinin Yeterliliği

Navigasyon modelinde durumun yalnızca **robotun bulunduğu düğüm kimliği** olarak tanımlanması yeterlidir:

* **Sabit Bilgiler:** Hedef ve harita bir arama boyunca sabittir, dinamik olarak değişmez. Numune taşıma görevinde varsayılan hedef `LAB`'dır; genel rota isteklerinde hedef değişebilir ancak tek bir arama boyunca sabit kalır.
* **Kapsam Dışı Unsurlar:** Batarya durumu, yük değişimi ve zamana bağlı hareket kısıtları modellenmez.
* **Maliyet Takibi:** Biriken yol maliyeti durum tanımı içinde değil, arama algoritmalarının arama kaydında (düğüm veri yapısında) ayrıca tutulur.

---

## 3. Graf Yapısı ve Boyutu

* **Düğüm Sayısı:** 10 düğüm (`ACIL`, `K1`, `K2`, `K3`, `K4`, `K5`, `LAB`, `DEPO`, `AMELIYATHANE`, `YOGUN_BAKIM`).
* **Kenar Sayısı:** 12 yönsüz kenar.
* **Komşuluk Kaydı:** Komşuluk sözlüğünde her kenar iki yönde de tanımlandığı için toplam **24 komşuluk kaydı** bulunmaktadır.

`AMELIYATHANE` ve `YOGUN_BAKIM` düğümleri entegrasyon kapsamında eklenmiş olup kaynak paylaşım modülünün seçtiği hedeflerin ortak haritadaki karşılığıdır. Bu düğümler numune taşıma senaryosunun varsayılan hedefi değildir; genel rota isteklerinde kullanılabilir.

---

## 4. Örnek Çözüm (Normal Senaryo)

Hiçbir koridorun kapalı olmadığı normal senaryoda en düşük maliyetli örnek çözüm:

$$\text{ACIL} \rightarrow \text{K1} \rightarrow \text{K3} \rightarrow \text{K4} \rightarrow \text{K5} \rightarrow \text{LAB}$$

* **Toplam Maliyet:** $10 + 10 + 10 + 20 + 10 = 60\text{ saniye}$.
* **Adım Sayısı:** 5 bağlantı.

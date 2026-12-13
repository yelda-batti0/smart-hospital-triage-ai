# Arayüz Sözleşmeleri (TASLAK)

Modüllerin birbirine ne verip ne aldığı burada yazılır. Her sorumlu kendi bölümünü
**ilk 2-3 gün içinde** doldurur, sonra değişiklik için koordinatöre haber verir.
Dil Python 3.11. Aşağıdaki "Karar" satırları boş bırakılmıştır, sorumlusu doldurur.

## 1. Graf formatı (Rol 2 üretir; Rol 3, 4, 10 kullanır)

Bu bölüm ortak hastane navigasyon grafını tanımlar. Rol 2 tarafından hazırlanmıştır; Rol 3, 4, 10 ve koordinatör modülleri bu grafı kullanmaktadır.

**Rota isteği ayrımı:** `start = "ACIL"`, `goal = "LAB"` yalnızca numune taşıma robotuna ait örnek varsayılanlardır. Ortak graf, farklı başlangıç ve hedeflerle yapılan rota isteklerini (ör. ACIL → AMELIYATHANE) de karşılayabilir. `AMELIYATHANE` ve `YOGUN_BAKIM` düğümleri kaynak paylaşım modülünün seçtiği hedeflerin haritadaki karşılığıdır; numune robotunun hastayı taşıdığı anlamına gelmez. Bu entegrasyon uygulanmıştır: `src/agent/koordinator.py` kural tabanının kararını ve bulanık aciliyet skorunu birleştirerek sevk hedefini ve yatak talebini üretir (`koordinator_plani`); Arama sekmesi `baslangic`/`hedef` alanlarıyla rotayı hesaplar, Minimax sekmesi `oyun_puani` ve `yatak_ihtiyaci` alanlarını kullanır.

### 1.1. Ortak veri yapıları
- Düğüm kimliği: `str`. Geçerli kimlikler: `ACIL`, `K1`, `K2`, `K3`, `K4`, `K5`, `LAB`, `DEPO`, `AMELIYATHANE`, `YOGUN_BAKIM`.
- Düğüm bilgileri: `nodes[id] = {"name": str, "x": float, "y": float, "floor": int}`. x ve y metre cinsindedir; bütün düğümlerde floor = 0.
- Graf: `graph[id] = {komsu_id: gecis_suresi}` biçiminde komşuluk sözlüğü. Maliyet saniye cinsinden pozitif bir sayıdır.
- Yön: yönsüz. Her bağlantı iki düğümün komşuluk sözlüğünde aynı maliyetle bulunur. Tablodaki her bağlantı bir kez yazılmıştır.
- Başlangıç ve hedef ayrı `str` değişkenleridir; örnek: `start = "ACIL"`, `goal = "LAB"`. Her ikisi de graf içinde bulunmalıdır. Arama çağrıları grafı, başlangıcı ve hedefi parametre olarak almalıdır; bilgisiz aramalar `bfs/dfs/ucs(graph, start, goal)`, bilgili aramalar `greedy_best_first/a_star(graph, start, goal, heuristic, nodes)` imzasını kullanır. Haritadaki geçerli herhangi bir düğüm başlangıç veya hedef olabilir. Olmayan düğüm ile var olup erişilemeyen hedef farklı durumlardır.
- Navigasyon durumu: robotun bulunduğu düğüm kimliği. Eylem: açık bağlantıyla bağlı bir komşuya geçiş. Hedef testi: mevcut kimliğin goal ile eşitliği.
- Başlangıç grafında tüm düğümler anahtar olarak yer alır. Komşusu kalmayan düğüm boş sözlükle korunur. Bilinmeyen düğüm kimliği geçersiz girdidir.

### 1.2. Düğümler ve koordinatlar
Koordinatlar simülasyon tasarımı değerleridir; gerçek hastane ölçümleri değildir.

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
| AMELIYATHANE | Ameliyathane *(entegrasyon için eklendi)* | 20 | 20 | 0 |
| YOGUN_BAKIM | Yoğun bakım ünitesi *(entegrasyon için eklendi)* | 20 | 10 | 0 |

### 1.3. Bağlantılar
Bağlantı süreleri simülasyon değerleridir. Her kenarda `t(u,v) >= (|x_u - x_v| + |y_u - y_v|) / v_max` (v_max = 1 m/s) koşulu sağlanmıştır.

| Konum 1 | Konum 2 | Süre (s) | Manhattan / v_max (s) |
|---|---|---:|---:|
| ACIL | K1 | 10 | 10 |
| K1 | K2 | 15 | 10 |
| K1 | K3 | 10 | 10 |
| K1 | K5 | 65 | 20 |
| K2 | K5 | 35 | 30 |
| K2 | DEPO | 10 | 10 |
| K3 | K4 | 10 | 10 |
| K4 | K5 | 20 | 20 |
| K5 | LAB | 10 | 10 |
| K4 | AMELIYATHANE | 10 | 10 |
| K3 | YOGUN_BAKIM | 10 | 10 |
| K4 | YOGUN_BAKIM | 20 | 20 |

Örnek: `graph["ACIL"] = {"K1": 10}` ve `graph["K1"] = {"ACIL": 10, "K2": 15, "K3": 10, "K5": 65}`. Toplam yol maliyeti geçilen bağlantıların sürelerinin toplamıdır.

### 1.4. Kapalı bağlantılar ve karşılaştırma
- Ana harita korunur. Her senaryo için bağımsız komşuluk sözlükleri olan bir çalışma kopyası hazırlanır.
- Kapalı koridorun bağlantısı çalışma kopyasından iki yönde de kaldırılır; sonsuz veya negatif maliyet atanmaz.
- Düğüm kayıtları silinmez. Bir arama boyunca graf değişmez.
- Bütün algoritmalar aynı senaryonun eşdeğer, birbirinden bağımsız graf kopyalarını kullanır. Algoritmalar kendilerine verilen grafı değiştirmemelidir.
- Tekrarlanabilir karşılaştırma için komşular kimliğe göre alfabetik sıralanır. Yığın tabanlı DFS'te ziyaret sırasını korumak için ekleme sırasını arama sorumlusu düzenler. Öncelik eşitliklerinin çözümünü Rol 3 ve 4 ortak belirler.
- Algoritma fonksiyon adları, imzaları ve sonuç nesnesi bölüm 2 kapsamında Rol 3 ve 4 tarafından kesinleştirilecektir.

### 1.5. Sezgisel fonksiyonla birim uyumu
Sezgisel fonksiyon Rol 4 sorumluluğundadır. Bu haritada maliyet süre olduğu için metre cinsinden mesafe doğrudan saniyeye eklenmez. Modelin varsayımsal üst hız sınırı `v_max = 1 m/s` olarak seçilmiştir. Bütün kenar süreleri (eski ve yeni) uç noktalar arasındaki Manhattan mesafesi / v_max değerinden küçük olmayacak şekilde tanımlanmıştır (bkz. §1.3 tablosundaki "Manhattan / v_max" sütunu).

**Önemli not:** "v_max = 1 m/s" demek tek başına Manhattan tahminini garanti etmez. Bu modelde Manhattan mesafesinin süre alt sınırı olması, her kenar maliyetinin `t(u,v) >= (|x_u - x_v| + |y_u - y_v|) / v_max` koşulunu ayrıca sağlamasıyla güvence altına alınmaktadır.

Önerilen süre alt sınırı: `h(n) = (abs(x_n - x_goal) + abs(y_n - y_goal)) / v_max`. Sonuç saniyedir; `h(goal) = 0`. Bu tahmin gerçek en iyi süreyi aşmaz. Yeni kenar veya maliyet eklenirken koşul yeniden kontrol edilmelidir. Rol 4 isterse aynı birim dönüşümüyle kuş uçuşu mesafeyi kullanabilir.

### 1.6. Kontrol senaryoları
Numune taşıma (ACIL → LAB) senaryoları:

| Senaryo | Kapalı bağlantı | En düşük maliyet / beklenen durum |
|---|---|---|
| Normal | Yok | ACIL → K1 → K3 → K4 → K5 → LAB; 60 s |
| Alternatif | K3 ↔ K4 | ACIL → K1 → K2 → K5 → LAB; 70 s |
| Ulaşılamayan hedef | K5 ↔ LAB | Rota yok |

En az bağlantılı normal rota ACIL → K1 → K5 → LAB olup 3 bağlantı ve 85 saniyedir. Bu, BFS'nin en az bağlantı hedefiyle süre optimizasyonunun farkını gösterir.

Yeni hedef senaryoları (rota geçerliliği doğrulanmış, uygulamayı arama rolleri gerçekleştirir):

| Hedef | Örnek geçerli rota | Toplam süre (s) |
|---|---|---:|
| AMELIYATHANE | ACIL → K1 → K3 → K4 → AMELIYATHANE | 40 |
| YOGUN_BAKIM | ACIL → K1 → K3 → YOGUN_BAKIM | 30 |

**Graf boyutu:** 10 düğüm, 12 yönsüz kenar, 24 komşuluk kaydı.

## 2. Arama sonucu formatı (Rol 3, 4 üretir; Rol 10 gösterir)
Her arama fonksiyonu aynı alanları döndürmeli, böylece karşılaştırma tablosu otomatik çıkar:
- yol (düğüm listesi)
- toplam yol maliyeti
- harcanan süre
- genişletilen düğüm sayısı
- OPEN / CLOSED durumu (isteğe bağlı, GUI'de göstermek için)
- **Fonksiyon imzası:** (Rol 3 ve 4 birlikte karar verir)

## 3. Hasta verisi formatı (Rol 7, 8, 9 ortak kullanır)

Rol 7 Aşama 1 hasta sözleşmesi: `src/rules/patient_model.py` içindeki
`PatientData` dataclass kullanılır. Rol 8 ve Rol 9 ile entegrasyon bu ortak
model üzerinden yapılacaktır; sözleşme koordinatör ve ilgili rollerle paylaşılır.

**Bütün sayısal aralıklar eğitim amaçlı simülasyon sınırlarıdır. Klinik normal
aralıkları veya tanı eşikleri değildir.** Sınırlar dahildir; bu model tanı,
risk sınıfı veya aciliyet katsayısı üretmez.

### 3.1. Hasta alanları

| Alan | Saklanan Python türü | Birim | Kabul edilen aralık / anlam | Varsayılan |
|---|---|---|---|---|
| `age` | `int` | yıl | 0–120 | Zorunlu |
| `temperature` | `float \| None` | °C | 30–45 | `None` |
| `heart_rate` | `int \| None` | bpm | 20–250 | `None` |
| `systolic_bp` | `int \| None` | mmHg | 40–300 | `None` |
| `diastolic_bp` | `int \| None` | mmHg | 20–200 | `None` |
| `pain_level` | `int \| None` | 0–10 ölçeği | 0–10 | `None` |
| `chest_pain` | `bool \| None` | Yok | `True`: var, `False`: yok, `None`: bilinmiyor | `None` |
| `lab_results` | `dict[str, float \| bool]` | Tahlile bağlı | Desteklenen anahtarlar §3.2'de | Bağımsız boş sözlük |

- Sıcaklık için `int` veya `float` girdi kabul edilir; değer `float` saklanır.
  Tamsayı alanlarında `80.0` gibi kesirsiz `float` değerler de reddedilir.
- Sayısal alanlarda `bool`, metin ve diğer türler kabul edilmez. NaN ve
  pozitif/negatif sonsuz değerler reddedilir; metinden sayıya dönüşüm yapılmaz.
- İki tansiyon değeri de verilmişse `systolic_bp > diastolic_bp` olmalıdır.
  Yalnız birinin bilindiği durum kabul edilir; diğeri `None` kalır.
- Yanlış türlerde `TypeError`; sınır, sonluluk, tansiyon ilişkisi veya
  desteklenmeyen tahlil anahtarı hatalarında `ValueError` üretilir. Tamsayı
  alanına verilen NaN/sonsuz `float`, tür hatasıdır.
- Doğrulama nesne oluşturulurken yapılır. Model değiştirilebilir bir dataclass'tır;
  sonradan doğrudan alan ataması doğrulama çalıştırmaz. Yeni girdiler için yeni
  `PatientData` oluşturulmalıdır.

### 3.2. Desteklenen tahliller

Tahlil tanımları modüldeki `LAB_TESTS` sözlüğünde tutulur.

| Anahtar | Saklanan tür | Birim | Simülasyon sınırı / anlam |
|---|---|---|---|
| `glucose` | `float` | mg/dL | 0–1000 |
| `crp` | `float` | mg/L | 0–500 |
| `troponin_positive` | `bool` | Yok | Dışarıdan sağlanan pozitif/negatif bulgu |

Sayısal tahliller `int` veya `float` alır ve `float` saklanır; `bool`, NaN ve
sonsuz değerler kabul edilmez. `troponin_positive` yalnızca `bool` alır;
sayısal troponin ölçümünden bu model içinde türetilmez. Otomatik birim dönüşümü
yapılmaz. Anahtarlar `str` olmalı; bilinmeyen anahtarlar reddedilir.

Eksik tahlil sözlükte bulunmaz; tahlil değeri olarak `None` kabul edilmez.
`lab_results=None` geçersizdir; tahlil yoksa `{}` kullanılır. Varsayılan sözlük
`default_factory=dict` ile her hastada ayrı oluşturulur. Dışarıdan verilen
sözlük de kopyalanır; çağıranın sözlüğü değiştirilmez.

### 3.3. Başlangıç olguları ve eksik veri

Fonksiyon: `patient_to_facts(patient: PatientData) -> dict[str, int | float | bool]`.

- Bilinen hasta alanları aynı adla aktarılır: `age`, `temperature` vb.
- Tahliller `lab.glucose`, `lab.crp`, `lab.troponin_positive` adlarıyla aktarılır;
  hasta alanlarıyla isim çakışması oluşmaz.
- `None` ölçümler ve bulunmayan tahliller sonuç sözlüğüne eklenmez. Bilinmeyen
  bir değer `False`, sıfır veya normal bulgu olarak değerlendirilmez.
- Açıkça verilmiş `False` ve sıfır korunur. Örneğin `chest_pain=False` bilinen
  olumsuz bulgudur; `chest_pain=None` bilinmeyendir.
- Yeni bir olgu sözlüğü döner; hasta nesnesi ve tahlil sözlüğü değiştirilmez.
  Fonksiyon yalnızca veri aktarır; çıkarım veya koşul değerlendirmesi yapmaz.

### 3.4. Örnek kullanım

```python
from src.rules.patient_model import PatientData, patient_to_facts

patient = PatientData(
    age=45,
    temperature=37.2,
    heart_rate=80,
    systolic_bp=120,
    diastolic_bp=80,
    pain_level=3,
    chest_pain=False,
    lab_results={"glucose": 95.0, "troponin_positive": False},
)
facts = patient_to_facts(patient)
# {"age": 45, "temperature": 37.2, "heart_rate": 80,
#  "systolic_bp": 120, "diastolic_bp": 80, "pain_level": 3,
#  "chest_pain": False, "lab.glucose": 95.0,
#  "lab.troponin_positive": False}

partial_patient = PatientData(age=30)
partial_facts = patient_to_facts(partial_patient)
# {"age": 30}; eksik ölçümlerden olumsuz bulgu üretilmez.
```

## 4. Kural / olgu formatı (Rol 7 üretir; Rol 8 işletir)

Rol 7 kataloğu `src/rules/knowledge_base.py`, çakışma çözümü
`src/rules/conflict_resolution.py` dosyasındadır.
**Bütün kurallar ve eşikler eğitim amaçlı simülasyon içindir; gerçek klinik
teşhis, tedavi veya triyaj standardı olarak kullanılamaz.** `priority`, kural
önceliğidir; bulanık modülün aciliyet katsayısı değildir.

### 4.1. Kural yapısı

Katalog bir kural sözlükleri listesidir. Her sözlük tam olarak şu alanları içerir:

| Alan | Tür | Sözleşme |
|---|---|---|
| `id` | `str` | Benzersiz `R001`–`R999` kimliği |
| `name` | `str` | Boş olmayan kural adı |
| `conditions` | `list[dict]` | Boş olmayan koşullar; hepsi AND ile birleşir |
| `conclusion` | `dict` | Tek sonuç: `{"fact": olgu_adı, "value": değer}` |
| `priority` | `int` | Pozitif; `bool` kabul edilmez |
| `explanation` | `str` | Boş olmayan sabit simülasyon gerekçesi |

Her koşul tam olarak `field`, `operator`, `value` alanlarını içerir. Desteklenen
işleçler: `==`, `!=`, `<`, `<=`, `>`, `>=`. Mantıksal olgularda yalnızca `==`
ve `!=` geçerlidir. OR için aynı sonucu üreten ayrı kurallar yazılır.
Koşullar veri olarak tutulur; `eval` veya dinamik kod çalıştırma kullanılmaz.

Tamsayı girdilerinin koşul sabitleri `int`, mantıksal girdilerinki `bool`
olmalıdır. Sıcaklık ve sayısal tahlil koşulları sonlu `int` veya `float` alır;
sayısal sabit olarak `bool` kabul edilmez. `None` koşul sabiti olamaz.

Örnek kural (katalogdaki R015):

```python
{
    "id": "R015",
    "name": "Göğüs ağrısı ve tahlil birleşimi",
    "conditions": [
        {"field": "risk.chest_pain", "operator": "==", "value": True},
        {"field": "risk.positive_troponin", "operator": "==", "value": True},
    ],
    "conclusion": {"fact": "risk.chest_lab_combination", "value": True},
    "priority": 90,
    "explanation": "Simülasyonda göğüs ağrısı ve pozitif tahlil birlikte ayrı bir risk göstergesidir; tanı değildir.",
}
```

### 4.2. Olgu adları ve sonuçların ayrımı

- Başlangıç olguları yalnızca §3'teki `patient_to_facts(patient)` üzerinden alınır:
  `age`, `temperature`, `heart_rate`, `systolic_bp`, `diastolic_bp`, `pain_level`,
  `chest_pain`, `lab.glucose`, `lab.crp`, `lab.troponin_positive`.
  Anahtar ve tür sözlüğü `INPUT_FACT_TYPES` sabitindedir.
- Ara risk adları `INTERMEDIATE_FACTS` içinde tanımlıdır. Kurallar bunları
  yalnızca `True` olarak üretir; yoklukları `False` anlamına gelmez.
  Birden fazla bağımsız risk aynı anda korunabilir.
- Nihai alan `decision.review_level` olup izin verilen değerleri
  `priority_review` ve `routine_review`'dur (`FINAL_FACT_VALUES`). Bunlar aynı
  alanın birbirini dışlayan **aday** değerleridir. Bu alanın adı, değerleri
  ve R017–R020 davranışı korunmuştur.
- Ek nihai `indicator.*` alanları aşağıdaki risk göstergelerini taşır. Her biri
  `str` türünde yalnız `"present"` değerini kabul eder; farklı alanlar aynı
  hastada birlikte bulunabilir. Yoklukları negatif bulgu veya risksizlik
  anlamına gelmez. Bunlar eğitim simülasyonu göstergeleridir, klinik teşhis
  veya kesin ön tanı değildir.
- Bütün nihai alanlar `FINAL_FACT_VALUES` içinde tanımlıdır. Hiçbiri koşul
  olarak kullanılamaz; doğrulama bunu reddeder.
- Kurallar başlangıç ölçümlerini değiştiremez. Aynı ara sonuç birden fazla
  kuralla desteklenebilir; motor destekleyen kural kimliklerini korumalıdır.

| Ek nihai olgu | Tür / değer | Kaynak ara olgu | Anlam |
|---|---|---|---|
| `indicator.inflammatory_pattern` | `str`, `"present"` | `risk.combined_inflammation == True` | Ateş, hızlı nabız ve CRP birleşik risk göstergesi |
| `indicator.chest_troponin_pattern` | `str`, `"present"` | `risk.chest_lab_combination == True` | Göğüs ağrısı ve pozitif troponin birleşik risk göstergesi |
| `indicator.age_low_bp_pattern` | `str`, `"present"` | `risk.age_pressure_combination == True` | İleri yaş ve düşük tansiyon birleşik risk göstergesi |

### 4.3. Kural kataloğu

Tablodaki bütün koşullar birlikte sağlanmalıdır. Ara sonuçlar `True` değerindedir.
Eşikler hasta modelinin geçerlilik sınırlarından farklı olarak yalnızca demo
kural eşikleridir; yaş gruplarına göre klinik uyarlama yapılmamaktadır.
Katalog 23 kuraldır: mevcut R001–R020 aynen korunmuş, R021–R023 eklenmiştir.
Yeni kurallar ölçümleri yeniden hesaplamaz; R014–R016'nın ara sonuçlarını kullanır.

| Kimlik | Koşullar | Sonuç | Öncelik |
|---|---|---|---:|
| R001 | `age >= 65` | `risk.advanced_age` | 30 |
| R002 | `temperature >= 38` | `risk.fever` | 40 |
| R003 | `temperature < 35` | `risk.low_temperature` | 55 |
| R004 | `heart_rate > 100` | `risk.fast_heart_rate` | 40 |
| R005 | `heart_rate < 50` | `risk.slow_heart_rate` | 50 |
| R006 | `systolic_bp < 90` | `risk.low_blood_pressure` | 65 |
| R007 | `systolic_bp >= 160`, `diastolic_bp >= 100` | `risk.high_blood_pressure` | 55 |
| R008 | `pain_level >= 7` | `risk.severe_pain` | 50 |
| R009 | `chest_pain == True` | `risk.chest_pain` | 60 |
| R010 | `lab.glucose < 70` | `risk.low_glucose` | 65 |
| R011 | `lab.glucose >= 200` | `risk.high_glucose` | 50 |
| R012 | `lab.crp >= 10` | `risk.inflammation_marker` | 40 |
| R013 | `lab.troponin_positive == True` | `risk.positive_troponin` | 80 |
| R014 | `risk.fever == True`, `risk.fast_heart_rate == True`, `risk.inflammation_marker == True` | `risk.combined_inflammation` | 70 |
| R015 | `risk.chest_pain == True`, `risk.positive_troponin == True` | `risk.chest_lab_combination` | 90 |
| R016 | `risk.advanced_age == True`, `risk.low_blood_pressure == True` | `risk.age_pressure_combination` | 80 |
| R017 | `risk.combined_inflammation == True` | `decision.review_level = priority_review` | 80 |
| R018 | `risk.chest_lab_combination == True` | `decision.review_level = priority_review` | 100 |
| R019 | `risk.age_pressure_combination == True` | `decision.review_level = priority_review` | 90 |
| R020 | `temperature >= 36`, `temperature < 38`, `heart_rate >= 60`, `heart_rate <= 100`, `pain_level <= 3`, `chest_pain == False` | `decision.review_level = routine_review` | 10 |
| R021 | `risk.combined_inflammation == True` | `indicator.inflammatory_pattern = present` | 80 |
| R022 | `risk.chest_lab_combination == True` | `indicator.chest_troponin_pattern = present` | 100 |
| R023 | `risk.age_pressure_combination == True` | `indicator.age_low_bp_pattern = present` | 90 |

R020 yalnızca listelenen ölçümlere dayanan bir adaydır; diğer risklerin yokluğunu
veya hastanın sağlıklı olduğunu belirtmez. Hiçbir kuralın eşleşmemesi de
"sağlıklı" veya otomatik rutin karar anlamına gelmez.

### 4.4. Rol 8 entegrasyon sözleşmesi

1. Girdiyi `patient_to_facts(patient)` ile, kataloğu `get_rules()` ile al.
   Katalog kimlik sırasındadır; önceliğe göre sıralanmış değildir. Hasta nesnesini
   ve ortak kataloğu değiştirme; her hasta için ayrı çalışma olguları kullan.
2. Önce koşulun olgusu mevcut mu ve değeri biliniyor mu kontrol et. Eksik veya
   `None` bir olgu, **`!=` dahil hiçbir işleçte** koşulu sağlamaz. Örneğin eksik
   `chest_pain`, `chest_pain != False` koşulunu sağlamaz. Açıkça verilmiş
   `False` ve sıfır ise bilinen değerlerdir.
3. Bir kural ancak bütün koşulları sağlandığında uygulanabilir. Mevcut Rol 8
   API'si `separate_rules`, `forward_chaining`, `evaluate_final_rules` ile
   çalışır (`src/rules/inference_engine.py`). `separate_rules`, ek nihai
   alanları `FINAL_FACT_VALUES` üzerinden tanır; motor kodu değişmemiştir.
4. Ara riskleri çalışma olgularına ekle; başlangıç olgularını değiştirme.
   Aynı kuralı aynı hasta değerlendirmesinde tekrar tekrar çalıştırma ve yeni
   ara olgu oluşmadığında ara olgu zincirlemesini bitir.
5. Ara olgular tamamlandıktan sonra nihai kuralları değerlendir. Nihai adayları
   olgu sözlüğünde birbirinin üzerine yazma; kural kimliği, sonuç ve öncelik
   bilgileriyle ayrı listede tut. Nihai adaylar başka kuralı tetiklemez.
6. Nihai aday listesini `resolve_conflicts(candidates)` fonksiyonuna ver.
   Yüksek `priority` önce, eşitlikte `id` artan sıra uygulanır. Aynı nihai
   değeri destekleyen bütün kimlikler korunur; farklı değer önerenler elenir.
   Ara riskler çalışma olgularında korunur. İstenirse uygulanmış ara kurallar
   da listeye eklenebilir; bağımsız sonuçlar çözümde birlikte yer alır.
7. İz kaydı için kuralın `id`, `name`, `explanation` alanlarını, kullanılan
   olguları ve değerlerini, sonucu ve tetiklenme sırasını sakla. Sabit açıklama
   metni katalogdan gelir; dinamik açıklama ve iz mekanizması Rol 8'e aittir.

`decision.review_level`, Rol 9'un aciliyet çıktısı değildir ve onu değiştirmez.
`indicator.*` alanları da bulanık çıktıyı değiştirmez. §5'teki bulanık çıktı
sözleşmesine bağlı kural eklenmemiştir.

### 4.5. Beklenen zincirleme örnekleri ve doğrulama API'si

Örnek hasta: `PatientData(age=70, temperature=39.0, heart_rate=110,
lab_results={"crp": 20.0})`. Mevcut Rol 8 motoruyla test edilen bağlantılar:

```text
temperature=39 → R002 → risk.fever=True ──────────────────┐
heart_rate=110 → R004 → risk.fast_heart_rate=True ─────────┼→ R014
lab.crp=20    → R012 → risk.inflammation_marker=True ─────┘
                     → risk.combined_inflammation=True
                     → R017 → decision.review_level=priority_review (aday)
                     → R021 → indicator.inflammatory_pattern=present
age=70        → R001 → risk.advanced_age=True (bağımsız olarak korunur)
```

Çakışma demosu için `age=70`, `temperature=37`, `heart_rate=80`,
`systolic_bp=85`, `diastolic_bp=50`, `pain_level=2`, `chest_pain=False`
girdileri seçilebilir. Statik kural yapısına göre R001 ve R006 → R016 → R019
öncelikli adayı, R020 rutin adayı destekler. Motor bu adayları ürettikten sonra
`resolve_conflicts` inceleme alanında R019'u seçer. R023 ayrıca
`indicator.age_low_bp_pattern="present"` üretir; bu bağımsız gösterge elenmez.
Bu akış mevcut Rol 8 motoruyla entegrasyon testinde doğrulanmıştır.

- `validate_rule(rule: dict) -> None`: Tek kuralın alanlarını, kimlik biçimini,
  koşullarını, olgu türlerini, sonuçlarını ve pozitif önceliğini doğrular.
- `validate_knowledge_base(rules: list[dict]) -> None`: Boş olmayan listeyi,
  her kuralı ve kimliklerin benzersizliğini doğrular.
- `get_rules() -> list[dict]`: Doğrulamadan sonra kataloğun bağımsız derin
  kopyasını verir; iç içe koşul/sonuç sözlükleri de paylaşılmaz.

Yanlış türlerde `TypeError`, geçersiz yapı veya değerlerde `ValueError`
üretilir. Doğrulama semantik/klinik doğruluk, koşulların hasta üzerinde
eşleşmesi, bütün olası döngüler veya uçtan uca çıkarım garantisi vermez.
Katalog testleri kural yapısını, örnek zincirlerin statik bağlantılarını,
ara olgu grafiğinin döngüsüzlüğünü ve başlangıç adlarından yapısal
erişilebilirliği doğrular. Yapısal erişilebilirlik, sayısal koşulların aynı
hastada gerçekten sağlanabilir olduğunu kanıtlamaz. Ayrı çakışma çözümü
testleri uygulanabilir kabul edilen adayları kullanır. Yeni
`tests/test_risk_indicators.py` testleri ise gerçek hasta simülasyonlarıyla
mevcut Rol 8 motorunu ve açıklama API'sini uçtan uca çalıştırır; aynı girdide
R001–R020 ile yeni kataloğun inceleme düzeyi sonuçlarını da karşılaştırır.

### 4.6. Çakışma çözümü API'si

- `sort_rules(rules: list[dict]) -> list[dict]`: Geçerli kuralları `priority`
  azalan, eşitlikte `id` artan sırada döndürür. Koşulları değerlendirmez.
- `resolve_conflicts(candidates: list[dict]) -> dict`: Rol 8'in koşulları
  sağlanmış olarak belirlediği **tam kural sözlüklerini** alır; aynı olgu için
  ilk sıradaki değeri seçer. Nihai adaylar ara zincirleme bittikten sonra verilir.

Her iki fonksiyon girdi listesini ve iç içe kural sözlüklerini değiştirmez;
sonuçlardaki kurallar bağımsız derin kopyalardır. Boş liste kabul edilir.
Boş olmayan listeler `validate_knowledge_base` ile doğrulanır; geçersiz
türler `TypeError`, geçersiz değer/yapı veya tekrarlanan ID'ler `ValueError`
üretir. Yalnız ID ya da daraltılmış sonuç sözlüğü aday yerine geçmez.

`resolve_conflicts` dönüşü:

| Anahtar | Biçim | Anlam |
|---|---|---|
| `facts` | `{olgu_adı: değer}` | Seçilen sonuçlar; yalnız verilen adayların sonuçlarını içerir |
| `supporting_rules` | `{olgu_adı: [ID, ...]}` | Seçilen değeri destekleyen bütün adaylar |
| `winners` | `{olgu_adı: kural}` | Seçilen değerin en öncelikli temsilci kuralı; bütün alanlarıyla |
| `rejected` | `{olgu_adı: [kural, ...]}` | Farklı değer önerdiği için elenen adaylar; bütün alanlarıyla |

Destekleyici ID'ler ve elenen kurallar öncelik/ID sırasındadır. Aynı değeri
destekleyen düşük öncelikli bir aday elenmez. Elenen aday bulunmayan bir olgu
için `rejected[olgu_adı]` boş listedir. Kazanan ve elenen kayıtlar açıklama
için `id`, `name`, `priority`, `conclusion`, `explanation` bilgilerini taşır;
gerçek tetiklenme sırası ve kullanılan ölçümler Rol 8'in iz kaydından gelir.

Boş sonuç: `{"facts": {}, "supporting_rules": {}, "winners": {}, "rejected": {}}`.
Başlangıç olguları bu çıktıya otomatik eklenmez. Yalnız nihai kurallar verilirse
Rol 8 ara riskleri mevcut çalışma olgularında ayrıca korumalıdır.

```python
from src.rules.knowledge_base import get_rules
from src.rules.conflict_resolution import resolve_conflicts

by_id = {rule["id"]: rule for rule in get_rules()}
# Yalnız çözüm API'si demosu: adayların koşulları burada değerlendirilmez.
result = resolve_conflicts([by_id["R020"], by_id["R018"]])
assert result["facts"] == {"decision.review_level": "priority_review"}
assert result["supporting_rules"]["decision.review_level"] == ["R018"]
assert result["winners"]["decision.review_level"]["id"] == "R018"
assert result["rejected"]["decision.review_level"][0]["id"] == "R020"
```

Bu yapay aday örneği R018 ve R020'nin aynı hastada tetiklenebildiğini iddia
etmez; katalogda göğüs ağrısı koşulları birbirini dışlar. Gerçek girdilere
uygun R019/R020 aday örneği §4.5'tedir. R017, R018 ve R019 birlikte verilirse
destekleyici ID'ler `["R018", "R019", "R017"]` olur ve hiçbiri elenmez.

Rol 7'nin toplu açıklaması ve hasta senaryoları: `docs/KURAL_TABANI.md`.

### 4.7. Ek göstergeler: Rol 8 ve Rol 10 kullanım örneği

Yeni bir sonuç sarmalayıcısı eklenmez: `evaluate_final_rules` çıktısındaki
`decision["facts"]` sözlüğü mevcut inceleme düzeyi yanında ek anahtarlar taşır.
`supporting_rules`, `winners`, `rejected` biçimleri ve seçim politikası aynıdır.
Çakışma aynı olgu adı içinde çözülür; farklı gösterge alanları birbirini veya
`decision.review_level` sonucunu elemez. Nihai göstergeler yalnız ara olgu
zincirlemesi bittikten sonra değerlendirilir.

```python
from src.rules.patient_model import PatientData, patient_to_facts
from src.rules.knowledge_base import get_rules
from src.rules.inference_engine import (
    separate_rules, forward_chaining, evaluate_final_rules,
)

patient = PatientData(
    age=70, temperature=39.0, heart_rate=110, systolic_bp=85,
    diastolic_bp=50, chest_pain=True,
    lab_results={"crp": 20.0, "troponin_positive": True},
)
intermediate, final = separate_rules(get_rules())
chain = forward_chaining(patient_to_facts(patient), intermediate)
result = evaluate_final_rules(chain["facts"], final)
# result["decision"]["facts"] (anahtar sırası anlam taşımaz):
# {"decision.review_level": "priority_review",
#  "indicator.inflammatory_pattern": "present",
#  "indicator.chest_troponin_pattern": "present",
#  "indicator.age_low_bp_pattern": "present"}
```

Şevval'in mevcut `explain_inference` ve `explain_rule_dependencies` fonksiyonları
ek nihai kuralları ve kaynaklarını genel alan döngüleriyle açıklar; motor ve
açıklama modüllerinde değişiklik gerekmez. Sonuç tüketicileri `facts` içinde
yalnız bir anahtar olduğunu varsaymamalıdır.

Atalay'ın Hasta Girişi sekmesi aynı API'leri çağırır ve bütün nihai olguları
`ortak_durum["karar_olgulari"]` içine aktarır. Ek göstergeler mevcut ayrıntılı
açıklama metninde görünür. Ayrı ve anlaşılır bir özet için GUI, `indicator.*`
alanlarını §4.2 tablosundaki Türkçe adlarla listeleyebilir. Ajan/PEAS özeti
halen yalnız `decision.review_level` okur; risk gösterge özeti için bu alanların
ayrıca okunması gerekir. GUI dosyaları bu revizyonda değiştirilmemiştir.
Göstergelerin yokluğu "risk yok" veya "sağlıklı" olarak gösterilmemelidir.

## 5. Bulanık triyaj çıktısı (Rol 9 üretir)
- Hasta verisini hangi formatta alır: bkz. bölüm 3 (`src.rules.patient_model.PatientData`, salt-okunur).
- Fonksiyon imzası: `from src.fuzzy import evaluate_fuzzy_triage` -> `evaluate_fuzzy_triage(patient: PatientData, *, step: float = 0.5) -> dict`
- Çıkış: aciliyet katsayısı (0–100 aralığı): **Karar:** `dict` sözlüğü döndürülür:
  - `urgency_score`: `float | None` — Centroid yöntemiyle hesaplanan `0.0–100.0` arası aciliyet katsayısı. Tüm vital bulgular eksikse veya yalnızca kısmi normal ölçümler mevcut olup karar üretmeye yetecek anormallik tetiklenmemişse `None` döner.
  - `urgency_level`: `str` — `"low"` ($<30$), `"moderate"` ($30\text{–}55.99$), `"high"` ($56\text{–}77.99$), `"critical"` ($\ge 78$) veya karar üretmeye yetecek veri yoksa (tüm vitaller eksikse ya da yalnızca kısmi normal ölçüm varsa) `"insufficient_data"`. Arayüz (Rol 10) bu durumda kullanıcıya eksik parametreleri göstermek için `missing_inputs` listesini ekranda sunmalıdır.
  - `memberships`: `dict[str, dict[str, float]]` — Yalnızca `None` olmayan girişlerin dilsel küme üyelik dereceleri.
  - `fired_rules`: `list[dict]` — Ateşleme gücü $> 0$ olan kuralların `id`, `description`, `strength`, `consequent` kayıtları.
  - `used_inputs`: `list[str]` — Hesaplamaya katılan vital alan adları.
  - `missing_inputs`: `list[str]` — `None` olduğu için hesaba katılmayan vital alan adları.
- Ayrıntılı matematiksel model ve formüller: `docs/BULANIK_MODEL.md`.

## 6. Oyun durumu formatı (Rol 5 üretir; Rol 6 aynısını kullanır)

Kaynak paylaşımı, Acil Vaka Triyaj Masası (MAX) ile Planlı Operasyon Yönetimi (MIN)
arasında iki oyunculu sıfır toplamlı bir oyun olarak modellenir. **Puanlar ve yatak
ihtiyaçları örnek oyun verisidir; gerçek tıbbi karar ölçütü değildir.**

| Dosya | Sorumlu | İçerik |
|---|---|---|
| `src/adversarial/resource_game.py` | Rol 5 | Durum, hamleler, geçiş, bitiş testi |
| `src/adversarial/minimax.py` | Rol 5 | `minimax_search` |
| `src/adversarial/evaluation.py` | Rol 6 | `evaluate` (statik değerlendirme) |
| `src/adversarial/alpha_beta.py` | Rol 6 | `alpha_beta_search` |
| `src/adversarial/comparison.py` | Rol 6 | `compare_algorithms`, senaryo tablosu |

### 6.1. Durum

- **Karar:** Durum bir `dict`tir. Hastalar `{"id": str, "score": int, "beds": int}`
  biçimindedir; `beds` 1 veya 2'dir.

```python
{
    "remaining_beds": 4,
    "emergency_patients": [{"id": "A1", "score": 90, "beds": 2}, ...],  # MAX, seçilmemiş
    "planned_patients":   [{"id": "P1", "score": 85, "beds": 2}, ...],  # MIN, seçilmemiş
    "allocated_emergency": [],   # MAX'ın seçtiği hastalar
    "allocated_planned": [],     # MIN'in seçtiği hastalar
    "current_player": "MAX",     # "MAX" veya "MIN"; MAX başlar
}
```

- Örnek başlangıç durumu `create_initial_state()` ile her çağrıda yeniden oluşturulur.
- Hiçbir fonksiyon kendisine verilen durumu değiştirmez; yeni durum `deepcopy` ile üretilir.

### 6.2. Hamleler ve bitiş

- **Karar:** Hamle, hasta kimliğidir (`"A2"`, `"P1"`). Yasal hamleler, sırası gelen
  oyuncunun seçilmemiş ve `beds <= remaining_beds` olan hastalarıdır; kimlik sırasıyla
  döner.
- Seçilen hasta tahsis listesine taşınır, `beds` kalan yataktan düşülür, sıra rakibe geçer.
- Sırası gelen oyuncunun yasal hamlesi yoksa ama rakibinin varsa tek hamle `"PAS"`'tır;
  yalnızca sıra değişir.
- İki oyuncunun da yasal hamlesi yoksa oyun biter.
- Yasal olmayan hamle `ValueError` üretir.
- Fonksiyonlar: `get_legal_moves(state) -> list[str]`,
  `apply_move(state, move) -> dict`, `is_terminal(state) -> bool`.

### 6.3. Statik değerlendirme

- **Karar:** `evaluate(state) -> int`

  `E(s) = Σ score(allocated_emergency) − Σ score(allocated_planned)`

  Pozitif değer MAX, negatif değer MIN lehinedir. Oyun sonunda ve derinlik sınırında
  aynı fonksiyon kullanılır; Minimax ve Alfa-Beta bu fonksiyonu ortak çağırır.

### 6.4. Arama kuralları (Minimax ve Alfa-Beta ortak)

- `depth_limit`, ileriye bakılan hamle (ply) sayısıdır; `"PAS"` da 1 hamledir.
  Tamsayı olmayan değer `TypeError`, negatif değer `ValueError` üretir.
- Kalan derinlik 0 veya durum bitmişse `evaluate(state)` döner.
- Çocuklar `get_legal_moves` sırasıyla denenir. En iyi hamle yalnızca kesin daha iyi
  değerde değişir; eşitlikte ilk bulunan hamle korunur.
- Özyinelemeli fonksiyonun her çağrısı (kök ve `"PAS"` durumları dahil) 1 ziyaret
  edilen düğümdür.
- Alfa-Beta'da `alpha >= beta` olduğunda kalan çocuklar denenmez ve `cutoffs` 1 artar.

### 6.5. Sonuç formatı

- `minimax_search(state, depth_limit)` ve `alpha_beta_search(state, depth_limit)`:

| Anahtar | Anlam |
|---|---|
| `algorithm` | `"Minimax"` veya `"Alpha-Beta"` |
| `best_move` | Kökte seçilen hamle; kök bitiş durumuysa veya derinlik 0 ise `None` |
| `value` | Kökün değeri |
| `visited_nodes` | Ziyaret edilen düğüm sayısı |
| `execution_time` | Saniye (`perf_counter`) |
| `depth_limit` | Kullanılan derinlik |
| `cutoffs` | Yalnız Alfa-Beta: budama sayısı |

- `compare_algorithms(state, depth_limit)` iki algoritmayı aynı durum ve derinlikle
  çalıştırır; `minimax`, `alpha_beta`, `same_decision`, `pruned_nodes`
  (Minimax düğüm − Alfa-Beta düğüm), `cutoffs` ve `savings_percent` döndürür.
- GUI'deki Türkçe anahtarlara eşleme Rol 10 tarafından yapılır.
- Not: Minimax ve Alfa-Beta **aynı oyun ağacı** üzerinde karşılaştırılır.

### 6.6. Kontrol sonuçları

Senaryo tablosu: `python -m src.adversarial.comparison`

| Senaryo | Derinlik | Hamle | Minimax düğüm | Alfa-Beta düğüm | Budanan | Tasarruf |
|---|---:|---|---:|---:|---:|---:|
| Örnek (4 yatak, 3+3) | tam | A2 | 31 | 17 | 14 | %45.16 |
| Orta (6 yatak, 4+4) | tam | A2 | 429 | 104 | 325 | %75.76 |
| Büyük (8 yatak, 5+5) | tam | A1 | 4395 | 404 | 3991 | %90.81 |

Bütün senaryolarda iki algoritma aynı hamleyi ve değeri bulur.


## 7. Demo akışı (Rol 1 + Rol 10)
Hasta gelir → bulanık triyaj (aciliyet) → kural motoru (ön tanı + açıklama) → kaynak paylaşımı (Minimax/Alfa-Beta) → rota (arama).

# Rol 7 — Mantıksal Bilgi Tabanı

## 1. Kapsam ve mevcut uygulama

Rol 7; hasta girdisinin doğrulanmasını, başlangıç olgularına dönüştürülmesini,
23 kuraldan oluşan eğitim kataloğunu, kural yapısının doğrulanmasını ve
uygulanabilir adaylar arasındaki çakışma çözümünü sağlar. Kod Python 3.11 ile
uyumludur; standart kütüphane dışında yeni çalışma bağımlılığı gerektirmez.

| Dosya | Sorumluluk |
|---|---|
| `src/rules/patient_model.py` | Hasta modeli, doğrulama, başlangıç olguları |
| `src/rules/knowledge_base.py` | Kural kataloğu, olgu sözlüğü, yapısal doğrulama |
| `src/rules/conflict_resolution.py` | Öncelik sırası, destek kayıtları ve aday seçimi |
| `tests/test_patient_model.py` | Hasta veri sözleşmesi testleri |
| `tests/test_knowledge_base.py` | Kural yapısı ve statik bağımlılık testleri |
| `tests/test_conflict_resolution.py` | Aday sıralaması, çakışma ve değişmezlik testleri |
| `tests/test_risk_indicators.py` | Ek nihai göstergeler ve mevcut Rol 8 motoruyla regresyon/entegrasyon testleri |

**Mevcut Rol 8 ileri zincirleme motoru ve açıklama modülü bu kataloğu
kullanır; bu revizyonda motor veya açıklama kodu değiştirilmemiştir.**
Bulanık çıkarım Rol 9'a, GUI ve sistem entegrasyonu Rol 10 ve koordinatöre aittir.
Ortak sözleşmenin kaynağı `docs/ARAYUZ_SOZLESMELERI.md` §3 ve §4'tür.
R001–R020 aynen korunmuştur. Yeni R021–R023, mevcut ara olgulardan bağımsız
nihai risk göstergeleri üretir; ölçümleri yeniden hesaplayan bir motor eklenmez.

## 2. Hasta veri modeli

`PatientData` bir dataclass'tır. Yalnız `age` zorunludur. Ölçüm aralıkları
**eğitim amaçlı simülasyon sınırlarıdır; klinik normal aralıklar değildir.**
Sınırlar dahildir.

| Alan | Saklanan tür | Birim | Simülasyon sınırı | Varsayılan |
|---|---|---|---|---|
| `age` | `int` | yıl | 0–120 | Zorunlu |
| `temperature` | `float \| None` | °C | 30–45 | `None` |
| `heart_rate` | `int \| None` | bpm | 20–250 | `None` |
| `systolic_bp` | `int \| None` | mmHg | 40–300 | `None` |
| `diastolic_bp` | `int \| None` | mmHg | 20–200 | `None` |
| `pain_level` | `int \| None` | 0–10 ölçeği | 0–10 | `None` |
| `chest_pain` | `bool \| None` | Yok | Var / yok / bilinmiyor | `None` |
| `lab_results` | `dict[str, float \| bool]` | Tahlile bağlı | Aşağıdaki tablo | Bağımsız `{}` |

Sıcaklık ve sayısal tahliller `int` veya `float` alır, `float` saklanır.
Tamsayı alanları `80.0` gibi `float` değerleri kabul etmez. Sayısal alanlarda
`bool`, metin, NaN ve sonsuz değerler reddedilir. Her iki basınç biliniyorsa
`systolic_bp > diastolic_bp` zorunludur. Kısmi ölçümler kabul edilir.

Yanlış türler `TypeError`, aralık ve tansiyon ilişkisi hataları `ValueError`
üretir. Doğrulama nesne oluşturulurken yapılır; sonradan doğrudan alan
ataması doğrulanmaz. Yeni kullanıcı girdisi için yeni nesne oluşturulmalıdır.
Tahlil sözlüğü `default_factory=dict` ile bağımsızdır; verilen sözlük de
kopyalanır. Hiçbir katman eksik girdiyi sıfır veya `False` ile doldurmamalıdır.

## 3. Desteklenen tahliller

`LAB_TESTS` aşağıdaki sabit anahtarları tanımlar:

| Anahtar | Tür | Birim | Simülasyon sınırı / anlam |
|---|---|---|---|
| `glucose` | `float` | mg/dL | 0–1000 |
| `crp` | `float` | mg/L | 0–500 |
| `troponin_positive` | `bool` | Yok | Dışarıdan verilen pozitif/negatif bulgu |

Bilinmeyen anahtarlar reddedilir. Ölçülmemiş tahlil sözlükte yer almaz;
`None` tahlil değeri kabul edilmez. `lab_results=None` yerine `{}` kullanılır.
Sayısal troponinden pozitiflik hesaplanmaz, otomatik birim dönüşümü yapılmaz.

## 4. Başlangıç, ara ve nihai olgular

Başlangıç olguları yalnız `patient_to_facts(patient)` ile alınır. Bilinen
ölçümler sözlüğe aktarılır, `None` alanlar atlanır; hasta nesnesi değiştirilmez.

```python
from src.rules.patient_model import PatientData, patient_to_facts

patient = PatientData(
    age=70, temperature=39.0, heart_rate=110,
    chest_pain=False, lab_results={"crp": 20.0},
)
facts = patient_to_facts(patient)
# {"age": 70, "temperature": 39.0, "heart_rate": 110,
#  "chest_pain": False, "lab.crp": 20.0}
```

Başlangıç anahtarları: `age`, `temperature`, `heart_rate`, `systolic_bp`,
`diastolic_bp`, `pain_level`, `chest_pain`, `lab.glucose`, `lab.crp`,
`lab.troponin_positive`. Böylece tahlil ve hasta alanları çakışmaz.

Ara olgular `INTERMEDIATE_FACTS` içindeki şu 16 bağımsız göstergedir:

```text
risk.advanced_age           risk.fever
risk.low_temperature        risk.fast_heart_rate
risk.slow_heart_rate        risk.low_blood_pressure
risk.high_blood_pressure    risk.severe_pain
risk.chest_pain             risk.low_glucose
risk.high_glucose           risk.inflammation_marker
risk.positive_troponin      risk.combined_inflammation
risk.chest_lab_combination  risk.age_pressure_combination
```

Kurallar ara göstergeleri yalnız `True` olarak üretir. Bir ara olgunun
bulunmaması olumsuz bulgu değildir. Birden fazla risk birlikte korunur;
sonuç seçimi bu riskleri silmez.

Mevcut nihai alan `decision.review_level`, izin verilen aday değerler
`priority_review` ve `routine_review`'dur. `FINAL_FACT_VALUES` bu sözlüğü
tanımlar. Bu alan ve mevcut karar kuralları değiştirilmemiştir.

Üç ek nihai alanın her biri `str` türünde `"present"` değerini taşır:

| Nihai risk göstergesi | Kaynak ara olgu | Gösterim anlamı | Kural / öncelik |
|---|---|---|---|
| `indicator.inflammatory_pattern` | `risk.combined_inflammation` | Ateş, hızlı nabız ve CRP birleşik risk göstergesi | R021 / 80 |
| `indicator.chest_troponin_pattern` | `risk.chest_lab_combination` | Göğüs ağrısı ve pozitif troponin birleşik risk göstergesi | R022 / 100 |
| `indicator.age_low_bp_pattern` | `risk.age_pressure_combination` | İleri yaş ve düşük tansiyon birleşik risk göstergesi | R023 / 90 |

Kaynak ara olgu `True` ise ilgili nihai kural uygulanabilir. Farklı gösterge
alanları aynı hastada birlikte bulunabilir. Herhangi birinin yokluğu negatif
bulgu veya risksizlik değildir. Gösterge değerleri mevcut nihai `str` değer
sözleşmesini kullanır; yeni bir liste veya sonuç nesnesi biçimi eklenmez.

Bütün nihai alanlar `FINAL_FACT_VALUES` içinde tanımlıdır ve hiçbir kuralın
koşulu olamaz. Böylece seçilmeden önceki bir karar adayı başka kuralları
etkileyemez. İnceleme düzeyi alanı bulanık aciliyet skoru
veya bir klinik tanı değildir; yeni alanlar da yalnız eğitim simülasyonunda
risk göstergesi / ön değerlendirme adayı olarak yorumlanmalıdır.

## 5. IF–THEN, AND ve Modus Ponens

Her kural `id`, `name`, `conditions`, `conclusion`, `priority`, `explanation`
alanlarından oluşan bir sözlüktür. Kimlik `R001`–`R999` biçiminde benzersiz,
öncelik pozitif tamsayıdır. Koşul `field`, `operator`, `value`; sonuç `fact`,
`value` alanlarından oluşur. İsim ve açıklama boş olamaz.

Desteklenen işleçler `==`, `!=`, `<`, `<=`, `>`, `>=` şeklindedir.
Mantıksal alanlarda yalnız `==` ve `!=` kullanılır. Bir kuralın bütün
koşulları AND ile birleşir; OR için ayrı kurallar aynı sonucu üretebilir.
Metin olarak kod çalıştırılmaz; `eval` kullanılmaz.

Örnek mantıksal ifade:

```text
IF risk.chest_pain == True AND risk.positive_troponin == True
THEN risk.chest_lab_combination = True
```

Modus Ponens ilişkisi şöyledir: `P → Q` kuralı ve `P` olgusu varsa `Q`
çıkarılabilir. Birden fazla öncüllü kuralda `P`, koşulların tamamının
birleşimidir. Rol 7 bu ilişkileri veri olarak sağlar; Modus Ponens'i hasta
verilerine uygulayan ve zinciri ilerleten motor `src/rules/inference_engine.py`
içinde Rol 8 tarafından sağlanır.

Eksik veya `None` bir olgu `!=` dahil hiçbir koşulu sağlamaz. Örneğin göğüs
ağrısının bilinmemesi, `chest_pain != False` için kanıt değildir. Açıkça
verilmiş `False` ve sıfır ise korunur. Hiçbir kuralın eşleşmemesi hastanın
sağlıklı olduğu veya otomatik rutin karar verilmesi anlamına gelmez.

## 6. Yirmi üç kurallık katalog

Bütün eşikler yalnızca demo için seçilmiştir. Birden fazla koşul AND ile
birleşir. İlk 16 kuralın sonuç değeri `True`'dur.

| ID | IF: koşullar | THEN: sonuç | Öncelik |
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

R020 yalnız sayılan girdilerle rutin inceleme **adayı** üretir. Tansiyon,
tahlil veya başka risklerin yokluğunu varsaymaz; diğer riskleri geçersiz kılmaz.
Katalogda 16 ara kural, 4 inceleme düzeyi kuralı ve 3 risk göstergesi kuralı
vardır. Yeni kurallar yeni sayısal eşik eklemez ve inceleme adaylarını değiştirmez.

## 7. Public API

Hasta oluşturma örneği §4'tedir; tüm alanlar §2'de tanımlıdır. Dataclass
kurucusu `PatientData(age, temperature=None, heart_rate=None,
systolic_bp=None, diastolic_bp=None, pain_level=None, chest_pain=None,
lab_results=<factory>)` biçimindedir; `<factory>` her hasta için ayrı sözlüktür.

```python
patient_to_facts(patient: PatientData) -> dict[str, int | float | bool]
validate_rule(rule: dict) -> None
validate_knowledge_base(rules: list[dict]) -> None
get_rules() -> list[dict]
sort_rules(rules: list[dict]) -> list[dict]
resolve_conflicts(candidates: list[dict]) -> dict
```

`validate_rule` tek kuralın yapısını; `validate_knowledge_base` boş olmayan
listenin yapısını ve kimlik benzersizliğini kontrol eder. `get_rules` doğrulanmış
kataloğun kimlik sırasında bağımsız derin kopyasını verir. `sort_rules`
öncelik azalan, eşitlikte ID artan sıra uygular ve bağımsız kopyalar döndürür.
`get_rules` kataloğu kendiliğinden önceliğe göre sıralamaz.

`sort_rules` ve `resolve_conflicts` boş listeyi kabul eder; boş olmayan aday
listelerini aynı kural doğrulamasıyla kontrol eder. Tekrarlanan ID'ler reddedilir.
Yanlış türlerde `TypeError`, geçersiz yapı/değerlerde `ValueError` oluşur.

## 8. Çakışma çözüm stratejisi ve çıktı

`resolve_conflicts`, Rol 8'in koşulları sağlanmış olarak belirlediği tam kural
sözlüklerini alır. Yalnız ID veya sonuç göndermek yeterli değildir. Bu
fonksiyonun koşul kontrolü yapmadığı unutulmamalıdır: bütün kataloğu doğrudan
aday diye vermek geçerli bir hasta değerlendirmesi oluşturmaz.

1. Adaylar `(-priority, id)` anahtarıyla sıralanır.
2. Her olgu için ilk kuralın değeri seçilir.
3. Aynı değeri destekleyen bütün ID'ler saklanır; düşük öncelikli destekçiler
   de korunur. Bağımsız olgular birlikte döner.
4. Aynı nihai olguya farklı değer öneren adaylar, açıklama için tam kural
   kayıtlarıyla elenenlere eklenir.

Çıktı alanları:

| Anahtar | İçerik |
|---|---|
| `facts` | `{olgu_adı: seçilen_değer}` |
| `supporting_rules` | `{olgu_adı: [seçilen_değeri_destekleyen_ID, ...]}` |
| `winners` | `{olgu_adı: en_öncelikli_temsilci_kural}` |
| `rejected` | `{olgu_adı: [farklı_değer_öneren_kural, ...]}` |

Destekleyiciler ve elenenler de öncelik/ID sırasındadır. Her olgunun tek
temsilci kazananı olabilir; bu, diğer destekçilerin elendiği anlamına gelmez.
Kazanan ve elenen kurallar isim, koşullar, sonuç, öncelik ve açıklama dahil
tam kayıtlardır. Destekçi ID'lerinin açıklamaları katalogdan alınabilir.
Girdi listeleri/sözlükleri değiştirilmez; dönen kural kayıtları derin kopyadır.

Boş adayların sonucu:

```python
{"facts": {}, "supporting_rules": {}, "winners": {}, "rejected": {}}
```

Yalnız verilen adayların sonuçları döner. Başlangıç olguları otomatik olarak
eklenmez. Yalnız nihai kurallar gönderildiyse motor, daha önce ürettiği ara
riskleri kendi çalışma sözlüğünde korumalıdır.

### Adaylarla çalışan gerçek API örneği

```python
from src.rules.knowledge_base import get_rules
from src.rules.conflict_resolution import resolve_conflicts

by_id = {rule["id"]: rule for rule in get_rules()}
result = resolve_conflicts([by_id["R020"], by_id["R018"]])

print(result["facts"])
# {"decision.review_level": "priority_review"}
print(result["supporting_rules"])
# {"decision.review_level": ["R018"]}
print(result["winners"]["decision.review_level"]["id"])
# R018
print([rule["id"] for rule in result["rejected"]["decision.review_level"]])
# ['R020']
```

Bu yalnız çakışma API'sini sınayan yapay aday örneğidir. R018'in dayandığı
göğüs ağrısı ve R020'nin göğüs ağrısı yokluğu aynı hastada birlikte sağlanamaz.
Hasta açısından mümkün olan R019/R020 çakışması sonraki bölümde açıklanır.

R017, R018 ve R019 birlikte aday verilirse seçilen değer `priority_review`,
temsilci R018, destekçiler `["R018", "R019", "R017"]`, elenenler `[]` olur.
Eşit öncelikte daha küçük ID kazanır; örneğin R018 ve R020'nin öncelikleri
eşitlenirse R018 seçilir. Katalog öncelikleri bu örnek için değiştirilmez.

Ek göstergeler de aynı çakışma çözümüne girer. Seçim her olgu adı için ayrı
yapıldığından R021–R023 birbirini veya inceleme düzeyi adaylarını elemez.
Örneğin R019, R020 ve R023 birlikte aday olduğunda sonuç:

```python
{
    "decision.review_level": "priority_review",
    "indicator.age_low_bp_pattern": "present",
}
```

Bu `decision["facts"]` içeriğidir. İnceleme alanında kazanan R019, elenen R020;
gösterge alanında kazanan ve destekçi R023'tür. Mevcut `supporting_rules`,
`winners`, `rejected` yapıları değişmez. Boş aday sonucu da aynı kalır.

## 9. Örnek hasta senaryoları ve beklenen zincirleme

**Mevcut Rol 8 motoru hasta başlangıç olgularından ara ve nihai sonuçları
üretir.** Yeni göstergeler `tests/test_risk_indicators.py` içinde bu motorun
gerçek API'leriyle test edilir; ayrı bir çıkarım motoru yazılmamıştır.

| Senaryo | Hasta girdileri | Mevcut motorla sonuç bağlantıları |
|---|---|---|
| Eksik ölçümler | `PatientData(age=40)` | Yalnız `age` başlangıç olgusu; eşleşme yok, otomatik karar yok |
| Birleşik göstergeler | `age=70`, `temperature=39`, `heart_rate=110`, `lab_results={"crp": 20}` | R001 bağımsız kalır; R002 + R004 + R012 → R014 → R017 ve R021 |
| Göğüs ve tahlil | `age=45`, `chest_pain=True`, `lab_results={"troponin_positive": True}` | R009 + R013 → R015 → R018 ve R022 |
| Çelişen nihai adaylar | `age=70`, `temperature=37`, `heart_rate=80`, `systolic_bp=85`, `diastolic_bp=50`, `pain_level=2`, `chest_pain=False` | R001 + R006 → R016 → R019 ve R023; R020 de adaydır; çözüm R019'u seçer ve R023 göstergesini korur |
| Bağımsız riskler | `age=70`, `pain_level=8`, `lab_results={"glucose": 60}` | R001, R008 ve R010 riskleri birlikte korunur; zorunlu nihai karar yok |

Birleşik gösterge örneğinin beklenen akışı:

```text
temperature=39 → R002 → risk.fever=True ──────────────────┐
heart_rate=110 → R004 → risk.fast_heart_rate=True ─────────┼→ R014
lab.crp=20    → R012 → risk.inflammation_marker=True ─────┘
                     → risk.combined_inflammation=True
                     → R017 → priority_review adayı
                     → R021 → indicator.inflammatory_pattern=present
age=70        → R001 → risk.advanced_age=True (bağımsız)
```

Ara olgu zinciri bitmeden nihai aday seçilmez. Seçilmiş bir nihai karar başka
kuralın koşulu olamadığı için erken seçimin sonraki çıkarımlara yayılması
önlenir. Mevcut motor bu iki aşamalı yürütmeyi uygular.

Üç göstergeyi birlikte üreten gerçek API örneği:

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

## 10. Rol 8 — Şevval için entegrasyon

1. `PatientData` oluştur; doğrulama hatalarını giriş katmanına bildir.
2. `patient_to_facts(patient)` ile yeni çalışma olgularını al.
3. `get_rules()` ile bağımsız kataloğu al. `conclusion.fact` değeri
   `INTERMEDIATE_FACTS` içinde olanları ara kurallar, `FINAL_FACT_VALUES`
   içinde olanları nihai kurallar olarak ayır.
4. Mevcut `separate_rules`, `forward_chaining`, `evaluate_final_rules`
   fonksiyonlarını kullan. Eksik/None olguda tüm
   işleçler için koşulu sağlanmamış kabul et; her kuralın koşullarını AND ile
   birleştir. İstenirse uygulanabilir ara kuralları `sort_rules` ile sırala.
5. Ara kuralların aynı hasta için tekrar tekrar çalışmasını önle; yeni ara
   olgu oluşmayınca zincirlemeyi bitir. Ara riskleri ve bütün destek ID'lerini
   tut. Sonuçları ham ölçümlerin üzerine yazma.
6. Tamamlanmış ara olgularla nihai kuralları değerlendir. Koşulları sağlanan
   nihai kuralların tam sözlük listesini `resolve_conflicts` fonksiyonuna ver.
7. Seçilen `facts` değerlerini al; ara riskleri çalışma olgularında koru.
   `supporting_rules`, `winners`, `rejected` alanlarını açıklama modülüne aktar.
8. Gerçek tetiklenme sırası, kullanılan ölçümler ve kural başına gerekçeyi
   iz kayıtlarına bağla. Çakışma çıktısındaki öncelik sırası tetiklenme zamanı
   değildir. Dinamik açıklama metnini Rol 8 üretir.

Mevcut GUI, `evaluate_final_rules` çıktısını doğrudan kullanır: `candidates`,
`decision`, `final_trace` alanlarını taşır; göstergeler `decision["facts"]`
içinde yer alır. Mevcut motor nihai alanları `FINAL_FACT_VALUES` üzerinden
tanıdığı için kaynak kod değişikliği gerekmez. `explain_inference` bütün
kazanan alanları; `explain_rule_dependencies` R021–R023'ün ara kaynaklarını
zaten genel döngülerle gösterir.

## 11. Rol 9 — Nasuh için entegrasyon

Kesin hasta girdisi `src.rules.patient_model.PatientData` nesnesidir. Alanlar,
birimler ve varsayılanlar §2–3'te belirtilmiştir. `temperature` ve sayısal
tahliller nesnede `float`, diğer sayısal ölçümler `int` olarak saklanır.

Nasuh bulanık modülün kullanacağı alanları doğrudan nesneden okuyabilir;
`patient_to_facts` sözlüğünü kullanırsa eksik anahtarın bilinmeyen değer
olduğunu korumalıdır. Gerekli ölçüm eksikse sıfırla doldurmamalı ve giriş
nesnesini değiştirmemelidir. Bulanık modülün desteklediği sayısal alanlar ile
bu modelin geçerlilik sınırları entegrasyonda uyumlandırılmalıdır.

Bulanık aciliyet çıktısı ortak sözleşmenin §5'inde tanımlıdır. Rol 7'nin
`priority`, `decision.review_level` ve yeni `indicator.*` alanları bu çıktının
yerine geçmez veya bulanık algoritmayı değiştirmez.

## 12. Rol 10 — Atalay için entegrasyon

GUI metinlerini giriş katmanında uygun Python türlerine dönüştürüp
`PatientData` oluşturmalıdır. Boş ölçüm `None`, boş tahlil listesi `{}`
olmalıdır. Var/yok alanları bilinmiyor durumunu da temsil etmelidir;
metin `"False"`, modelde `False` yerine geçmez.

Ortak veri biçimi: hasta nesnesi → `patient_to_facts` sözlüğü → Rol 8 motoru
→ `evaluate_final_rules` içindeki `resolve_conflicts` çıktısı. Bu akış
mevcut Hasta Girişi sekmesinde çalışır. GUI; bağımsız riskleri, seçilen simülasyon inceleme adayını,
destekçi ID'lerini ve elenen adayların gerekçelerini gösterebilir. Kazanan ve
elenen kayıtların `name` ve `explanation` alanları gösterime uygundur.

GUI yalnız verilen adayların çözümlendiğini bilmeli; boş çıktı otomatik
"risk yok" veya "sağlıklı" mesajına çevrilmemelidir. Rol 9'un sayısal
aciliyet sonucu ayrı gösterilmelidir.

Hasta Girişi sekmesindeki `rapor_olustur`, Rol 8'in genel açıklama fonksiyonunu
çağırdığı için ek nihai göstergeler ayrıntılı açıklamada görünür.
`hasta_bilgisini_kaydet` bütün karar olgularını aynı
`ortak_durum["karar_olgulari"]` sözlüğünde korur. Mevcut Ajan/PEAS özeti ve
sonuçtaki inceleme düzeyi satırı ise yalnız `decision.review_level` okur.

Atalay isterse üç `indicator.*` anahtarını §4 tablosundaki Türkçe anlamlarla
ayrı bir "Risk göstergeleri (eğitim simülasyonu)" özetinde gösterebilir.
Bu revizyonda GUI veya `main.py` dosyaları değiştirilmemiştir; dostça etiketler
ve Ajan/PEAS gösterge özeti ayrı GUI entegrasyon gereksinimidir.

## 13. Kontroller ve simülasyonun sınırları

Test komutu: `.venv/bin/python -m pytest -q`.

Katalog testleri ara olgu bağımlılık grafiğinde döngü olmadığını ve her
kuralın başlangıç olgu **adlarından** yapısal olarak erişilebilir olduğunu
kontrol eder. Bu testler koşul değerlerini veya işleçlerini hasta üzerinde
değerlendirmez. Yapısal erişilebilirlik, sayısal koşulların aynı anda
sağlanabilirliği veya bütün hastaların bir karara ulaşacağı anlamına gelmez.
Bu kontroller bir çıkarım motoru değildir.

Çakışma testleri farklı/eşit öncelikleri, bağımsız riskleri, ortak destekleri,
boş/tek adayları, girdi değişmezliğini ve deterministik çıktıyı sınar.
Yeni gösterge testleri gerçek `PatientData` örnekleriyle mevcut Rol 8 motorunu
uçtan uca kullanır. İlk 20 kuralla yeni kataloğun ara zincirleri ve inceleme
düzeyi sonuçları karşılaştırılır. Eksik öncüller, `None`/`False` ayrımı,
aynı hastada üç gösterge, açıklama kaynakları ve mevcut öncelik/çakışma
davranışı da kontrol edilir. Testler GUI'nin görsel doğrulamasının yerine geçmez.

Katalog sınırlı bir ders demosudur: yaş gruplarına göre klinik uyarlama,
ölçüm zamanları, hastalık geçmişi, ilaçlar ve gerçek klinik değerlendirme
modellenmez. Kurallarda tanısal doğruluk veya tedavi etkinliği iddiası yoktur.
Veri kabul sınırları, kural eşikleri ve kural öncelikleri farklı kavramlardır.
Bu sistem gerçek hastalar için klinik karar vermek üzere tasarlanmamıştır.

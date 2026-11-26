# Rol 9 — Bulanık Denetim ve Matematiksel Modelleme

## 1. Kapsam ve Modül Yapısı

Rol 9; belirsizlik altındaki tıbbi vital bulguların bulanıklaştırılmasını,
Mamdani min-max kural çıkarımını, Centroid (Ağırlık Merkezi) durulaştırmasını
ve `0–100` aralığında sayısal aciliyet katsayısı üretimini sağlar. Çekirdek
algoritmalar harici kütüphane kullanılmadan saf Python 3.11 ile yazılmıştır.

| Dosya | Sorumluluk |
|---|---|
| `src/fuzzy/membership.py` | Üçgen/yamuk üyelik fonksiyonları, evren sınırları ve bulanıklaştırma |
| `src/fuzzy/rules.py` | 17 kurallık Mamdani `IF-THEN` kural tabanı ve yapısal doğrulama |
| `src/fuzzy/inference.py` | Kural ateşleme, Mamdani min-max çıkarımı ve Centroid durulaştırma |
| `src/fuzzy/controller.py` | `PatientData` entegrasyonu ve eksik girdi yönetimi |
| `tests/test_fuzzy.py` | Matematiksel doğruluk, sınır değerleri ve eksik veri testleri |

**Kavram Ayrımı:** Üretilen `urgency_score` (0–100), bulanık denetleyicinin
sürekli aciliyet katsayısıdır. Rol 7'nin kural önceliği (`priority`) veya
Rol 8'in `decision.review_level` alanı ile aynı kavram değildir ve onları
değiştirmez.

## 2. Üyelik Fonksiyonlarının Matematiksel Formülasyonu

### 2.1. Üçgen Üyelik Fonksiyonu (`triangular`)
Alt sınır $a$, tepe noktası $b$ ve üst sınır $c$ ($a \le b \le c$) olmak üzere:

$$\mu_{\text{üçgen}}(x; a, b, c) = \begin{cases} 0, & x < a \text{ veya } x > c \\ \dfrac{x - a}{b - a}, & a \le x < b \\ 1, & x = b \\ \dfrac{c - x}{c - b}, & b < x \le c \end{cases}$$

### 2.2. Yamuk Üyelik Fonksiyonu (`trapezoidal`)
Alt taban sınırları $a, d$ ve üst tavan sınırları $b, c$ ($a \le b \le c \le d$) olmak üzere:

$$\mu_{\text{yamuk}}(x; a, b, c, d) = \begin{cases} 0, & x < a \text{ veya } x > d \\ \dfrac{x - a}{b - a}, & a \le x < b \\ 1, & b \le x \le c \\ \dfrac{d - x}{d - c}, & c < x \le d \end{cases}$$

Uç bölgelerde (ör. `hipotermi`, `yuksek_ates`, `tasikardi`, `kritik`) değer
arttıkça üyeliğin düşmemesi için yamuk fonksiyon; orta bölgelerde ise üçgen
fonksiyon tercih edilmiştir.

## 3. Giriş ve Çıkış Evren Kümeleri

Tüm giriş sınırları `src.rules.patient_model.PatientData` doğrulama sınırlarıyla
birebir uyumludur. `normal` terimleri yalnızca klinik normal aralıkla sınırlı
tutularak anormallik başlangıç noktalarında yanlış pozitif düşük aciliyet
ateşlenmesi engellenmiştir.

| Değişken | Birim | Evren Sınırı | Dilsel Terimler ve Parametreler |
|---|---|---|---|
| `temperature` | °C | 30.0–45.0 | `hipotermi`: yamuk(30, 30, 35, 36.0), `normal`: üçgen(35.9, 36.8, 37.5), `hafif_ates`: üçgen(37.4, 38.2, 39.2), `yuksek_ates`: yamuk(38.8, 39.8, 45, 45) |
| `heart_rate` | bpm | 20–250 | `bradikardi`: yamuk(20, 20, 50, 60), `normal`: üçgen(59, 78, 100), `tasikardi`: yamuk(99, 115, 250, 250) |
| `systolic_bp` | mmHg | 40–300 | `hipotansiyon`: yamuk(40, 40, 85, 95), `normal`: üçgen(94, 118, 138), `hipertansiyon`: yamuk(137.5, 160, 300, 300) |
| `pain_level` | 0–10 | 0–10 | `hafif`: yamuk(0, 0, 2, 3.0), `orta`: üçgen(2.8, 5, 7.5), `siddetli`: yamuk(6.5, 8, 10, 10) |
| `urgency` *(Çıkış)* | Puan | 0–100 | `dusuk`: yamuk(0, 0, 18, 32), `orta`: üçgen(25, 45, 62), `yuksek`: üçgen(55, 72, 86), `kritik`: yamuk(82, 92, 100, 100) |

## 4. Mamdani Çıkarımı ve Centroid Durulaştırma

1. **Kural Ateşleme:** `AND` kurallarında koşulların minimumu ($\min$), `OR`
   kurallarında bilinen koşulların maksimumu ($\max$) ateşleme gücü ($\alpha_i$)
   olarak hesaplanır. Tekil normal bulgular düşük aciliyet üretmez; `dusuk`
   çıkışı yalnızca dört vital bulgunun birlikte normal olması (`FR01`) durumunda
   ateşlenir.
2. **Kırpma ve Birleştirme (Min-Max):** Her aktif kuralın çıkış üyelik fonksiyonu
   $\alpha_i$ seviyesinden kırpılır ($\min(\alpha_i, \mu_{\text{çıkış}}(x))$) ve
   tüm kuralların çıktıları maksimum operatörüyle tek bir çıkış zarfında
   birleştirilir:
   $$\mu_{\text{agg}}(x) = \max_{i} \min(\alpha_i, \mu_{B_i}(x))$$
3. **Centroid (Ağırlık Merkezi) Durulaştırma:** $[0, 100]$ çıkış evreni
   $\Delta x = 0.5$ adımlarla örneklenerek kesin aciliyet katsayısı üretilir:
   $$\text{Aciliyet Katsayısı} = \frac{\sum_{x} x \cdot \mu_{\text{agg}}(x)}{\sum_{x} \mu_{\text{agg}}(x)}$$

## 5. Eksik Girdi (`None`) Davranışı

- `PatientData` nesnesi salt-okunur kullanılır ve değiştirilmez.
- `None` olan hiçbir vital ölçüm `0` veya "normal" kabul edilmez (`fuzzify_variable` `None` döndürür).
- Eksik bir değişken içeren `AND` kurallarının ateşleme gücü `0.0` olur; hesaplama yalnızca mevcut ölçümlerin kuralları üzerinden yürütülür.
- Tüm vital ölçümler eksikse veya yalnızca kısmi normal ölçümler mevcut olup karar üretmeye yetecek anormallik tetiklenmemişse sıfıra bölme yapılmaz; `urgency_score = None`, `urgency_level = "insufficient_data"` döner ve eksik parametreler `missing_inputs` listesinde raporlanır.

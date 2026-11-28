"""Rol 7: eğitim simülasyonu kural kataloğu ve yapısal doğrulaması.

Eşikler ders demosu için seçilmiştir; klinik teşhis, tedavi veya gerçek
triyaj standardı değildir. Modül koşul değerlendirmez, çıkarım yapmaz ve
nihai karar adayları arasında seçim yapmaz.
"""

from copy import deepcopy
from math import isfinite
import re

from src.rules.patient_model import LAB_TESTS


SUPPORTED_OPERATORS = frozenset({"==", "!=", "<", "<=", ">", ">="})

# Başlangıç anahtarları patient_to_facts ile aynıdır; hasta API'si değişmez.
INPUT_FACT_TYPES = {
    "age": int,
    "temperature": float,
    "heart_rate": int,
    "systolic_bp": int,
    "diastolic_bp": int,
    "pain_level": int,
    "chest_pain": bool,
    **{f"lab.{name}": spec["type"] for name, spec in LAB_TESTS.items()},
}

# Ara olgular yalnızca True olarak üretilir. Yoklukları False değildir.
INTERMEDIATE_FACTS = frozenset({
    "risk.advanced_age",
    "risk.fever",
    "risk.low_temperature",
    "risk.fast_heart_rate",
    "risk.slow_heart_rate",
    "risk.low_blood_pressure",
    "risk.high_blood_pressure",
    "risk.severe_pain",
    "risk.chest_pain",
    "risk.low_glucose",
    "risk.high_glucose",
    "risk.inflammation_marker",
    "risk.positive_troponin",
    "risk.combined_inflammation",
    "risk.chest_lab_combination",
    "risk.age_pressure_combination",
})

# Her nihai alan kendi içinde tek değerlidir; farklı alanlar birlikte korunur.
FINAL_FACT_VALUES = {
    "decision.review_level": frozenset({"priority_review", "routine_review"}),
    "indicator.inflammatory_pattern": frozenset({"present"}),
    "indicator.chest_troponin_pattern": frozenset({"present"}),
    "indicator.age_low_bp_pattern": frozenset({"present"}),
}


RULES = [
    {
        "id": "R001", "name": "İleri yaş göstergesi",
        "conditions": [{"field": "age", "operator": ">=", "value": 65}],
        "conclusion": {"fact": "risk.advanced_age", "value": True},
        "priority": 30,
        "explanation": "Simülasyonda 65 yaş ve üzeri, yaş risk göstergesi üretir.",
    },
    {
        "id": "R002", "name": "Yüksek sıcaklık göstergesi",
        "conditions": [{"field": "temperature", "operator": ">=", "value": 38.0}],
        "conclusion": {"fact": "risk.fever", "value": True},
        "priority": 40,
        "explanation": "Simülasyonda sıcaklık en az 38 °C ise ateş göstergesi oluşur.",
    },
    {
        "id": "R003", "name": "Düşük sıcaklık göstergesi",
        "conditions": [{"field": "temperature", "operator": "<", "value": 35.0}],
        "conclusion": {"fact": "risk.low_temperature", "value": True},
        "priority": 55,
        "explanation": "Simülasyonda 35 °C altındaki sıcaklık ayrı bir risk göstergesidir.",
    },
    {
        "id": "R004", "name": "Hızlı nabız göstergesi",
        "conditions": [{"field": "heart_rate", "operator": ">", "value": 100}],
        "conclusion": {"fact": "risk.fast_heart_rate", "value": True},
        "priority": 40,
        "explanation": "Simülasyonda 100 bpm üzerindeki nabız hızlı nabız göstergesi üretir.",
    },
    {
        "id": "R005", "name": "Yavaş nabız göstergesi",
        "conditions": [{"field": "heart_rate", "operator": "<", "value": 50}],
        "conclusion": {"fact": "risk.slow_heart_rate", "value": True},
        "priority": 50,
        "explanation": "Simülasyonda 50 bpm altındaki nabız yavaş nabız göstergesi üretir.",
    },
    {
        "id": "R006", "name": "Düşük sistolik basınç göstergesi",
        "conditions": [{"field": "systolic_bp", "operator": "<", "value": 90}],
        "conclusion": {"fact": "risk.low_blood_pressure", "value": True},
        "priority": 65,
        "explanation": "Simülasyonda sistolik basınç 90 mmHg altında ise basınç riski işaretlenir.",
    },
    {
        "id": "R007", "name": "Birlikte yüksek tansiyon göstergesi",
        "conditions": [
            {"field": "systolic_bp", "operator": ">=", "value": 160},
            {"field": "diastolic_bp", "operator": ">=", "value": 100},
        ],
        "conclusion": {"fact": "risk.high_blood_pressure", "value": True},
        "priority": 55,
        "explanation": "Simülasyonda iki basınç eşiği birlikte sağlanırsa yüksek basınç göstergesi oluşur.",
    },
    {
        "id": "R008", "name": "Şiddetli ağrı göstergesi",
        "conditions": [{"field": "pain_level", "operator": ">=", "value": 7}],
        "conclusion": {"fact": "risk.severe_pain", "value": True},
        "priority": 50,
        "explanation": "Simülasyonda ağrı puanı en az 7 ise şiddetli ağrı göstergesi üretilir.",
    },
    {
        "id": "R009", "name": "Bildirilen göğüs ağrısı",
        "conditions": [{"field": "chest_pain", "operator": "==", "value": True}],
        "conclusion": {"fact": "risk.chest_pain", "value": True},
        "priority": 60,
        "explanation": "Simülasyonda açıkça bildirilen göğüs ağrısı bağımsız bir risk olgusudur.",
    },
    {
        "id": "R010", "name": "Düşük glukoz göstergesi",
        "conditions": [{"field": "lab.glucose", "operator": "<", "value": 70.0}],
        "conclusion": {"fact": "risk.low_glucose", "value": True},
        "priority": 65,
        "explanation": "Simülasyonda glukoz 70 mg/dL altında ise düşük glukoz göstergesi oluşur.",
    },
    {
        "id": "R011", "name": "Yüksek glukoz göstergesi",
        "conditions": [{"field": "lab.glucose", "operator": ">=", "value": 200.0}],
        "conclusion": {"fact": "risk.high_glucose", "value": True},
        "priority": 50,
        "explanation": "Simülasyonda glukoz en az 200 mg/dL ise yüksek glukoz göstergesi oluşur.",
    },
    {
        "id": "R012", "name": "CRP göstergesi",
        "conditions": [{"field": "lab.crp", "operator": ">=", "value": 10.0}],
        "conclusion": {"fact": "risk.inflammation_marker", "value": True},
        "priority": 40,
        "explanation": "Simülasyonda CRP en az 10 mg/L ise birleşik değerlendirmede kullanılacak gösterge oluşur.",
    },
    {
        "id": "R013", "name": "Bildirilen pozitif troponin",
        "conditions": [{"field": "lab.troponin_positive", "operator": "==", "value": True}],
        "conclusion": {"fact": "risk.positive_troponin", "value": True},
        "priority": 80,
        "explanation": "Simülasyonda dışarıdan pozitif olarak verilen troponin bulgusu kaydedilir.",
    },
    {
        "id": "R014", "name": "Ateş, nabız ve CRP birleşimi",
        "conditions": [
            {"field": "risk.fever", "operator": "==", "value": True},
            {"field": "risk.fast_heart_rate", "operator": "==", "value": True},
            {"field": "risk.inflammation_marker", "operator": "==", "value": True},
        ],
        "conclusion": {"fact": "risk.combined_inflammation", "value": True},
        "priority": 70,
        "explanation": "Simülasyonda üç ara gösterge birlikte varsa birleşik risk oluşur; hastalık tanısı değildir.",
    },
    {
        "id": "R015", "name": "Göğüs ağrısı ve tahlil birleşimi",
        "conditions": [
            {"field": "risk.chest_pain", "operator": "==", "value": True},
            {"field": "risk.positive_troponin", "operator": "==", "value": True},
        ],
        "conclusion": {"fact": "risk.chest_lab_combination", "value": True},
        "priority": 90,
        "explanation": "Simülasyonda göğüs ağrısı ve pozitif tahlil birlikte ayrı bir risk göstergesidir; tanı değildir.",
    },
    {
        "id": "R016", "name": "Yaş ve düşük basınç birleşimi",
        "conditions": [
            {"field": "risk.advanced_age", "operator": "==", "value": True},
            {"field": "risk.low_blood_pressure", "operator": "==", "value": True},
        ],
        "conclusion": {"fact": "risk.age_pressure_combination", "value": True},
        "priority": 80,
        "explanation": "Simülasyonda ileri yaş ve düşük basınç göstergeleri birlikte değerlendirilir.",
    },
    {
        "id": "R017", "name": "Birleşik göstergeden öncelikli inceleme adayı",
        "conditions": [{"field": "risk.combined_inflammation", "operator": "==", "value": True}],
        "conclusion": {"fact": "decision.review_level", "value": "priority_review"},
        "priority": 80,
        "explanation": "Simülasyonda birleşik ateş, nabız ve CRP riski öncelikli inceleme adayı üretir.",
    },
    {
        "id": "R018", "name": "Göğüs ve tahlil riskinden öncelikli inceleme adayı",
        "conditions": [{"field": "risk.chest_lab_combination", "operator": "==", "value": True}],
        "conclusion": {"fact": "decision.review_level", "value": "priority_review"},
        "priority": 100,
        "explanation": "Simülasyonda göğüs ve tahlil birleşimi yüksek öncelikli inceleme adayı üretir.",
    },
    {
        "id": "R019", "name": "Yaş ve basınç riskinden öncelikli inceleme adayı",
        "conditions": [{"field": "risk.age_pressure_combination", "operator": "==", "value": True}],
        "conclusion": {"fact": "decision.review_level", "value": "priority_review"},
        "priority": 90,
        "explanation": "Simülasyonda yaş ve düşük basınç birleşimi öncelikli inceleme adayı üretir.",
    },
    {
        "id": "R020", "name": "Sınırlı bulgularla rutin inceleme adayı",
        "conditions": [
            {"field": "temperature", "operator": ">=", "value": 36.0},
            {"field": "temperature", "operator": "<", "value": 38.0},
            {"field": "heart_rate", "operator": ">=", "value": 60},
            {"field": "heart_rate", "operator": "<=", "value": 100},
            {"field": "pain_level", "operator": "<=", "value": 3},
            {"field": "chest_pain", "operator": "==", "value": False},
        ],
        "conclusion": {"fact": "decision.review_level", "value": "routine_review"},
        "priority": 10,
        "explanation": "Simülasyonda bu sınırlı bulgular rutin inceleme adayı üretir; diğer riskleri dışlamaz veya sağlıklı sonucu vermez.",
    },
    {
        "id": "R021", "name": "Ateş, nabız ve CRP risk göstergesi",
        "conditions": [{"field": "risk.combined_inflammation", "operator": "==", "value": True}],
        "conclusion": {"fact": "indicator.inflammatory_pattern", "value": "present"},
        "priority": 80,
        "explanation": "Eğitim simülasyonunda ateş, hızlı nabız ve CRP ara göstergeleri birlikte bulunur; bu bir risk göstergesidir, klinik tanı değildir.",
    },
    {
        "id": "R022", "name": "Göğüs ağrısı ve troponin risk göstergesi",
        "conditions": [{"field": "risk.chest_lab_combination", "operator": "==", "value": True}],
        "conclusion": {"fact": "indicator.chest_troponin_pattern", "value": "present"},
        "priority": 100,
        "explanation": "Eğitim simülasyonunda göğüs ağrısı ve pozitif troponin ara göstergeleri birlikte bulunur; bu bir risk göstergesidir, klinik tanı değildir.",
    },
    {
        "id": "R023", "name": "İleri yaş ve düşük tansiyon risk göstergesi",
        "conditions": [{"field": "risk.age_pressure_combination", "operator": "==", "value": True}],
        "conclusion": {"fact": "indicator.age_low_bp_pattern", "value": "present"},
        "priority": 90,
        "explanation": "Eğitim simülasyonunda ileri yaş ve düşük tansiyon ara göstergeleri birlikte bulunur; bu bir risk göstergesidir, klinik tanı değildir.",
    },
]


def _validate_condition_value(field: str, value: object) -> None:
    """Koşul sabitinin ilgili olgunun türüne uygunluğunu doğrular."""
    expected = INPUT_FACT_TYPES.get(field, bool)
    allowed = (int, float) if expected is float else (expected,)
    if type(value) not in allowed:
        raise TypeError(f"{field}: koşul değeri {expected.__name__} türüne uygun olmalıdır.")
    if isinstance(value, float) and not isfinite(value):
        raise ValueError(f"{field}: koşul değeri sonlu olmalıdır.")


def validate_rule(rule: dict) -> None:
    """Tek kuralın yapısını doğrular; koşulları hasta üzerinde çalıştırmaz.

    Yanlış türlerde TypeError, geçersiz yapı veya değerlerde ValueError üretir.
    Kural kimliklerinin katalog içindeki benzersizliği ayrıca doğrulanır.
    """
    if not isinstance(rule, dict):
        raise TypeError("Kural dict olmalıdır.")
    required = {"id", "name", "conditions", "conclusion", "priority", "explanation"}
    if set(rule) != required:
        raise ValueError("Kural alanları id, name, conditions, conclusion, priority, explanation olmalıdır.")

    for name in ("id", "name", "explanation"):
        if not isinstance(rule[name], str):
            raise TypeError(f"{name}: str olmalıdır.")
        if not rule[name].strip():
            raise ValueError(f"{name}: boş olamaz.")
    if re.fullmatch(r"R[0-9]{3}", rule["id"]) is None or rule["id"] == "R000":
        raise ValueError("id: R001–R999 biçiminde olmalıdır.")
    if type(rule["priority"]) is not int:
        raise TypeError("priority: bool olmayan int olmalıdır.")
    if rule["priority"] <= 0:
        raise ValueError("priority: pozitif olmalıdır.")

    if not isinstance(rule["conditions"], list):
        raise TypeError("conditions: list olmalıdır.")
    if not rule["conditions"]:
        raise ValueError("conditions: boş olamaz.")

    for condition in rule["conditions"]:
        if not isinstance(condition, dict):
            raise TypeError("Her koşul dict olmalıdır.")
        if set(condition) != {"field", "operator", "value"}:
            raise ValueError("Koşul alanları field, operator, value olmalıdır.")
        field = condition["field"]
        operator = condition["operator"]
        if not isinstance(field, str) or not isinstance(operator, str):
            raise TypeError("Koşul field ve operator alanları str olmalıdır.")
        if field in FINAL_FACT_VALUES:
            raise ValueError("Nihai olgu başka kuralın koşulu olamaz.")
        if field not in INPUT_FACT_TYPES and field not in INTERMEDIATE_FACTS:
            raise ValueError(f"Bilinmeyen koşul olgusu: {field}")
        if operator not in SUPPORTED_OPERATORS:
            raise ValueError(f"Desteklenmeyen işleç: {operator}")
        if (field in INTERMEDIATE_FACTS or INPUT_FACT_TYPES.get(field) is bool):
            if operator not in {"==", "!="}:
                raise ValueError("Mantıksal olgularda yalnızca == ve != kullanılabilir.")
        _validate_condition_value(field, condition["value"])

    conclusion = rule["conclusion"]
    if not isinstance(conclusion, dict):
        raise TypeError("conclusion: dict olmalıdır.")
    if set(conclusion) != {"fact", "value"}:
        raise ValueError("Sonuç alanları fact ve value olmalıdır.")
    fact = conclusion["fact"]
    if not isinstance(fact, str):
        raise TypeError("Sonuç fact alanı str olmalıdır.")
    if fact in INTERMEDIATE_FACTS:
        if conclusion["value"] is not True:
            raise ValueError("Ara risk olguları yalnızca True olarak üretilebilir.")
    elif fact in FINAL_FACT_VALUES:
        if not isinstance(conclusion["value"], str):
            raise TypeError("Nihai sonuç değeri str olmalıdır.")
        if conclusion["value"] not in FINAL_FACT_VALUES[fact]:
            raise ValueError("Desteklenmeyen nihai karar değeri.")
    else:
        raise ValueError(f"Geçersiz sonuç olgusu: {fact}; başlangıç girdileri değiştirilemez.")


def validate_knowledge_base(rules: list[dict]) -> None:
    """Kural listesini ve kimlik benzersizliğini doğrular; listeyi değiştirmez."""
    if not isinstance(rules, list):
        raise TypeError("Kural tabanı list olmalıdır.")
    if not rules:
        raise ValueError("Kural tabanı boş olamaz.")
    seen_ids = set()
    for rule in rules:
        validate_rule(rule)
        if rule["id"] in seen_ids:
            raise ValueError(f"Tekrarlanan kural kimliği: {rule['id']}")
        seen_ids.add(rule["id"])


def get_rules() -> list[dict]:
    """Doğrulanmış kataloğun bağımsız kopyasını kimlik sırasında döndürür.

    Dönen liste önceliğe göre sıralanmaz; seçim ve çakışma çözümü Aşama 3'tür.
    """
    validate_knowledge_base(RULES)
    return deepcopy(RULES)

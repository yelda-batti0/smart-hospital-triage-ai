"""Rol 9 — Bulanık Kural Tabanı (Mamdani IF-THEN Kuralları).

Bu modül tıbbi vital parametrelerin dilsel terimlerini aciliyet çıkış
kümelerine bağlayan bulanık kuralları tanımlar. Rol 7'nin kesin kural
kataloğundan (R001-R020) bağımsızdır ve kural önceliği (priority) içermez.
"""

from copy import deepcopy
from src.fuzzy.membership import INPUT_VARIABLES, OUTPUT_VARIABLE


# Her kural:
# - id: Benzersiz kural kodu (FR01 - FR20)
# - description: Sözlü savunma ve GUI gösterimi için Türkçe kural açıklaması
# - operator: Koşul birleştirme işleci ("AND" -> min, "OR" -> max)
# - conditions: (degisken_adi, dilsel_terim) demetlerinden oluşan liste
# - consequent: Çıkış değişkeni (urgency) dilsel terimi
FUZZY_RULES: list[dict] = [
    # --- Tekil Parametre Kuralları (Kısmi / eksik ölçüm durumlarında da çalışır) ---
    {
        "id": "FR01",
        "description": "EĞER vücut sıcaklığı normal İSE aciliyet düşüktür",
        "operator": "AND",
        "conditions": [("temperature", "normal")],
        "consequent": "dusuk",
    },
    {
        "id": "FR02",
        "description": "EĞER hafif ateş varsa İSE aciliyet ortadır",
        "operator": "AND",
        "conditions": [("temperature", "hafif_ates")],
        "consequent": "orta",
    },
    {
        "id": "FR03",
        "description": "EĞER yüksek ateş varsa İSE aciliyet yüksektir",
        "operator": "AND",
        "conditions": [("temperature", "yuksek_ates")],
        "consequent": "yuksek",
    },
    {
        "id": "FR04",
        "description": "EĞER hipotermi varsa İSE aciliyet yüksektir",
        "operator": "AND",
        "conditions": [("temperature", "hipotermi")],
        "consequent": "yuksek",
    },
    {
        "id": "FR05",
        "description": "EĞER nabız normal İSE aciliyet düşüktür",
        "operator": "AND",
        "conditions": [("heart_rate", "normal")],
        "consequent": "dusuk",
    },
    {
        "id": "FR06",
        "description": "EĞER taşikardi varsa İSE aciliyet yüksektir",
        "operator": "AND",
        "conditions": [("heart_rate", "tasikardi")],
        "consequent": "yuksek",
    },
    {
        "id": "FR07",
        "description": "EĞER bradikardi varsa İSE aciliyet yüksektir",
        "operator": "AND",
        "conditions": [("heart_rate", "bradikardi")],
        "consequent": "yuksek",
    },
    {
        "id": "FR08",
        "description": "EĞER sistolik tansiyon normal İSE aciliyet düşüktür",
        "operator": "AND",
        "conditions": [("systolic_bp", "normal")],
        "consequent": "dusuk",
    },
    {
        "id": "FR09",
        "description": "EĞER hipotansiyon varsa İSE aciliyet yüksektir",
        "operator": "AND",
        "conditions": [("systolic_bp", "hipotansiyon")],
        "consequent": "yuksek",
    },
    {
        "id": "FR10",
        "description": "EĞER hipertansiyon varsa İSE aciliyet yüksektir",
        "operator": "AND",
        "conditions": [("systolic_bp", "hipertansiyon")],
        "consequent": "yuksek",
    },
    {
        "id": "FR11",
        "description": "EĞER ağrı seviyesi hafif İSE aciliyet düşüktür",
        "operator": "AND",
        "conditions": [("pain_level", "hafif")],
        "consequent": "dusuk",
    },
    {
        "id": "FR12",
        "description": "EĞER ağrı seviyesi orta İSE aciliyet ortadır",
        "operator": "AND",
        "conditions": [("pain_level", "orta")],
        "consequent": "orta",
    },
    {
        "id": "FR13",
        "description": "EĞER ağrı seviyesi şiddetli İSE aciliyet yüksektir",
        "operator": "AND",
        "conditions": [("pain_level", "siddetli")],
        "consequent": "yuksek",
    },
    # --- Birleşik AND Kuralları (Mamdani min operatörü) ---
    {
        "id": "FR14",
        "description": "EĞER yüksek ateş VE taşikardi birlikteyse İSE aciliyet kritiktir",
        "operator": "AND",
        "conditions": [
            ("temperature", "yuksek_ates"),
            ("heart_rate", "tasikardi"),
        ],
        "consequent": "kritik",
    },
    {
        "id": "FR15",
        "description": "EĞER hipotansiyon VE taşikardi birlikteyse İSE aciliyet kritiktir",
        "operator": "AND",
        "conditions": [
            ("systolic_bp", "hipotansiyon"),
            ("heart_rate", "tasikardi"),
        ],
        "consequent": "kritik",
    },
    {
        "id": "FR16",
        "description": "EĞER hipertansiyon VE şiddetli ağrı birlikteyse İSE aciliyet kritiktir",
        "operator": "AND",
        "conditions": [
            ("systolic_bp", "hipertansiyon"),
            ("pain_level", "siddetli"),
        ],
        "consequent": "kritik",
    },
    {
        "id": "FR17",
        "description": "EĞER hipotermi VE bradikardi birlikteyse İSE aciliyet kritiktir",
        "operator": "AND",
        "conditions": [
            ("temperature", "hipotermi"),
            ("heart_rate", "bradikardi"),
        ],
        "consequent": "kritik",
    },
    {
        "id": "FR18",
        "description": "EĞER hafif ateş VE orta ağrı birlikteyse İSE aciliyet ortadır",
        "operator": "AND",
        "conditions": [
            ("temperature", "hafif_ates"),
            ("pain_level", "orta"),
        ],
        "consequent": "orta",
    },
    # --- Birleşik OR Kuralları (Mamdani max operatörü) ---
    {
        "id": "FR19",
        "description": "EĞER yüksek ateş VEYA hipotansiyon varsa İSE aciliyet yüksektir",
        "operator": "OR",
        "conditions": [
            ("temperature", "yuksek_ates"),
            ("systolic_bp", "hipotansiyon"),
        ],
        "consequent": "yuksek",
    },
    {
        "id": "FR20",
        "description": "EĞER şiddetli ağrı VEYA taşikardi varsa İSE aciliyet yüksektir",
        "operator": "OR",
        "conditions": [
            ("pain_level", "siddetli"),
            ("heart_rate", "tasikardi"),
        ],
        "consequent": "yuksek",
    },
]


def validate_fuzzy_rules(rules: list[dict]) -> None:
    """Bulanık kural listesinin yapısal tutarlılığını doğrular."""
    if not isinstance(rules, list) or not rules:
        raise ValueError("Bulanık kural listesi boş olmayan bir liste olmalıdır.")

    seen_ids: set[str] = set()
    valid_output_terms = OUTPUT_VARIABLE["terms"]

    for rule in rules:
        rule_id = rule.get("id")
        if not isinstance(rule_id, str) or not rule_id or rule_id in seen_ids:
            raise ValueError(f"Geçersiz veya tekrarlanan kural kimliği: {rule_id}")
        seen_ids.add(rule_id)

        operator = rule.get("operator")
        if operator not in ("AND", "OR"):
            raise ValueError(f"{rule_id}: operator 'AND' veya 'OR' olmalıdır.")

        conditions = rule.get("conditions")
        if not isinstance(conditions, list) or not conditions:
            raise ValueError(f"{rule_id}: conditions boş olamaz.")

        for var_name, term_name in conditions:
            if var_name not in INPUT_VARIABLES:
                raise ValueError(f"{rule_id}: bilinmeyen giriş değişkeni '{var_name}'.")
            if term_name not in INPUT_VARIABLES[var_name]["terms"]:
                raise ValueError(
                    f"{rule_id}: '{var_name}' için geçersiz terim '{term_name}'."
                )

        consequent = rule.get("consequent")
        if consequent not in valid_output_terms:
            raise ValueError(f"{rule_id}: geçersiz çıkış terimi '{consequent}'.")


def get_fuzzy_rules() -> list[dict]:
    """Doğrulanmış bulanık kural tabanının bağımsız derin kopyasını döndürür."""
    validate_fuzzy_rules(FUZZY_RULES)
    return deepcopy(FUZZY_RULES)
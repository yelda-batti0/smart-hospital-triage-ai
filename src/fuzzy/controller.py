"""Rol 9 — Hasta Verisi (PatientData) Entegrasyon Denetleyicisi.

Rol 7 tarafından tanımlanan src.rules.patient_model.PatientData nesnesini
değiştirmeden okur; eksik (None) alanları sıfır kabul etmeden bulanık
triyaj aciliyet katsayısı (0-100) ve açıklanabilir kural izi döndürür.
"""

from src.fuzzy.inference import (
    centroid_defuzzification,
    classify_urgency_score,
    mamdani_inference,
)
from src.fuzzy.membership import fuzzify_variable
from src.rules.patient_model import PatientData


VITAL_FIELDS: tuple[str, ...] = (
    "temperature",
    "heart_rate",
    "systolic_bp",
    "pain_level",
)


def evaluate_fuzzy_triage(
    patient: PatientData,
    *,
    step: float = 0.5,
) -> dict:
    """PatientData nesnesi için bulanık triyaj aciliyet değerlendirmesi yapar.

    Parametreler:
        patient: Rol 7 veri modeline uygun salt-okunur hasta kaydı.
        step: Centroid durulaştırma sayısal integrasyon adımı (varsayılan 0.5).

    Dönüş (docs/ARAYUZ_SOZLESMELERI.md §5):
        urgency_score: 0.0–100.0 arası aciliyet katsayısı (karar üretilemiyorsa None)
        urgency_level: "low" | "moderate" | "high" | "critical" | "insufficient_data"
        memberships: Mevcut vital ölçümlerin dilsel küme üyelik dereceleri
        fired_rules: Ateşleme gücü > 0 olan bulanık kuralların listesi
        used_inputs: Hesaplamaya katılan vital alan adları
        missing_inputs: None olduğu için hesaba katılmayan vital alan adları
    """
    if not isinstance(patient, PatientData):
        raise TypeError("patient parametresi PatientData örneği olmalıdır.")

    raw_memberships: dict[str, dict[str, float] | None] = {}
    visible_memberships: dict[str, dict[str, float]] = {}
    used_inputs: list[str] = []
    missing_inputs: list[str] = []

    for field_name in VITAL_FIELDS:
        raw_value = getattr(patient, field_name)
        term_degrees = fuzzify_variable(field_name, raw_value)
        raw_memberships[field_name] = term_degrees

        if term_degrees is None:
            missing_inputs.append(field_name)
        else:
            used_inputs.append(field_name)
            visible_memberships[field_name] = {
                term: round(deg, 4) for term, deg in term_degrees.items()
            }

    aggregated_heights, fired_rules = mamdani_inference(raw_memberships)
    raw_score = centroid_defuzzification(aggregated_heights, step=step)

    urgency_score = round(raw_score, 2) if raw_score is not None else None
    urgency_level = classify_urgency_score(urgency_score)

    return {
        "urgency_score": urgency_score,
        "urgency_level": urgency_level,
        "memberships": visible_memberships,
        "fired_rules": fired_rules,
        "used_inputs": used_inputs,
        "missing_inputs": missing_inputs,
    }

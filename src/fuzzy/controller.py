"""Rol 9 — Bulanık Triyaj Denetleyicisi (Ana Giriş Noktası).

Rol 7 tarafından sağlanan src.rules.patient_model.PatientData nesnesini
salt-okunur (read-only) biçimde alır, eksik (None) ölçümleri sıfır veya
normal saymadan bulanık çıkarım yapar ve Arayüz Sözleşmesi §5 formatında
aciliyet sonucu döndürür.
"""

from src.fuzzy.inference import (
    centroid_defuzzification,
    classify_urgency_score,
    mamdani_inference,
)
from src.fuzzy.membership import INPUT_VARIABLES, fuzzify_variable
from src.rules.patient_model import PatientData


FUZZY_INPUT_FIELDS: tuple[str, ...] = (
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
    """Hasta verisi üzerinden bulanık aciliyet katsayısını (0-100) hesaplar.

    Parametreler:
        patient: Rol 7'nin doğrulanmış PatientData nesnesi.
        step: Centroid durulaştırma örnekleme adımı (varsayılan 0.5).

    Dönüş (docs/ARAYUZ_SOZLESMELERI.md §5):
        {
            "urgency_score": float | None,
            "urgency_level": str,
            "memberships": dict[str, dict[str, float]],
            "fired_rules": list[dict],
            "used_inputs": list[str],
            "missing_inputs": list[str],
        }
    """
    if not isinstance(patient, PatientData):
        raise TypeError("patient: PatientData nesnesi olmalıdır.")

    used_inputs: list[str] = []
    missing_inputs: list[str] = []
    memberships: dict[str, dict[str, float]] = {}

    for field_name in FUZZY_INPUT_FIELDS:
        if field_name not in INPUT_VARIABLES:
            continue
        raw_value = getattr(patient, field_name)
        if raw_value is None:
            missing_inputs.append(field_name)
        else:
            used_inputs.append(field_name)
            fuzzy_terms = fuzzify_variable(field_name, raw_value)
            if fuzzy_terms is not None:
                memberships[field_name] = fuzzy_terms

    aggregated_heights, fired_rules = mamdani_inference(memberships)
    raw_score = centroid_defuzzification(aggregated_heights, step=step)

    urgency_score = round(raw_score, 2) if raw_score is not None else None
    urgency_level = classify_urgency_score(urgency_score)

    return {
        "urgency_score": urgency_score,
        "urgency_level": urgency_level,
        "memberships": memberships,
        "fired_rules": fired_rules,
        "used_inputs": used_inputs,
        "missing_inputs": missing_inputs,
    }
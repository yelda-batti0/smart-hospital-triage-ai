"""Rol 9 — Bulanık Denetim ve Matematiksel Modelleme Birim Testleri."""

from math import isclose
import pytest

from src.fuzzy import (
    centroid_defuzzification,
    evaluate_fuzzy_triage,
    evaluate_rule_strength,
    fuzzify_variable,
    get_fuzzy_rules,
    mamdani_inference,
    trapezoidal,
    triangular,
)
from src.rules.patient_model import PatientData


class _FakeNumpyFloat(float):
    """numpy.float64 benzeri float alt sınıfını taklit eder."""


def test_triangular_membership() -> None:
    """Üçgen üyelik fonksiyonu sınır, tepe, ara değer ve omuz durumlarını doğrular."""
    assert triangular(35.0, 35.8, 36.8, 37.8) == 0.0
    assert triangular(38.0, 35.8, 36.8, 37.8) == 0.0
    assert triangular(36.8, 35.8, 36.8, 37.8) == 1.0
    assert isclose(triangular(36.3, 35.8, 36.8, 37.8), 0.5, rel_tol=1e-9)
    assert triangular(30.0, 30.0, 30.0, 35.0) == 1.0


def test_trapezoidal_membership() -> None:
    """Yamuk üyelik fonksiyonu tavan ve eğim bölgelerini doğrular."""
    assert trapezoidal(32.0, 30.0, 30.0, 35.0, 36.2) == 1.0
    assert trapezoidal(35.0, 30.0, 30.0, 35.0, 36.2) == 1.0
    assert isclose(trapezoidal(35.6, 30.0, 30.0, 35.0, 36.2), 0.5, rel_tol=1e-9)
    assert trapezoidal(37.0, 30.0, 30.0, 35.0, 36.2) == 0.0


def test_membership_invalid_and_real_subclasses() -> None:
    """Geçersiz parametre sırası, bool veya NaN girdilerde hata üretir; float alt sınıflarını kabul eder."""
    assert triangular(_FakeNumpyFloat(36.8), 35.8, 36.8, 37.8) == 1.0

    with pytest.raises(ValueError):
        triangular(36.0, 38.0, 36.0, 37.0)
    with pytest.raises(ValueError):
        trapezoidal(36.0, 35.0, 34.0, 36.0, 37.0)
    with pytest.raises(TypeError):
        triangular(True, 0.0, 5.0, 10.0)
    with pytest.raises(ValueError):
        triangular(float("nan"), 0.0, 5.0, 10.0)


def test_fuzzify_variable_overlap_and_none() -> None:
    """Kesişen bulanık kümeleri ve eksik (None) ölçüm davranışını doğrular."""
    assert fuzzify_variable("temperature", None) is None

    overlap = fuzzify_variable("temperature", 37.6)
    assert overlap is not None
    assert isclose(overlap["normal"], 0.2, rel_tol=1e-9)
    assert isclose(overlap["hafif_ates"], 0.25, rel_tol=1e-9)
    assert overlap["tam_normal"] == 0.0
    assert overlap["hipotermi"] == 0.0
    assert overlap["yuksek_ates"] == 0.0

    with pytest.raises(ValueError):
        fuzzify_variable("temperature", 50.0)


def test_mamdani_and_or_with_missing_data() -> None:
    """AND kurallarının eksik veride 0.0, OR kurallarının bilinen veride aktif olduğunu doğrular."""
    memberships = {
        "temperature": fuzzify_variable("temperature", 40.0),
        "heart_rate": None,
        "systolic_bp": None,
    }
    rules_by_id = {rule["id"]: rule for rule in get_fuzzy_rules()}

    # FR11: yuksek_ates AND tasikardi -> heart_rate None olduğu için 0.0 olmalı
    assert evaluate_rule_strength(rules_by_id["FR11"], memberships) == 0.0

    # FR16: yuksek_ates OR hipotansiyon -> temperature bilindiği için 1.0 olmalı
    assert evaluate_rule_strength(rules_by_id["FR16"], memberships) == 1.0

    heights, fired = mamdani_inference(memberships)
    assert heights["kritik"] == 0.0
    assert heights["yuksek"] == 1.0
    assert any(item["id"] == "FR03" for item in fired)


def test_or_rules_max_operator_and_edge_cases() -> None:
    """OR kurallarının kısmi üyeliklerde max operatörünü, tam eksik veride 0.0'ı ve uçtan uca ateşlenmesini sınar."""
    rules_by_id = {rule["id"]: rule for rule in get_fuzzy_rules()}

    # 1. FR16 (yuksek_ates OR hipotansiyon): yuksek_ates=0.5 (39.3°C), hipotansiyon=0.7 (88.9 mmHg) -> max=0.7
    partial_fr16 = {
        "temperature": fuzzify_variable("temperature", 39.3),
        "systolic_bp": fuzzify_variable("systolic_bp", 88.9),
    }
    assert isclose(
        evaluate_rule_strength(rules_by_id["FR16"], partial_fr16),
        0.7,
        rel_tol=1e-9,
    )

    # 2. FR17 (siddetli ağrı OR tasikardi): siddetli=0.4 (ağrı 7.1), tasikardi=0.8 (nabız 111) -> max=0.8
    partial_fr17 = {
        "pain_level": fuzzify_variable("pain_level", 7.1),
        "heart_rate": fuzzify_variable("heart_rate", 111.0),
    }
    assert isclose(
        evaluate_rule_strength(rules_by_id["FR17"], partial_fr17),
        0.8,
        rel_tol=1e-9,
    )

    # 3. OR kuralındaki tüm değişkenler eksik (None) ise 0.0 dönmeli
    all_missing = {"temperature": None, "systolic_bp": None}
    assert evaluate_rule_strength(rules_by_id["FR16"], all_missing) == 0.0

    # 4. Uçtan uca evaluate_fuzzy_triage içinde FR16 ve FR17 ateşlenmesi
    patient = PatientData(
        age=42,
        temperature=39.3,
        heart_rate=111,
        systolic_bp=89,
        pain_level=7,
    )
    result = evaluate_fuzzy_triage(patient)
    fired_by_id = {item["id"]: item for item in result["fired_rules"]}
    assert "FR16" in fired_by_id
    assert fired_by_id["FR16"]["strength"] == round(9 / 13, 4)
    assert "FR17" in fired_by_id
    assert fired_by_id["FR17"]["strength"] == 0.8


def test_centroid_defuzzification() -> None:
    """Centroid durulaştırma ağırlık merkezi ve boş küme davranışını sınar."""
    empty_heights = {"dusuk": 0.0, "orta": 0.0, "yuksek": 0.0, "kritik": 0.0}
    assert centroid_defuzzification(empty_heights) is None

    low_only = {"dusuk": 1.0, "orta": 0.0, "yuksek": 0.0, "kritik": 0.0}
    low_centroid = centroid_defuzzification(low_only)
    assert low_centroid is not None and low_centroid < 20.0

    critical_only = {"dusuk": 0.0, "orta": 0.0, "yuksek": 0.0, "kritik": 1.0}
    critical_centroid = centroid_defuzzification(critical_only)
    assert critical_centroid is not None and critical_centroid > 85.0


def test_evaluate_fuzzy_triage_scenarios() -> None:
    """Normal, kritik, sınır anormallik ve eksik vital bulgulu hastaları sınar."""
    # 1. Tüm vitaller tam normal -> 12.7 / low
    normal_patient = PatientData(
        age=30,
        temperature=36.8,
        heart_rate=78,
        systolic_bp=118,
        pain_level=1,
    )
    res_normal = evaluate_fuzzy_triage(normal_patient)
    assert res_normal["urgency_score"] == 12.7
    assert res_normal["urgency_level"] == "low"
    assert len(res_normal["used_inputs"]) == 4
    assert res_normal["missing_inputs"] == []

    # 2. Ağır kritik hasta -> critical seviyesine ulaşabilmeli
    critical_patient = PatientData(
        age=68,
        temperature=44.0,
        heart_rate=240,
        systolic_bp=45,
        pain_level=10,
    )
    res_critical = evaluate_fuzzy_triage(critical_patient)
    assert res_critical["urgency_score"] is not None
    assert res_critical["urgency_score"] >= 78.0
    assert res_critical["urgency_level"] == "critical"
    fired_ids = {item["id"] for item in res_critical["fired_rules"]}
    assert "FR11" in fired_ids
    assert "FR12" in fired_ids

    # 3. Yüksek ateş yanına normal nabız eklendiğinde skor düşmemeli
    fever_only = evaluate_fuzzy_triage(PatientData(age=45, temperature=43.0))
    fever_plus_normal_hr = evaluate_fuzzy_triage(
        PatientData(age=45, temperature=43.0, heart_rate=78)
    )
    assert fever_only["urgency_score"] == 71.0
    assert fever_plus_normal_hr["urgency_score"] == 71.0
    assert fever_plus_normal_hr["urgency_level"] == "high"

    # 4. Sınır hipertansiyon (140) yanına ağrı=0 eklendiğinde FR01 ateşlenip skoru düşürmemeli
    borderline_htn = evaluate_fuzzy_triage(
        PatientData(age=50, temperature=36.8, heart_rate=70, systolic_bp=140)
    )
    borderline_htn_with_zero_pain = evaluate_fuzzy_triage(
        PatientData(
            age=50,
            temperature=36.8,
            heart_rate=70,
            systolic_bp=140,
            pain_level=0,
        )
    )
    assert borderline_htn["urgency_score"] == 70.56
    assert borderline_htn["urgency_level"] == "high"
    assert borderline_htn_with_zero_pain["urgency_score"] == 70.56
    assert borderline_htn_with_zero_pain["urgency_level"] == "high"

    # 5. Tüm vital bulgular eksik -> insufficient_data
    empty_vitals_patient = PatientData(age=40)
    res_empty = evaluate_fuzzy_triage(empty_vitals_patient)
    assert res_empty["urgency_score"] is None
    assert res_empty["urgency_level"] == "insufficient_data"
    assert res_empty["fired_rules"] == []
    assert res_empty["used_inputs"] == []


def test_boundary_normal_pain_three_no_dead_zone() -> None:
    """Sınır noktada (ağrı=3, gerisi normal) üyelik deliğine düşmeden low üretildiğini doğrular."""
    patient = PatientData(
        age=35,
        temperature=36.8,
        heart_rate=78,
        systolic_bp=118,
        pain_level=3,
    )
    result = evaluate_fuzzy_triage(patient)
    assert result["urgency_score"] is not None
    assert result["urgency_level"] == "low"
    assert any(rule["id"] == "FR01" for rule in result["fired_rules"])


def test_patient_immutability_and_type_check() -> None:
    """PatientData nesnesinin değiştirilmediğini ve yanlış türlerin reddedildiğini doğrular."""
    patient = PatientData(
        age=50,
        temperature=38.5,
        lab_results={"crp": 12.0},
    )
    evaluate_fuzzy_triage(patient)

    assert patient.age == 50
    assert patient.temperature == 38.5
    assert patient.heart_rate is None
    assert patient.lab_results == {"crp": 12.0}

    with pytest.raises(TypeError):
        evaluate_fuzzy_triage({"age": 50, "temperature": 38.5})  # type: ignore[arg-type]

with pytest.raises(TypeError):
        evaluate_fuzzy_triage({"age": 50, "temperature": 38.5})  # type: ignore[arg-type]


def test_or_rule_takes_maximum_when_both_known() -> None:
    """OR kuralinda iki degisken de biliniyorsa maksimum alinmali (min degil)."""
    memberships = {
        "temperature": fuzzify_variable("temperature", 40.0),
        "systolic_bp": fuzzify_variable("systolic_bp", 118),
    }
    rules_by_id = {rule["id"]: rule for rule in get_fuzzy_rules()}
    assert memberships["systolic_bp"]["hipotansiyon"] == 0.0
    assert evaluate_rule_strength(rules_by_id["FR16"], memberships) == 1.0

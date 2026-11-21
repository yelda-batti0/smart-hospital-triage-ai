"""Hasta sözleşmesi, doğrulama ve başlangıç olguları testleri (Rol 7)."""

from copy import deepcopy

import pytest

from src.rules.patient_model import PatientData, patient_to_facts


def test_valid_patient():
    patient = PatientData(
        age=45, temperature=37.2, heart_rate=80,
        systolic_bp=120, diastolic_bp=80, pain_level=3,
        chest_pain=False,
        lab_results={"glucose": 95, "crp": 4.5, "troponin_positive": False},
    )

    assert patient.age == 45
    assert patient.temperature == 37.2
    assert patient.heart_rate == 80
    assert patient.systolic_bp == 120
    assert patient.diastolic_bp == 80
    assert patient.pain_level == 3
    assert patient.chest_pain is False
    assert patient.lab_results == {
        "glucose": 95.0, "crp": 4.5, "troponin_positive": False,
    }
    assert type(patient.lab_results["glucose"]) is float


def test_missing_measurements_remain_unknown():
    patient = PatientData(age=30)

    assert patient.temperature is None
    assert patient.heart_rate is None
    assert patient.systolic_bp is None
    assert patient.diastolic_bp is None
    assert patient.pain_level is None
    assert patient.chest_pain is None
    assert patient.lab_results == {}
    assert patient_to_facts(patient) == {"age": 30}


def test_age_is_required():
    with pytest.raises(TypeError):
        PatientData()


@pytest.mark.parametrize(
    "name, minimum, maximum",
    [
        ("age", 0, 120), ("temperature", 30, 45),
        ("heart_rate", 20, 250), ("systolic_bp", 40, 300),
        ("diastolic_bp", 20, 200), ("pain_level", 0, 10),
    ],
)
def test_measurement_boundaries(name, minimum, maximum):
    for value in (minimum, maximum):
        values = {"age": 30, name: value}
        assert getattr(PatientData(**values), name) == value

    for value in (minimum - 1, maximum + 1):
        with pytest.raises(ValueError, match=name):
            PatientData(**{"age": 30, name: value})


@pytest.mark.parametrize("name", [
    "age", "temperature", "heart_rate", "systolic_bp",
    "diastolic_bp", "pain_level",
])
@pytest.mark.parametrize("value", [True, False, "40", [], {}])
def test_numeric_fields_reject_wrong_types(name, value):
    with pytest.raises(TypeError, match=name):
        PatientData(**{"age": 30, name: value})


@pytest.mark.parametrize("name, value", [
    ("age", 30.0), ("heart_rate", 80.0), ("systolic_bp", 120.0),
    ("diastolic_bp", 80.0), ("pain_level", 3.0), ("age", None),
])
def test_integer_fields_do_not_coerce_values(name, value):
    with pytest.raises(TypeError, match=name):
        PatientData(**{"age": 30, name: value})


@pytest.mark.parametrize("name", [
    "age", "temperature", "heart_rate", "systolic_bp",
    "diastolic_bp", "pain_level",
])
@pytest.mark.parametrize("value", [float("nan"), float("inf"), -float("inf")])
def test_numeric_fields_reject_non_finite_values(name, value):
    expected_error = ValueError if name == "temperature" else TypeError
    with pytest.raises(expected_error, match=name):
        PatientData(**{"age": 30, name: value})


def test_integer_temperature_is_stored_as_float():
    patient = PatientData(age=30, temperature=37)
    assert type(patient.temperature) is float
    assert patient.temperature == 37.0


@pytest.mark.parametrize("value", [0, 1, "False", "true", [], {}])
def test_chest_pain_requires_boolean(value):
    with pytest.raises(TypeError, match="chest_pain"):
        PatientData(age=30, chest_pain=value)


@pytest.mark.parametrize("systolic, diastolic", [(80, 80), (80, 90)])
def test_invalid_blood_pressure_relationship(systolic, diastolic):
    with pytest.raises(ValueError, match="systolic_bp"):
        PatientData(age=30, systolic_bp=systolic, diastolic_bp=diastolic)


@pytest.mark.parametrize("systolic, diastolic", [(120, None), (None, 80)])
def test_partial_blood_pressure_is_allowed(systolic, diastolic):
    patient = PatientData(age=30, systolic_bp=systolic, diastolic_bp=diastolic)
    assert patient.systolic_bp == systolic
    assert patient.diastolic_bp == diastolic


@pytest.mark.parametrize("value", [None, [], "glucose=90", True])
def test_lab_results_require_dictionary(value):
    with pytest.raises(TypeError, match="lab_results"):
        PatientData(age=30, lab_results=value)


@pytest.mark.parametrize("key", ["unknown", "age", "lab.glucose"])
def test_unknown_lab_keys_are_rejected(key):
    with pytest.raises(ValueError, match="Desteklenmeyen tahlil"):
        PatientData(age=30, lab_results={key: 1})


def test_lab_keys_require_strings():
    with pytest.raises(TypeError, match="anahtar"):
        PatientData(age=30, lab_results={1: 90})


@pytest.mark.parametrize("name, maximum", [("glucose", 1000), ("crp", 500)])
def test_numeric_lab_boundaries(name, maximum):
    for value in (0, maximum):
        patient = PatientData(age=30, lab_results={name: value})
        assert patient.lab_results[name] == value

    for value in (-1, maximum + 1, float("nan"), float("inf"), -float("inf")):
        with pytest.raises(ValueError, match=name):
            PatientData(age=30, lab_results={name: value})


@pytest.mark.parametrize("name", ["glucose", "crp"])
@pytest.mark.parametrize("value", [True, False, None, "90", [], {}])
def test_numeric_labs_reject_wrong_types(name, value):
    with pytest.raises(TypeError, match=name):
        PatientData(age=30, lab_results={name: value})


@pytest.mark.parametrize("value", [True, False])
def test_boolean_lab_accepts_explicit_findings(value):
    patient = PatientData(age=30, lab_results={"troponin_positive": value})
    assert patient.lab_results["troponin_positive"] is value


@pytest.mark.parametrize("value", [0, 1, None, "positive", float("nan"), float("inf")])
def test_boolean_lab_rejects_non_booleans(value):
    with pytest.raises(TypeError, match="troponin_positive"):
        PatientData(age=30, lab_results={"troponin_positive": value})


def test_default_lab_dictionaries_are_independent():
    first = PatientData(age=20)
    second = PatientData(age=40)

    first.lab_results["glucose"] = 90.0
    assert first.lab_results is not second.lab_results
    assert second.lab_results == {}


def test_supplied_lab_dictionary_is_copied():
    original = {"glucose": 90}
    first = PatientData(age=20, lab_results=original)
    second = PatientData(age=40, lab_results=original)

    assert original == {"glucose": 90}
    assert type(original["glucose"]) is int
    original["glucose"] = 100
    first.lab_results["glucose"] = 110.0
    assert second.lab_results == {"glucose": 90.0}


def test_fact_conversion_preserves_values_and_separates_lab_names():
    patient = PatientData(
        age=0, temperature=37.5, heart_rate=80,
        systolic_bp=120, diastolic_bp=80, pain_level=0,
        chest_pain=False,
        lab_results={"glucose": 0, "crp": 2.5, "troponin_positive": False},
    )

    assert patient_to_facts(patient) == {
        "age": 0, "temperature": 37.5, "heart_rate": 80,
        "systolic_bp": 120, "diastolic_bp": 80, "pain_level": 0,
        "chest_pain": False, "lab.glucose": 0.0, "lab.crp": 2.5,
        "lab.troponin_positive": False,
    }


def test_fact_conversion_preserves_positive_boolean_findings():
    patient = PatientData(
        age=30, chest_pain=True, lab_results={"troponin_positive": True},
    )
    facts = patient_to_facts(patient)
    assert facts["chest_pain"] is True
    assert facts["lab.troponin_positive"] is True
    assert "temperature" not in facts


def test_fact_conversion_does_not_modify_patient():
    patient = PatientData(age=30, lab_results={"glucose": 90})
    before = deepcopy(patient)

    facts = patient_to_facts(patient)
    assert patient == before

    facts["age"] = 100
    facts["lab.glucose"] = 999.0
    assert patient == before
    assert patient_to_facts(patient) == {"age": 30, "lab.glucose": 90.0}


def test_fact_conversion_requires_patient_data():
    with pytest.raises(TypeError, match="PatientData"):
        patient_to_facts({"age": 30})

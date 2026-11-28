"""Rol 7 ek nihai göstergeleri: mevcut Rol 8 motoruyla entegrasyon testleri."""

from copy import deepcopy

import pytest

from src.rules.conflict_resolution import resolve_conflicts
from src.rules.explanation import explain_inference, explain_rule_dependencies
from src.rules.inference_engine import (
    evaluate_final_rules,
    forward_chaining,
    separate_rules,
)
from src.rules.knowledge_base import FINAL_FACT_VALUES, get_rules, validate_rule
from src.rules.patient_model import PatientData, patient_to_facts


INDICATORS = {
    "indicator.inflammatory_pattern",
    "indicator.chest_troponin_pattern",
    "indicator.age_low_bp_pattern",
}


def _run(patient, rules=None):
    """Gerçek motorun public API'lerini çağırır; ayrı çıkarım mantığı içermez."""
    intermediate, final = separate_rules(get_rules() if rules is None else rules)
    chain = forward_chaining(patient_to_facts(patient), intermediate)
    return chain, evaluate_final_rules(chain["facts"], final)


@pytest.mark.parametrize("rule_id, source, indicator, priority", [
    ("R021", "risk.combined_inflammation", "indicator.inflammatory_pattern", 80),
    ("R022", "risk.chest_lab_combination", "indicator.chest_troponin_pattern", 100),
    ("R023", "risk.age_pressure_combination", "indicator.age_low_bp_pattern", 90),
])
def test_indicator_rules_use_existing_intermediates(rule_id, source, indicator, priority):
    rule = next(rule for rule in get_rules() if rule["id"] == rule_id)
    assert rule["conditions"] == [{"field": source, "operator": "==", "value": True}]
    assert rule["conclusion"] == {"fact": indicator, "value": "present"}
    assert rule["priority"] == priority
    assert FINAL_FACT_VALUES[indicator] == frozenset({"present"})
    assert validate_rule(rule) is None


@pytest.mark.parametrize("values, indicator, source, rule_id", [
    ({"age": 40, "temperature": 39.0, "heart_rate": 110, "lab_results": {"crp": 20}},
     "indicator.inflammatory_pattern", "risk.combined_inflammation", "R021"),
    ({"age": 45, "chest_pain": True, "lab_results": {"troponin_positive": True}},
     "indicator.chest_troponin_pattern", "risk.chest_lab_combination", "R022"),
    ({"age": 70, "systolic_bp": 85},
     "indicator.age_low_bp_pattern", "risk.age_pressure_combination", "R023"),
])
def test_actual_engine_produces_review_and_indicator(values, indicator, source, rule_id):
    patient = PatientData(**values)
    before = deepcopy(patient)
    chain, final = _run(patient)
    assert chain["facts"][source] is True
    assert not INDICATORS.intersection(chain["facts"])
    assert final["decision"]["facts"] == {
        "decision.review_level": "priority_review", indicator: "present",
    }
    assert final["decision"]["supporting_rules"][indicator] == [rule_id]
    record = next(record for record in final["final_trace"] if record["rule_id"] == rule_id)
    assert record["used_facts"] == {source: True}
    assert patient == before


def test_all_indicators_coexist_and_review_support_is_unchanged():
    patient = PatientData(
        age=70, temperature=39.0, heart_rate=110, systolic_bp=85,
        diastolic_bp=50, pain_level=8, chest_pain=True,
        lab_results={"crp": 20.0, "troponin_positive": True, "glucose": 60.0},
    )
    _, final = _run(patient)
    decision = final["decision"]
    assert decision["facts"] == {
        "decision.review_level": "priority_review",
        **{indicator: "present" for indicator in INDICATORS},
    }
    assert decision["supporting_rules"]["decision.review_level"] == ["R018", "R019", "R017"]
    assert decision["winners"]["decision.review_level"]["id"] == "R018"
    assert all(not rejected for rejected in decision["rejected"].values())
    assert resolve_conflicts(list(reversed(final["candidates"]))) == decision


@pytest.mark.parametrize("values", [
    {"age": 40},
    {"age": 70},
    {"age": 40, "temperature": 39.0},
    {"age": 40, "temperature": 37.0, "heart_rate": 80, "pain_level": 2, "chest_pain": False},
    {"age": 40, "temperature": 39.0, "heart_rate": 110, "lab_results": {"crp": 20}},
    {"age": 45, "chest_pain": True, "lab_results": {"troponin_positive": True}},
    {"age": 70, "temperature": 37.0, "heart_rate": 80, "systolic_bp": 85,
     "pain_level": 2, "chest_pain": False},
])
def test_legacy_rules_and_review_results_remain_unchanged(values):
    patient = PatientData(**values)
    rules = get_rules()
    old_chain, old_final = _run(patient, rules[:20])
    chain, final = _run(patient, rules)
    assert chain == old_chain
    legacy_candidates = [rule for rule in final["candidates"] if rule["id"] <= "R020"]
    legacy_trace = [record for record in final["final_trace"] if record["rule_id"] <= "R020"]
    assert legacy_candidates == old_final["candidates"]
    assert legacy_trace == old_final["final_trace"]
    for name in ("facts", "supporting_rules", "winners", "rejected"):
        current = final["decision"][name].get("decision.review_level")
        previous = old_final["decision"][name].get("decision.review_level")
        assert current == previous


@pytest.mark.parametrize("values", [
    {"age": 40, "heart_rate": 110, "lab_results": {"crp": 20}},
    {"age": 40, "temperature": 39.0, "lab_results": {"crp": 20}},
    {"age": 40, "temperature": 39.0, "heart_rate": 110},
    {"age": 40, "chest_pain": None, "lab_results": {"troponin_positive": True}},
    {"age": 40, "chest_pain": True},
    {"age": 40, "systolic_bp": 85},
    {"age": 70, "systolic_bp": None},
])
def test_missing_component_does_not_produce_indicator(values):
    _, final = _run(PatientData(**values))
    assert not INDICATORS.intersection(final["decision"]["facts"])


@pytest.mark.parametrize("chest_pain", [None, False, True])
@pytest.mark.parametrize("troponin", [None, False, True])
def test_unknown_and_negative_findings_are_distinct(chest_pain, troponin):
    patient = PatientData(
        age=45, chest_pain=chest_pain,
        lab_results={} if troponin is None else {"troponin_positive": troponin},
    )
    initial = patient_to_facts(patient)
    assert ("chest_pain" in initial) == (chest_pain is not None)
    assert ("lab.troponin_positive" in initial) == (troponin is not None)
    if chest_pain is not None:
        assert initial["chest_pain"] is chest_pain
    if troponin is not None:
        assert initial["lab.troponin_positive"] is troponin
    _, final = _run(patient)
    produced = "indicator.chest_troponin_pattern" in final["decision"]["facts"]
    assert produced == (chest_pain is True and troponin is True)


def test_existing_review_conflict_does_not_discard_indicator():
    patient = PatientData(
        age=70, temperature=37.0, heart_rate=80, systolic_bp=85,
        diastolic_bp=50, pain_level=2, chest_pain=False,
    )
    _, final = _run(patient)
    decision = final["decision"]
    assert {rule["id"] for rule in final["candidates"]} == {"R019", "R020", "R023"}
    assert decision["facts"] == {
        "decision.review_level": "priority_review", "indicator.age_low_bp_pattern": "present",
    }
    assert decision["winners"]["decision.review_level"]["id"] == "R019"
    assert [rule["id"] for rule in decision["rejected"]["decision.review_level"]] == ["R020"]
    assert decision["rejected"]["indicator.age_low_bp_pattern"] == []


@pytest.mark.parametrize("indicator", sorted(INDICATORS))
def test_indicators_are_terminal_and_cannot_be_rule_conditions(indicator):
    rule = get_rules()[-1]
    rule["conditions"] = [{"field": indicator, "operator": "==", "value": "present"}]
    with pytest.raises(ValueError, match="Nihai olgu"):
        validate_rule(rule)


@pytest.mark.parametrize("value", [None, False, True, "absent", "diagnosed"])
def test_indicator_values_follow_existing_final_string_contract(value):
    rule = get_rules()[-1]
    rule["conclusion"]["value"] = value
    with pytest.raises((TypeError, ValueError)):
        validate_rule(rule)


def test_existing_explanation_includes_indicator_and_dependency():
    chain, final = _run(PatientData(age=70, systolic_bp=85))
    explanation = explain_inference(chain["trace"], final)
    dependencies = explain_rule_dependencies(chain["trace"], final["final_trace"])
    assert "indicator.age_low_bp_pattern = present" in explanation
    assert "R023" in explanation
    assert "klinik tanı değildir" in explanation
    assert "risk.age_pressure_combination <- R016" in dependencies

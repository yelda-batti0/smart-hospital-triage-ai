
import pytest

from src.rules.inference_engine import (
    evaluate_condition,
    evaluate_rule,
    separate_rules,
    forward_chaining,
    evaluate_final_rules,
)
from src.rules.knowledge_base import get_rules

from src.rules.explanation import (
    explain_inference,
    explain_rule_dependencies
)
from src.rules.inference_engine import evaluate_rule_based_triage
from src.rules.patient_model import PatientData

def test_evaluate_condition():
    condition = {
        "field": "age",
        "operator": ">=",
        "value": 65
    }

    assert evaluate_condition(condition, {"age": 70}) is True
    assert evaluate_condition(condition, {"age": 50}) is False
    assert evaluate_condition(condition, {}) is False


def test_evaluate_rule():
    rule = {
        "conditions": [
            {"field": "age", "operator": ">=", "value": 65},
            {"field": "temperature", "operator": ">=", "value": 38.0}
        ]
    }

    facts = {
        "age": 70,
        "temperature": 39.0
    }

    assert evaluate_rule(rule, facts) is True

    # Yas kosulu saglanmazsa kural calismamali.
    assert evaluate_rule(rule, {
        "age": 50,
        "temperature": 39.0
    }) is False

    # Sicaklik kosulu saglanmazsa kural calismamali.
    assert evaluate_rule(rule, {
        "age": 70,
        "temperature": 37.0
    }) is False


def test_separate_rules():
    rules = get_rules()

    intermediate_rules, final_rules = separate_rules(rules)

    assert len(intermediate_rules) == 16
    assert len(final_rules) == 7


def test_forward_chaining_produces_intermediate_facts():
    rules = get_rules()
    intermediate_rules, _ = separate_rules(rules)

    initial_facts = {
        "age": 70,
        "systolic_bp": 85
    }

    result = forward_chaining(initial_facts, intermediate_rules)

    assert result["facts"]["risk.advanced_age"] is True
    assert result["facts"]["risk.low_blood_pressure"] is True
    assert result["facts"]["risk.age_pressure_combination"] is True

    assert {"R001", "R006", "R016"}.issubset(
        result["fired_rule_ids"]
    )


def test_full_inference_and_conflict_resolution():
    rules = get_rules()
    intermediate_rules, final_rules = separate_rules(rules)

    initial_facts = {
        "age": 70,
        "systolic_bp": 85,
        "temperature": 37.0,
        "heart_rate": 80,
        "pain_level": 2,
        "chest_pain": False
    }

    inference_result = forward_chaining(
        initial_facts,
        intermediate_rules
    )

    final_result = evaluate_final_rules(
        inference_result["facts"],
        final_rules
    )

    candidate_ids = {
        rule["id"] for rule in final_result["candidates"]
    }

    assert candidate_ids == {"R019", "R020", "R023"}

    decision = final_result["decision"]

    assert decision["facts"]["decision.review_level"] == "priority_review"
    assert decision["winners"]["decision.review_level"]["id"] == "R019"

    rejected_ids = [
        rule["id"]
        for rule in decision["rejected"]["decision.review_level"]
    ]

    assert rejected_ids == ["R020"]


def test_explain_inference_shows_winning_and_rejected_rules():
    rules = get_rules()
    intermediate_rules, final_rules = separate_rules(rules)

    initial_facts = {
        "age": 70,
        "systolic_bp": 85,
        "temperature": 37.0,
        "heart_rate": 80,
        "pain_level": 2,
        "chest_pain": False
    }

    inference_result = forward_chaining(
        initial_facts,
        intermediate_rules
    )

    final_result = evaluate_final_rules(
        inference_result["facts"],
        final_rules
    )

    explanation = explain_inference(
        inference_result["trace"],
        final_result
    )

    assert "R019" in explanation
    assert "R020" in explanation
    assert "KAZANAN KARARLAR" in explanation
    assert "ELENEN KARAR ADAYLARI" in explanation


def test_explain_inference_when_no_decision_exists():
    final_result = evaluate_final_rules({}, [])

    explanation = explain_inference([], final_result)

    assert "Herhangi bir ara kural çalıştırılmadı." in explanation
    assert "Herhangi bir nihai karar üretilemedi." in explanation
    assert "Elenen karar adayı bulunmuyor." in explanation

def test_explain_rule_dependencies_shows_rule_sources():
    trace = [
        {
            "step": 1,
            "rule_id": "R001",
            "rule_name": "İleri yaş göstergesi",
            "used_facts": {"age": 70},
            "conclusion": {
                "fact": "risk.advanced_age",
                "value": True
            },
            "explanation": "Test açıklaması"
        },
        {
            "step": 2,
            "rule_id": "R016",
            "rule_name": "Yaş ve düşük basınç birleşimi",
            "used_facts": {
                "risk.advanced_age": True,
                "risk.low_blood_pressure": True
            },
            "conclusion": {
                "fact": "risk.age_pressure_combination",
                "value": True
            },
            "explanation": "Test açıklaması"
        }
    ]

    dependency_explanation = explain_rule_dependencies(trace)

    # R001'in ileri yas olgusunu urettiği gösterilmeli.
    assert "risk.advanced_age <- R001" in dependency_explanation

    # Başlangıç olgusu olan düşük tansiyonun kaynağı doğru gösterilmeli.
    assert "risk.low_blood_pressure <- başlangıç olgusu" in dependency_explanation

    # R016'nın birleşik risk olgusunu ürettiği gösterilmeli.
    

def test_explain_rule_dependencies_includes_final_rules():
    rules = get_rules()
    intermediate_rules, final_rules = separate_rules(rules)

    initial_facts = {
        "age": 70,
        "systolic_bp": 85,
        "temperature": 37.0,
        "heart_rate": 80,
        "pain_level": 2,
        "chest_pain": False
    }

    inference_result = forward_chaining(
        initial_facts,
        intermediate_rules
    )

    final_result = evaluate_final_rules(
        inference_result["facts"],
        final_rules
    )

    explanation = explain_rule_dependencies(
        inference_result["trace"],
        final_result["final_trace"]
    )

    assert "R016" in explanation
    assert "R019" in explanation
    assert "risk.age_pressure_combination <- R016" in explanation

def test_evaluate_condition_with_none_value():
    condition = {
        "field": "temperature",
        "operator": ">=",
        "value": 38.0
    }

    assert evaluate_condition(condition, {"temperature": None}) is False


def test_evaluate_condition_with_unsupported_operator():
    condition = {
        "field": "age",
        "operator": "LIKE",
        "value": 65
    }

    assert evaluate_condition(condition, {"age": 70}) is False


def test_evaluate_rule_with_missing_condition():
    rule = {
        "conditions": [
            {"field": "age", "operator": ">=", "value": 65},
            {"field": "temperature", "operator": ">=", "value": 38.0}
        ]
    }

    facts = {
        "age": 70
    }

    assert evaluate_rule(rule, facts) is False


def test_forward_chaining_does_not_modify_initial_facts():
    rules = get_rules()
    intermediate_rules, _ = separate_rules(rules)

    initial_facts = {
        "age": 70,
        "systolic_bp": 85
    }

    original_facts = initial_facts.copy()

    forward_chaining(initial_facts, intermediate_rules)

    assert initial_facts == original_facts


def test_forward_chaining_works_with_reversed_rule_order():
    rules = get_rules()
    intermediate_rules, _ = separate_rules(rules)

    initial_facts = {
        "age": 70,
        "systolic_bp": 85
    }

    result = forward_chaining(
        initial_facts,
        list(reversed(intermediate_rules))
    )

    assert result["facts"]["risk.advanced_age"] is True
    assert result["facts"]["risk.low_blood_pressure"] is True
    assert result["facts"]["risk.age_pressure_combination"] is True

    assert {"R001", "R006", "R016"}.issubset(
        result["fired_rule_ids"]
    )


def test_forward_chaining_with_empty_initial_facts():
    rules = get_rules()
    intermediate_rules, _ = separate_rules(rules)

    result = forward_chaining({}, intermediate_rules)

    assert result["facts"] == {}
    assert result["fired_rule_ids"] == set()
    assert result["trace"] == []

def test_forward_chaining_raises_error_on_conflicting_fact():
    initial_facts = {"age": 70}

    rules = [
        {
            "id": "R001",
            "name": "İlk yaş kuralı",
            "conditions": [
                {"field": "age", "operator": ">=", "value": 65}
            ],
            "conclusion": {
                "fact": "risk.advanced_age",
                "value": True
            },
            "priority": 30,
            "explanation": "İlk kural."
        },
        {
            "id": "R002",
            "name": "Çelişen yaş kuralı",
            "conditions": [
                {"field": "age", "operator": ">=", "value": 65}
            ],
            "conclusion": {
                "fact": "risk.advanced_age",
                "value": False
            },
            "priority": 20,
            "explanation": "Çelişen kural."
        }
    ]

    with pytest.raises(ValueError, match="Çelişen olgu"):
        forward_chaining(initial_facts, rules)

def test_evaluate_rule_based_triage_end_to_end():
    """Yas 70 ve dusuk tansiyon hastasi oncelikli inceleme kararina ulasmali."""
    patient = PatientData(
        age=70,
        temperature=37.0,
        heart_rate=80,
        systolic_bp=85,
        diastolic_bp=70,
        pain_level=2,
        chest_pain=False,
        lab_results={}
    )

    result = evaluate_rule_based_triage(patient)

    # Ileri zincirleme yas ve dusuk tansiyon kombinasyonunu üretmeli.
    assert result["facts"]["risk.age_pressure_combination"] is True

    karar = result["final_result"]["decision"]

    # Nihai karar dogru olmalı.
    assert karar["facts"]["decision.review_level"] == "priority_review"
    assert karar["facts"]["indicator.age_low_bp_pattern"] == "present"

    # Cakisma cozumu: R019 kazanmalı, R020 elenmeli.
    assert karar["supporting_rules"]["decision.review_level"] == ["R019"]

    reddedilen = [
        kural["id"]
        for kural in karar["rejected"]["decision.review_level"]
    ]
    assert reddedilen == ["R020"]

    # Aciklama ve bagimlilik ciktilari uretilmeli.
    assert result["explanation"]
    assert result["dependencies"]
"""Kural yapısı ve statik bağlantılar; uçtan uca çıkarım testi içermez."""

from copy import deepcopy

import pytest

from src.rules.knowledge_base import (
    FINAL_FACT_VALUES,
    INPUT_FACT_TYPES,
    INTERMEDIATE_FACTS,
    RULES,
    SUPPORTED_OPERATORS,
    get_rules,
    validate_knowledge_base,
    validate_rule,
)
from src.rules.patient_model import PatientData, patient_to_facts


def test_catalog_structure_and_unique_ids():
    assert validate_knowledge_base(RULES) is None
    assert len(RULES) == 23
    assert [rule["id"] for rule in RULES] == [f"R{number:03}" for number in range(1, 24)]
    assert len({rule["id"] for rule in RULES}) == len(RULES)
    assert any(len(rule["conditions"]) == 1 for rule in RULES)
    assert any(len(rule["conditions"]) > 1 for rule in RULES)


def test_input_vocabulary_matches_patient_api():
    patient = PatientData(
        age=70, temperature=39.0, heart_rate=110,
        systolic_bp=120, diastolic_bp=80, pain_level=4, chest_pain=False,
        lab_results={"glucose": 95.0, "crp": 20.0, "troponin_positive": False},
    )
    assert set(patient_to_facts(patient)) == set(INPUT_FACT_TYPES)


def test_initial_intermediate_and_final_facts_are_separate():
    assert set(INPUT_FACT_TYPES).isdisjoint(INTERMEDIATE_FACTS)
    assert set(INPUT_FACT_TYPES).isdisjoint(FINAL_FACT_VALUES)
    assert INTERMEDIATE_FACTS.isdisjoint(FINAL_FACT_VALUES)
    produced = {rule["conclusion"]["fact"] for rule in RULES}
    assert produced == INTERMEDIATE_FACTS | set(FINAL_FACT_VALUES)
    for rule in RULES:
        for condition in rule["conditions"]:
            assert condition["field"] not in FINAL_FACT_VALUES


def test_intermediate_flags_are_positive_and_independent():
    flags = [rule["conclusion"] for rule in RULES
             if rule["conclusion"]["fact"] in INTERMEDIATE_FACTS]
    assert len(flags) == 16
    assert len({flag["fact"] for flag in flags}) == 16
    assert all(flag["value"] is True for flag in flags)


def test_every_referenced_intermediate_fact_has_a_producer():
    produced = {rule["conclusion"]["fact"] for rule in RULES}
    referenced = {
        condition["field"]
        for rule in RULES for condition in rule["conditions"]
        if condition["field"] in INTERMEDIATE_FACTS
    }
    assert referenced <= produced


def test_intermediate_dependency_graph_is_acyclic():
    # Yalnız olgu adları arasındaki kenarlar incelenir; koşullar çalıştırılmaz.
    graph = {fact: set() for fact in INTERMEDIATE_FACTS}
    for rule in RULES:
        target = rule["conclusion"]["fact"]
        if target in INTERMEDIATE_FACTS:
            for condition in rule["conditions"]:
                source = condition["field"]
                if source in INTERMEDIATE_FACTS:
                    graph[source].add(target)

    visited = set()
    active = set()

    def visit(fact):
        assert fact not in active, f"Ara olgu bağımlılık döngüsü: {fact}"
        if fact in visited:
            return
        active.add(fact)
        for target in sorted(graph[fact]):
            visit(target)
        active.remove(fact)
        visited.add(fact)

    for fact in sorted(graph):
        visit(fact)
    assert visited == INTERMEDIATE_FACTS


def test_all_rules_are_structurally_reachable_from_initial_facts():
    # Tüm başlangıç adlarının sağlanabildiği varsayılır. Bu statik tarama
    # değerleri/işleçleri değerlendirmez; sayısal sağlanabilirlik testi değildir.
    available = set(INPUT_FACT_TYPES)
    remaining = list(RULES)
    reached_ids = set()

    while remaining:
        reachable = [
            rule for rule in remaining
            if {condition["field"] for condition in rule["conditions"]} <= available
        ]
        assert reachable, f"Yapısal olarak erişilemeyen kurallar: {[r['id'] for r in remaining]}"
        available.update(rule["conclusion"]["fact"] for rule in reachable)
        reached_ids.update(rule["id"] for rule in reachable)
        remaining = [rule for rule in remaining if rule["id"] not in reached_ids]

    assert reached_ids == {rule["id"] for rule in RULES}


@pytest.mark.parametrize("source_ids, combined_id, final_id", [
    (["R002", "R004", "R012"], "R014", "R017"),
    (["R009", "R013"], "R015", "R018"),
    (["R001", "R006"], "R016", "R019"),
])
def test_chaining_links_are_present(source_ids, combined_id, final_id):
    # Yalnız katalog bağlantıları doğrulanır; kurallar çalıştırılmaz.
    by_id = {rule["id"]: rule for rule in RULES}
    source_facts = {by_id[rule_id]["conclusion"]["fact"] for rule_id in source_ids}
    combined = by_id[combined_id]
    assert {condition["field"] for condition in combined["conditions"]} == source_facts
    assert by_id[final_id]["conditions"] == [{
        "field": combined["conclusion"]["fact"], "operator": "==", "value": True,
    }]
    assert by_id[final_id]["conclusion"] == {
        "fact": "decision.review_level", "value": "priority_review",
    }


def test_terminal_candidates_allow_future_conflict_resolution():
    # Bu test mevcut inceleme düzeyi adaylarının çakışmasını korur;
    # bağımsız indicator.* sonuçları bu alan için aday değildir.
    terminal = [rule for rule in RULES if rule["conclusion"]["fact"] == "decision.review_level"]
    assert len(terminal) == 4
    assert {rule["conclusion"]["value"] for rule in terminal} == {
        "priority_review", "routine_review",
    }
    routine = next(rule for rule in terminal if rule["id"] == "R020")
    assert all(rule["priority"] > routine["priority"]
               for rule in terminal if rule["id"] != "R020")


def test_missing_measurements_remain_absent_at_catalog_boundary():
    # != işleminin yürütülmesi Rol 8'e aittir; burada girdi sözleşmesi sınanır.
    assert patient_to_facts(PatientData(age=40)) == {"age": 40}
    rule = deepcopy(RULES[8])
    rule["conditions"] = [{"field": "chest_pain", "operator": "!=", "value": False}]
    assert validate_rule(rule) is None


@pytest.mark.parametrize("operator", ["==", "!=", "<", "<=", ">", ">="])
def test_supported_numeric_operators(operator):
    rule = deepcopy(RULES[0])
    rule["conditions"][0]["operator"] = operator
    assert validate_rule(rule) is None
    assert operator in SUPPORTED_OPERATORS


@pytest.mark.parametrize("rule_id", ["R000", "R01", "r001", "R1000", " R001", "R００１"])
def test_invalid_id_format(rule_id):
    rule = deepcopy(RULES[0])
    rule["id"] = rule_id
    with pytest.raises(ValueError, match="id"):
        validate_rule(rule)


@pytest.mark.parametrize("field", ["id", "name", "explanation"])
@pytest.mark.parametrize("value, error", [(None, TypeError), (1, TypeError), (" ", ValueError)])
def test_required_text_fields(field, value, error):
    rule = deepcopy(RULES[0])
    rule[field] = value
    with pytest.raises(error, match=field):
        validate_rule(rule)


@pytest.mark.parametrize("value, error", [
    (0, ValueError), (-1, ValueError), (True, TypeError),
    (False, TypeError), (1.0, TypeError), ("10", TypeError), (None, TypeError),
])
def test_invalid_priorities(value, error):
    rule = deepcopy(RULES[0])
    rule["priority"] = value
    with pytest.raises(error, match="priority"):
        validate_rule(rule)


@pytest.mark.parametrize("value, error", [(None, TypeError), ({}, TypeError), ([], ValueError)])
def test_invalid_conditions_container(value, error):
    rule = deepcopy(RULES[0])
    rule["conditions"] = value
    with pytest.raises(error, match="conditions"):
        validate_rule(rule)


@pytest.mark.parametrize("condition, error", [
    (None, TypeError),
    ({"field": "age", "operator": ">="}, ValueError),
    ({"field": "age", "operator": ">=", "value": 65, "extra": 1}, ValueError),
    ({"field": [], "operator": "==", "value": 1}, TypeError),
    ({"field": "age", "operator": [], "value": 65}, TypeError),
    ({"field": "unknown", "operator": "==", "value": 1}, ValueError),
    ({"field": "lab_results.glucose", "operator": "==", "value": 1}, ValueError),
    ({"field": "decision.review_level", "operator": "==", "value": "priority_review"}, ValueError),
    ({"field": "age", "operator": "in", "value": 65}, ValueError),
    ({"field": "chest_pain", "operator": ">", "value": True}, ValueError),
    ({"field": "risk.fever", "operator": "<", "value": True}, ValueError),
    ({"field": "age", "operator": ">=", "value": True}, TypeError),
    ({"field": "age", "operator": ">=", "value": 65.0}, TypeError),
    ({"field": "temperature", "operator": ">=", "value": None}, TypeError),
    ({"field": "temperature", "operator": ">=", "value": float("nan")}, ValueError),
    ({"field": "lab.glucose", "operator": ">=", "value": float("inf")}, ValueError),
    ({"field": "lab.crp", "operator": ">=", "value": -float("inf")}, ValueError),
    ({"field": "risk.fever", "operator": "==", "value": 1}, TypeError),
    ({"field": "lab.troponin_positive", "operator": "==", "value": "positive"}, TypeError),
])
def test_invalid_conditions_are_rejected(condition, error):
    rule = deepcopy(RULES[0])
    rule["conditions"] = [condition]
    with pytest.raises(error):
        validate_rule(rule)


@pytest.mark.parametrize("conclusion, error", [
    (None, TypeError),
    (("risk.fever", True), TypeError),
    ({"fact": "risk.fever"}, ValueError),
    ({"fact": "risk.fever", "value": True, "extra": 1}, ValueError),
    ({"fact": [], "value": True}, TypeError),
    ({"fact": "age", "value": 80}, ValueError),
    ({"fact": "risk.unknown", "value": True}, ValueError),
    ({"fact": "risk.fever", "value": False}, ValueError),
    ({"fact": "risk.fever", "value": 1}, ValueError),
    ({"fact": "decision.review_level", "value": []}, TypeError),
    ({"fact": "decision.review_level", "value": "healthy"}, ValueError),
])
def test_invalid_conclusions_are_rejected(conclusion, error):
    rule = deepcopy(RULES[0])
    rule["conclusion"] = conclusion
    with pytest.raises(error):
        validate_rule(rule)


def test_rule_requires_exact_fields():
    rule = deepcopy(RULES[0])
    del rule["explanation"]
    with pytest.raises(ValueError):
        validate_rule(rule)
    rule = deepcopy(RULES[0])
    rule["unexpected"] = True
    with pytest.raises(ValueError):
        validate_rule(rule)


def test_rule_must_be_dictionary():
    with pytest.raises(TypeError):
        validate_rule([])


def test_catalog_rejects_duplicate_ids():
    with pytest.raises(ValueError, match="R001"):
        validate_knowledge_base([deepcopy(RULES[0]), deepcopy(RULES[0])])


@pytest.mark.parametrize("value, error", [(None, TypeError), ((), TypeError), ([], ValueError)])
def test_invalid_catalog_container(value, error):
    with pytest.raises(error):
        validate_knowledge_base(value)


def test_catalog_rejects_invalid_member():
    with pytest.raises(TypeError):
        validate_knowledge_base([deepcopy(RULES[0]), None])


def test_validation_and_get_rules_do_not_mutate_catalog():
    before = deepcopy(RULES)
    validate_knowledge_base(RULES)
    first = get_rules()
    second = get_rules()
    assert first == second == before
    first[0]["conditions"][0]["value"] = 99
    first[0]["conclusion"]["value"] = False
    assert second == before
    assert RULES == before

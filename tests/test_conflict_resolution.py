"""Çakışma çözümü testleri; aday koşulları veya çıkarım motoru çalıştırılmaz."""

from copy import deepcopy
from itertools import permutations

import pytest

from src.rules.conflict_resolution import resolve_conflicts, sort_rules
from src.rules.knowledge_base import get_rules


def _rules(*ids):
    catalog = {rule["id"]: rule for rule in get_rules()}
    return [catalog[rule_id] for rule_id in ids]


def test_sort_rules_uses_descending_priority():
    candidates = _rules("R001", "R018", "R020")
    assert [rule["id"] for rule in sort_rules(candidates)] == ["R018", "R001", "R020"]


def test_sort_rules_breaks_priority_ties_by_ascending_id():
    assert [rule["id"] for rule in sort_rules(_rules("R012", "R004", "R002"))] == [
        "R002", "R004", "R012",
    ]


def test_independent_risks_are_preserved():
    result = resolve_conflicts(_rules("R001", "R008", "R010"))
    assert result["facts"] == {
        "risk.low_glucose": True, "risk.severe_pain": True, "risk.advanced_age": True,
    }
    assert result["supporting_rules"] == {
        "risk.low_glucose": ["R010"], "risk.severe_pain": ["R008"],
        "risk.advanced_age": ["R001"],
    }
    assert all(rejected == [] for rejected in result["rejected"].values())


def test_same_intermediate_fact_retains_all_supporters():
    first, second = _rules("R002", "R004")
    second["conclusion"] = deepcopy(first["conclusion"])
    result = resolve_conflicts([second, first])
    assert result["facts"] == {"risk.fever": True}
    assert result["supporting_rules"] == {"risk.fever": ["R002", "R004"]}
    assert result["winners"]["risk.fever"]["id"] == "R002"
    assert result["rejected"] == {"risk.fever": []}


def test_real_r018_wins_against_r020():
    # Tam katalog kuralları aday olarak verilir; koşulları burada sınanmaz.
    result = resolve_conflicts(_rules("R020", "R018"))
    fact = "decision.review_level"
    assert result["facts"] == {fact: "priority_review"}
    assert result["supporting_rules"] == {fact: ["R018"]}
    assert result["winners"][fact]["id"] == "R018"
    assert [rule["id"] for rule in result["rejected"][fact]] == ["R020"]
    assert result["rejected"][fact][0]["conclusion"]["value"] == "routine_review"


def test_equal_priority_conflict_is_won_by_lower_id():
    priority, routine = _rules("R018", "R020")
    routine["priority"] = priority["priority"]
    result = resolve_conflicts([routine, priority])
    assert result["facts"]["decision.review_level"] == "priority_review"
    assert result["winners"]["decision.review_level"]["id"] == "R018"


def test_priority_takes_precedence_over_id():
    priority, routine = _rules("R018", "R020")
    routine["priority"] = priority["priority"] + 1
    result = resolve_conflicts([priority, routine])
    assert result["facts"]["decision.review_level"] == "routine_review"
    assert result["winners"]["decision.review_level"]["id"] == "R020"
    assert result["rejected"]["decision.review_level"][0]["id"] == "R018"


def test_r017_r018_r019_keep_all_supporting_ids():
    result = resolve_conflicts(_rules("R017", "R019", "R018"))
    fact = "decision.review_level"
    assert result["facts"] == {fact: "priority_review"}
    assert result["supporting_rules"][fact] == ["R018", "R019", "R017"]
    assert result["winners"][fact]["id"] == "R018"
    assert result["rejected"][fact] == []


def test_supporters_below_a_rejected_candidate_are_not_lost():
    candidates = _rules("R017", "R018", "R019", "R020")
    candidates[-1]["priority"] = 95
    result = resolve_conflicts(candidates)
    fact = "decision.review_level"
    assert result["supporting_rules"][fact] == ["R018", "R019", "R017"]
    assert [rule["id"] for rule in result["rejected"][fact]] == ["R020"]


def test_rejected_candidates_are_returned_in_priority_order():
    first, second, winner = _rules("R017", "R018", "R020")
    winner["priority"] = 110
    result = resolve_conflicts([first, second, winner])
    assert result["supporting_rules"]["decision.review_level"] == ["R020"]
    assert [rule["id"] for rule in result["rejected"]["decision.review_level"]] == [
        "R018", "R017",
    ]


def test_final_selection_does_not_remove_independent_risks():
    result = resolve_conflicts(_rules("R020", "R001", "R018", "R008"))
    assert result["facts"] == {
        "decision.review_level": "priority_review",
        "risk.severe_pain": True,
        "risk.advanced_age": True,
    }
    assert result["supporting_rules"]["risk.advanced_age"] == ["R001"]


def test_empty_candidates_are_safe():
    assert sort_rules([]) == []
    assert resolve_conflicts([]) == {
        "facts": {}, "supporting_rules": {}, "winners": {}, "rejected": {},
    }


@pytest.mark.parametrize("rule_id", ["R001", "R018", "R020"])
def test_single_candidate(rule_id):
    rule = _rules(rule_id)[0]
    fact = rule["conclusion"]["fact"]
    result = resolve_conflicts([rule])
    assert result["facts"] == {fact: rule["conclusion"]["value"]}
    assert result["supporting_rules"] == {fact: [rule_id]}
    assert result["winners"][fact] == rule
    assert result["rejected"] == {fact: []}


def test_inputs_are_unchanged_and_sort_result_is_a_deep_copy():
    candidates = _rules("R020", "R018", "R001")
    before = deepcopy(candidates)
    sorted_rules = sort_rules(candidates)
    resolve_conflicts(candidates)
    assert candidates == before
    sorted_rules[0]["conditions"][0]["value"] = False
    sorted_rules[0]["conclusion"]["value"] = "routine_review"
    assert candidates == before


def test_winner_and_rejected_records_are_independent_of_input():
    candidates = _rules("R018", "R020")
    before = deepcopy(candidates)
    result = resolve_conflicts(candidates)
    fact = "decision.review_level"
    assert result["winners"][fact]["explanation"] == candidates[0]["explanation"]
    assert result["rejected"][fact][0]["explanation"] == candidates[1]["explanation"]
    result["winners"][fact]["conditions"][0]["value"] = False
    result["rejected"][fact][0]["conclusion"]["value"] = "priority_review"
    result["supporting_rules"][fact].append("R999")
    assert candidates == before


def test_input_order_does_not_change_results():
    candidates = _rules("R017", "R018", "R019", "R020", "R002")
    expected = resolve_conflicts(candidates)
    for order in permutations(candidates):
        result = resolve_conflicts(list(order))
        assert result == expected
        assert list(result["facts"]) == list(expected["facts"])
        assert list(result["winners"]) == list(expected["winners"])


def test_results_are_not_shared_between_calls():
    first = resolve_conflicts([])
    first["facts"]["risk.fever"] = True
    assert resolve_conflicts([])["facts"] == {}


@pytest.mark.parametrize("function", [sort_rules, resolve_conflicts])
@pytest.mark.parametrize("value", [None, {}, (), "R018"])
def test_non_list_input_is_rejected(function, value):
    with pytest.raises(TypeError):
        function(value)


@pytest.mark.parametrize("function", [sort_rules, resolve_conflicts])
def test_duplicate_candidate_ids_are_rejected(function):
    candidate = _rules("R018")[0]
    with pytest.raises(ValueError, match="R018"):
        function([candidate, deepcopy(candidate)])


@pytest.mark.parametrize("function", [sort_rules, resolve_conflicts])
def test_invalid_candidate_is_rejected_without_mutation(function):
    candidates = _rules("R018")
    candidates[0]["priority"] = True
    before = deepcopy(candidates)
    with pytest.raises(TypeError, match="priority"):
        function(candidates)
    assert candidates == before

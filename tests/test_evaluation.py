from copy import deepcopy

from src.adversarial.evaluation import evaluate


def make_state(allocated_emergency, allocated_planned):
    return {
        "remaining_beds": 0,
        "emergency_patients": [],
        "planned_patients": [],
        "allocated_emergency": allocated_emergency,
        "allocated_planned": allocated_planned,
        "current_player": "MAX",
    }


def test_empty_allocations_return_zero():
    assert evaluate(make_state([], [])) == 0


def test_only_max_allocations_give_positive_value():
    state = make_state(
        [{"id": "A1", "score": 90, "beds": 2}, {"id": "A2", "score": 75, "beds": 1}],
        [],
    )
    assert evaluate(state) == 165


def test_min_advantage_gives_negative_value():
    state = make_state(
        [{"id": "A3", "score": 60, "beds": 1}],
        [{"id": "P1", "score": 85, "beds": 2}],
    )
    assert evaluate(state) == -25


def test_example_game_result():
    # MAX: 90 + 75, MIN: 85
    state = make_state(
        [{"id": "A1", "score": 90, "beds": 2}, {"id": "A2", "score": 75, "beds": 1}],
        [{"id": "P1", "score": 85, "beds": 2}],
    )
    assert evaluate(state) == 80


def test_state_is_not_modified():
    state = make_state(
        [{"id": "A1", "score": 90, "beds": 2}],
        [{"id": "P2", "score": 70, "beds": 1}],
    )
    before = deepcopy(state)
    evaluate(state)
    assert state == before
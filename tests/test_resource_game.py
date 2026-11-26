"""Ortak kaynak paylaşım oyunu testleri (Rol 5)."""

from copy import deepcopy

import pytest

from src.adversarial.resource_game import (
    apply_move,
    create_initial_state,
    get_legal_moves,
    is_terminal,
)


def test_initial_state_has_expected_structure():
    state = create_initial_state()

    assert state["remaining_beds"] == 4
    assert [p["id"] for p in state["emergency_patients"]] == ["A1", "A2", "A3"]
    assert [p["id"] for p in state["planned_patients"]] == ["P1", "P2", "P3"]
    assert state["allocated_emergency"] == []
    assert state["allocated_planned"] == []
    assert state["current_player"] == "MAX"


def test_initial_legal_moves_are_sorted_for_max():
    assert get_legal_moves(create_initial_state()) == ["A1", "A2", "A3"]


def test_apply_move_allocates_patient_and_does_not_mutate_input():
    state = create_initial_state()
    original = deepcopy(state)

    next_state = apply_move(state, "A1")

    assert state == original
    assert next_state["remaining_beds"] == 2
    assert [p["id"] for p in next_state["emergency_patients"]] == ["A2", "A3"]
    assert [p["id"] for p in next_state["allocated_emergency"]] == ["A1"]
    assert next_state["current_player"] == "MIN"


def test_two_bed_patient_is_not_legal_when_one_bed_remains():
    state = create_initial_state()
    state["remaining_beds"] = 1

    assert get_legal_moves(state) == ["A2", "A3"]


def test_invalid_moves_raise_value_error():
    state = create_initial_state()

    with pytest.raises(ValueError):
        apply_move(state, "P1")  # Rakibin hastası.

    after_a1 = apply_move(state, "A1")
    with pytest.raises(ValueError):
        apply_move(after_a1, "A1")  # Daha önce tahsis edildi.

    one_bed_left = deepcopy(state)
    one_bed_left["remaining_beds"] = 1
    with pytest.raises(ValueError):
        apply_move(one_bed_left, "A1")  # İki yatak gerektiriyor.


def test_pass_is_the_only_move_when_current_player_cannot_move():
    state = {
        "remaining_beds": 1,
        "emergency_patients": [{"id": "A1", "score": 90, "beds": 2}],
        "planned_patients": [{"id": "P1", "score": 80, "beds": 1}],
        "allocated_emergency": [],
        "allocated_planned": [],
        "current_player": "MAX",
    }

    assert get_legal_moves(state) == ["PAS"]
    passed_state = apply_move(state, "PAS")
    assert passed_state["current_player"] == "MIN"
    assert passed_state["remaining_beds"] == 1
    assert state["current_player"] == "MAX"


def test_terminal_when_neither_player_can_select_a_patient():
    state = {
        "remaining_beds": 1,
        "emergency_patients": [{"id": "A1", "score": 90, "beds": 2}],
        "planned_patients": [{"id": "P1", "score": 80, "beds": 2}],
        "allocated_emergency": [],
        "allocated_planned": [],
        "current_player": "MAX",
    }

    assert is_terminal(state) is True
    assert get_legal_moves(state) == []


def test_not_terminal_if_only_opponent_can_move():
    state = {
        "remaining_beds": 1,
        "emergency_patients": [{"id": "A1", "score": 90, "beds": 2}],
        "planned_patients": [{"id": "P1", "score": 80, "beds": 1}],
        "allocated_emergency": [],
        "allocated_planned": [],
        "current_player": "MAX",
    }

    assert is_terminal(state) is False

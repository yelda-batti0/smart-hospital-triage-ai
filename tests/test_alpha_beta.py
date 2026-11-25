"""Alfa-Beta budama testleri (Rol 6)."""

from copy import deepcopy

import pytest

from src.adversarial.alpha_beta import alpha_beta_search
from src.adversarial.minimax import minimax_search
from src.adversarial.resource_game import create_initial_state


def use_fake_tree(monkeypatch, tree):
    monkeypatch.setattr("src.adversarial.alpha_beta.get_legal_moves", lambda state: state.get("moves", []))
    monkeypatch.setattr("src.adversarial.alpha_beta.apply_move", lambda state, move: tree[move])
    monkeypatch.setattr("src.adversarial.alpha_beta.is_terminal", lambda state: "value" in state)
    monkeypatch.setattr("src.adversarial.alpha_beta.evaluate", lambda state: state["value"])


def test_depth_zero_returns_current_evaluation(monkeypatch):
    monkeypatch.setattr("src.adversarial.alpha_beta.evaluate", lambda state: 17)
    result = alpha_beta_search({"current_player": "MAX"}, 0)

    assert result["algorithm"] == "Alpha-Beta"
    assert result["best_move"] is None
    assert result["value"] == 17
    assert result["visited_nodes"] == 1
    assert result["cutoffs"] == 0


def test_prunes_last_leaf_in_textbook_tree(monkeypatch):
    # X=[4, 8], Y=[6, 7], Z=[1, 10]: Z'de 1 görülünce 10 budanır.
    tree = {
        "root": {"current_player": "MAX", "moves": ["X", "Y", "Z"]},
        "X": {"current_player": "MIN", "moves": ["x1", "x2"]},
        "Y": {"current_player": "MIN", "moves": ["y1", "y2"]},
        "Z": {"current_player": "MIN", "moves": ["z1", "z2"]},
        "x1": {"value": 4}, "x2": {"value": 8},
        "y1": {"value": 6}, "y2": {"value": 7},
        "z1": {"value": 1}, "z2": {"value": 10},
    }
    use_fake_tree(monkeypatch, tree)

    result = alpha_beta_search(tree["root"], 2)

    assert result["best_move"] == "Y"
    assert result["value"] == 6
    assert result["visited_nodes"] == 9
    assert result["cutoffs"] == 1


@pytest.mark.parametrize("depth", [0, 1, 2, 3, 4, 5])
def test_same_decision_as_minimax_with_fewer_or_equal_nodes(depth):
    state = create_initial_state()

    minimax_result = minimax_search(state, depth)
    alpha_beta_result = alpha_beta_search(state, depth)

    assert alpha_beta_result["best_move"] == minimax_result["best_move"]
    assert alpha_beta_result["value"] == minimax_result["value"]
    assert alpha_beta_result["visited_nodes"] <= minimax_result["visited_nodes"]


def test_full_tree_node_counts():
    result = alpha_beta_search(create_initial_state(), 4)

    assert result["best_move"] == "A2"
    assert result["value"] == 50
    assert result["visited_nodes"] == 17
    assert result["cutoffs"] == 5


def test_input_state_is_not_modified():
    state = create_initial_state()
    before = deepcopy(state)

    alpha_beta_search(state, 4)

    assert state == before


@pytest.mark.parametrize("depth", [True, 1.5, "2", None])
def test_invalid_depth_type_raises_type_error(depth):
    with pytest.raises(TypeError):
        alpha_beta_search({}, depth)


def test_negative_depth_raises_value_error():
    with pytest.raises(ValueError):
        alpha_beta_search({}, -1)
"""Minimax algoritması testleri (Rol 5)."""

import pytest

from src.adversarial.minimax import minimax_search


def test_depth_zero_returns_current_evaluation(monkeypatch):
    monkeypatch.setattr("src.adversarial.minimax.evaluate", lambda state: 17)
    result = minimax_search({"current_player": "MAX"}, 0)

    assert result["algorithm"] == "Minimax"
    assert result["best_move"] is None
    assert result["value"] == 17
    assert result["visited_nodes"] == 1
    assert result["depth_limit"] == 0


def test_minimax_chooses_best_move_and_counts_nodes(monkeypatch):
    # MAX kökte A1/A2 arasında seçim yapar; MIN her dalda en düşük yaprak değerini seçer.
    tree = {
        "root": {"current_player": "MAX", "moves": ["A1", "A2"]},
        "A1": {"current_player": "MIN", "moves": ["x", "y"]},
        "A2": {"current_player": "MIN", "moves": ["z", "w"]},
        "x": {"value": 4},
        "y": {"value": 7},
        "z": {"value": 6},
        "w": {"value": 2},
    }

    def fake_legal_moves(state):
        return state.get("moves", [])

    def fake_apply_move(state, move):
        return tree[move]

    def fake_is_terminal(state):
        return "value" in state

    def fake_evaluate(state):
        return state["value"]

    monkeypatch.setattr("src.adversarial.minimax.get_legal_moves", fake_legal_moves)
    monkeypatch.setattr("src.adversarial.minimax.apply_move", fake_apply_move)
    monkeypatch.setattr("src.adversarial.minimax.is_terminal", fake_is_terminal)
    monkeypatch.setattr("src.adversarial.minimax.evaluate", fake_evaluate)

    result = minimax_search(tree["root"], 2)

    assert result["best_move"] == "A1"
    assert result["value"] == 4
    assert result["visited_nodes"] == 7


def test_equal_values_keep_first_legal_move(monkeypatch):
    root = {"current_player": "MAX", "moves": ["A1", "A2"]}
    children = {"A1": {"value": 5}, "A2": {"value": 5}}

    monkeypatch.setattr("src.adversarial.minimax.get_legal_moves", lambda state: state["moves"])
    monkeypatch.setattr("src.adversarial.minimax.apply_move", lambda state, move: children[move])
    monkeypatch.setattr("src.adversarial.minimax.is_terminal", lambda state: "value" in state)
    monkeypatch.setattr("src.adversarial.minimax.evaluate", lambda state: state["value"])

    assert minimax_search(root, 1)["best_move"] == "A1"


@pytest.mark.parametrize("depth", [True, 1.5, "2", None])
def test_invalid_depth_type_raises_type_error(depth):
    with pytest.raises(TypeError):
        minimax_search({}, depth)


def test_negative_depth_raises_value_error():
    with pytest.raises(ValueError):
        minimax_search({}, -1)

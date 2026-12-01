"""Minimax ve Alfa-Beta karşılaştırma testleri (Rol 6)."""

from src.adversarial.comparison import compare_algorithms
from src.adversarial.resource_game import create_initial_state
from src.adversarial.comparison import compare_algorithms, run_scenarios

def test_full_tree_comparison():
    result = compare_algorithms(create_initial_state(), 4)

    assert result["same_decision"] is True
    assert result["minimax"]["visited_nodes"] == 31
    assert result["alpha_beta"]["visited_nodes"] == 17
    assert result["pruned_nodes"] == 14
    assert result["cutoffs"] == 5
    assert result["savings_percent"] == 45.16


def test_depth_one_has_no_pruning():
    result = compare_algorithms(create_initial_state(), 1)

    assert result["same_decision"] is True
    assert result["pruned_nodes"] == 0
    assert result["savings_percent"] == 0.0

def test_all_scenarios_keep_same_decision():
    rows = run_scenarios()

    assert len(rows) == 9
    assert all(row["same_decision"] for row in rows)

    largest_full_tree = rows[-1]
    assert largest_full_tree["minimax"]["visited_nodes"] == 4395
    assert largest_full_tree["alpha_beta"]["visited_nodes"] == 404
    assert largest_full_tree["savings_percent"] == 90.81
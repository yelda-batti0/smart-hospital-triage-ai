"""Minimax ve Alfa-Beta karşılaştırması (Rol 6).

İki algoritma aynı başlangıç durumu ve aynı derinlik sınırıyla çalıştırılır.
Budanan düğüm sayısı = Minimax ziyaret sayısı - Alfa-Beta ziyaret sayısı.
"""

from src.adversarial.alpha_beta import alpha_beta_search
from src.adversarial.minimax import minimax_search


def compare_algorithms(state, depth_limit):
    minimax_result = minimax_search(state, depth_limit)
    alpha_beta_result = alpha_beta_search(state, depth_limit)

    minimax_nodes = minimax_result["visited_nodes"]
    pruned_nodes = minimax_nodes - alpha_beta_result["visited_nodes"]
    savings_percent = 100 * pruned_nodes / minimax_nodes

    same_decision = (
        minimax_result["best_move"] == alpha_beta_result["best_move"]
        and minimax_result["value"] == alpha_beta_result["value"]
    )

    return {
        "depth_limit": depth_limit,
        "minimax": minimax_result,
        "alpha_beta": alpha_beta_result,
        "same_decision": same_decision,
        "pruned_nodes": pruned_nodes,
        "cutoffs": alpha_beta_result["cutoffs"],
        "savings_percent": round(savings_percent, 2),
    }
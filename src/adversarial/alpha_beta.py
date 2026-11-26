"""Alfa-Beta budamalı rekabetçi arama (Rol 6).

Minimax ile aynı oyun modelini (resource_game) ve aynı statik değerlendirme
fonksiyonunu (evaluation.evaluate) kullanır. Hamleler get_legal_moves sırasıyla
denenir; eşit değerde ilk bulunan hamle korunur.
"""

from math import inf
from time import perf_counter

from src.adversarial.evaluation import evaluate
from src.adversarial.resource_game import apply_move, get_legal_moves, is_terminal


def alpha_beta_search(state, depth_limit):
    if isinstance(depth_limit, bool) or not isinstance(depth_limit, int):
        raise TypeError("depth_limit tamsayı olmalıdır.")
    if depth_limit < 0:
        raise ValueError("depth_limit negatif olamaz.")

    stats = {"visited_nodes": 0, "cutoffs": 0}

    start_time = perf_counter()
    value, best_move = _alpha_beta(state, depth_limit, -inf, inf, stats)
    execution_time = perf_counter() - start_time

    return {
        "algorithm": "Alpha-Beta",
        "best_move": best_move,
        "value": value,
        "visited_nodes": stats["visited_nodes"],
        "cutoffs": stats["cutoffs"],
        "execution_time": execution_time,
        "depth_limit": depth_limit,
    }


def _alpha_beta(state, depth, alpha, beta, stats):
    stats["visited_nodes"] += 1

    if depth == 0 or is_terminal(state):
        return evaluate(state), None

    best_move = None

    if state["current_player"] == "MAX":
        best_value = -inf
        for move in get_legal_moves(state):
            child = apply_move(state, move)
            value, _ = _alpha_beta(child, depth - 1, alpha, beta, stats)

            if value > best_value:
                best_value = value
                best_move = move

            alpha = max(alpha, best_value)
            if alpha >= beta:
                stats["cutoffs"] += 1
                break
    else:
        best_value = inf
        for move in get_legal_moves(state):
            child = apply_move(state, move)
            value, _ = _alpha_beta(child, depth - 1, alpha, beta, stats)

            if value < best_value:
                best_value = value
                best_move = move

            beta = min(beta, best_value)
            if alpha >= beta:
                stats["cutoffs"] += 1
                break

    return best_value, best_move
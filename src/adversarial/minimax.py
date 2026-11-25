"""İki oyunculu kaynak paylaşım oyunu için Minimax araması (Rol 5)."""

from math import inf
from time import perf_counter

from src.adversarial.evaluation import evaluate
from src.adversarial.resource_game import apply_move, get_legal_moves, is_terminal


def minimax_search(state: dict, depth_limit: int) -> dict:
    """Belirtilen derinlikte Minimax araması yapıp sonucu sözlük olarak döndürür."""
    if isinstance(depth_limit, bool) or not isinstance(depth_limit, int):
        raise TypeError("depth_limit tamsayı olmalıdır.")
    if depth_limit < 0:
        raise ValueError("depth_limit negatif olamaz.")

    stats = {"visited_nodes": 0}
    start_time = perf_counter()
    value, best_move = _minimax(state, depth_limit, stats)
    execution_time = perf_counter() - start_time

    return {
        "algorithm": "Minimax",
        "best_move": best_move,
        "value": value,
        "visited_nodes": stats["visited_nodes"],
        "execution_time": execution_time,
        "depth_limit": depth_limit,
    }


def _minimax(state: dict, depth: int, stats: dict) -> tuple[int, str | None]:
    """Bir düğümü değerlendirir; her çağrı ziyaretçi sayacına dahildir."""
    stats["visited_nodes"] += 1

    if depth == 0 or is_terminal(state):
        return evaluate(state), None

    legal_moves = get_legal_moves(state)
    if state["current_player"] == "MAX":
        best_value = -inf
        best_move = None
        for move in legal_moves:
            child_state = apply_move(state, move)
            value, _ = _minimax(child_state, depth - 1, stats)
            if value > best_value:
                best_value = value
                best_move = move
    else:
        best_value = inf
        best_move = None
        for move in legal_moves:
            child_state = apply_move(state, move)
            value, _ = _minimax(child_state, depth - 1, stats)
            if value < best_value:
                best_value = value
                best_move = move

    return best_value, best_move

"""Minimax ve Alfa-Beta karşılaştırması (Rol 6).

İki algoritma aynı başlangıç durumu ve aynı derinlik sınırıyla çalıştırılır.
Budanan düğüm sayısı = Minimax ziyaret sayısı - Alfa-Beta ziyaret sayısı.
"""

from src.adversarial.alpha_beta import alpha_beta_search
from src.adversarial.minimax import minimax_search
from src.adversarial.resource_game import create_initial_state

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


def _build_state(remaining_beds, emergency, planned):
    return {
        "remaining_beds": remaining_beds,
        "emergency_patients": [
            {"id": f"A{index}", "score": score, "beds": beds}
            for index, (score, beds) in enumerate(emergency, start=1)
        ],
        "planned_patients": [
            {"id": f"P{index}", "score": score, "beds": beds}
            for index, (score, beds) in enumerate(planned, start=1)
        ],
        "allocated_emergency": [],
        "allocated_planned": [],
        "current_player": "MAX",
    }


def get_scenarios():
    # Hastalar (puan, yatak ihtiyacı) olarak verilir; puanlar örnek oyun verisidir.
    return {
        "Örnek (4 yatak, 3+3 hasta)": create_initial_state(),
        "Orta (6 yatak, 4+4 hasta)": _build_state(
            6,
            [(90, 2), (80, 1), (70, 1), (55, 1)],
            [(85, 2), (75, 1), (65, 1), (50, 1)],
        ),
        "Büyük (8 yatak, 5+5 hasta)": _build_state(
            8,
            [(95, 2), (85, 1), (75, 2), (65, 1), (50, 1)],
            [(90, 2), (80, 1), (70, 1), (60, 2), (45, 1)],
        ),
    }


def run_scenarios(depth_limits=(2, 4, 20)):
    # 20, bu senaryolardaki en uzun oyundan büyük olduğu için tam ağacı kapsar.
    rows = []
    for name, state in get_scenarios().items():
        for depth_limit in depth_limits:
            result = compare_algorithms(state, depth_limit)
            result["scenario"] = name
            rows.append(result)
    return rows


def print_comparison_table(rows):
    header = (
        f"{'Senaryo':28} {'Derinlik':>8} {'Hamle':>6} {'Değer':>6} "
        f"{'Minimax':>8} {'Alfa-Beta':>9} {'Budanan':>8} {'Kesme':>6} "
        f"{'Tasarruf':>9} {'Aynı':>5}"
    )
    print(header)
    print("-" * len(header))
    for row in rows:
        minimax_result = row["minimax"]
        alpha_beta_result = row["alpha_beta"]
        print(
            f"{row['scenario']:28} {row['depth_limit']:>8} "
            f"{str(minimax_result['best_move']):>6} {minimax_result['value']:>6} "
            f"{minimax_result['visited_nodes']:>8} {alpha_beta_result['visited_nodes']:>9} "
            f"{row['pruned_nodes']:>8} {row['cutoffs']:>6} "
            f"{'%' + str(row['savings_percent']):>9} {str(row['same_decision']):>5}"
        )


if __name__ == "__main__":
    print_comparison_table(run_scenarios())
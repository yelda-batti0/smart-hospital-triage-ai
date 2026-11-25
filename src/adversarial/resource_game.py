"""Minimax ve Alfa-Beta için ortak kaynak paylaşım oyunu (Rol 5)."""

from copy import deepcopy


MAX_PLAYER = "MAX"
MIN_PLAYER = "MIN"
PASS_MOVE = "PAS"


def create_initial_state() -> dict:
    """Örnek kaynak paylaşım oyununun başlangıç durumunu döndürür."""
    return {
        "remaining_beds": 4,
        "emergency_patients": [
            {"id": "A1", "score": 90, "beds": 2},
            {"id": "A2", "score": 75, "beds": 1},
            {"id": "A3", "score": 60, "beds": 1},
        ],
        "planned_patients": [
            {"id": "P1", "score": 85, "beds": 2},
            {"id": "P2", "score": 70, "beds": 1},
            {"id": "P3", "score": 50, "beds": 1},
        ],
        "allocated_emergency": [],
        "allocated_planned": [],
        "current_player": MAX_PLAYER,
    }


def _player_can_move(state: dict, player: str) -> bool:
    """Oyuncunun kalan yatakla seçebileceği en az bir hastası var mı?"""
    patient_key = (
        "emergency_patients" if player == MAX_PLAYER else "planned_patients"
    )
    remaining_beds = state["remaining_beds"]
    return any(
        patient["beds"] <= remaining_beds
        for patient in state[patient_key]
    )


def get_legal_moves(state: dict) -> list[str]:
    """Sıradaki oyuncunun yasal hasta ID'lerini veya gerekiyorsa PAS'ı döndürür."""
    current_player = state["current_player"]
    if current_player not in (MAX_PLAYER, MIN_PLAYER):
        raise ValueError("current_player 'MAX' veya 'MIN' olmalıdır.")

    patient_key = (
        "emergency_patients"
        if current_player == MAX_PLAYER
        else "planned_patients"
    )
    remaining_beds = state["remaining_beds"]
    legal_patient_ids = sorted(
        patient["id"]
        for patient in state[patient_key]
        if patient["beds"] <= remaining_beds
    )

    if legal_patient_ids:
        return legal_patient_ids

    opponent = MIN_PLAYER if current_player == MAX_PLAYER else MAX_PLAYER
    if _player_can_move(state, opponent):
        return [PASS_MOVE]

    return []


def apply_move(state: dict, move: str) -> dict:
    """Hamleyi uygular ve giriş durumunu değiştirmeden yeni durum döndürür."""
    legal_moves = get_legal_moves(state)
    if move not in legal_moves:
        raise ValueError(f"Geçersiz hamle: {move!r}")

    new_state = deepcopy(state)
    current_player = state["current_player"]

    if move == PASS_MOVE:
        new_state["current_player"] = (
            MIN_PLAYER if current_player == MAX_PLAYER else MAX_PLAYER
        )
        return new_state

    if current_player == MAX_PLAYER:
        pending_key = "emergency_patients"
        allocated_key = "allocated_emergency"
        next_player = MIN_PLAYER
    else:
        pending_key = "planned_patients"
        allocated_key = "allocated_planned"
        next_player = MAX_PLAYER

    selected_patient = next(
        patient
        for patient in new_state[pending_key]
        if patient["id"] == move
    )
    new_state[pending_key].remove(selected_patient)
    new_state[allocated_key].append(selected_patient)
    new_state["remaining_beds"] -= selected_patient["beds"]
    new_state["current_player"] = next_player

    return new_state


def is_terminal(state: dict) -> bool:
    """True ise hiçbir oyuncunun seçebileceği hastası kalmamıştır."""
    return not (
        _player_can_move(state, MAX_PLAYER)
        or _player_can_move(state, MIN_PLAYER)
    )

"""Kaynak paylaşım oyunu için statik değerlendirme fonksiyonu (Rol 6).

Minimax (Rol 5) ve Alfa-Beta (Rol 6) aynı fonksiyonu kullanır.

E(s) = MAX'ın tahsis ettiği hastaların puan toplamı
       - MIN'in tahsis ettiği hastaların puan toplamı

Pozitif değer MAX (acil taraf), negatif değer MIN (planlı taraf) lehinedir.
Puanlar örnek oyun verisidir; tıbbi karar ölçütü değildir.
"""


def _total_score(patients):
    total = 0
    for patient in patients:
        total += patient["score"]
    return total


def evaluate(state):
    max_total = _total_score(state["allocated_emergency"])
    min_total = _total_score(state["allocated_planned"])
    return max_total - min_total
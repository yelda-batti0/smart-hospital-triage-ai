"""Rol 9 — Mamdani Min-Max Çıkarım ve Centroid Durulaştırma Motoru.

Hiçbir harici sayısal/bulanık mantık kütüphanesi kullanılmadan saf Python
ile gerçeklenmiştir. Eksik (None) girdiler sıfır veya normal sayılmaz.
"""

from src.fuzzy.membership import OUTPUT_VARIABLE, evaluate_term
from src.fuzzy.rules import get_fuzzy_rules


def evaluate_rule_strength(
    rule: dict,
    memberships: dict[str, dict[str, float] | None],
) -> float:
    """Tek bir bulanık kuralın ateşleme derecesini (firing strength) hesaplar.

    - AND kurallarında: Koşullardaki herhangi bir değişken eksik (None) ise
      kural sağlanamaz ve 0.0 döner. Aksi halde üyeliklerin minimumu alınır.
    - OR kurallarında: Bilinen (None olmayan) koşulların maksimumu alınır;
      tüm değişkenler eksikse 0.0 döner.
    """
    operator = rule["operator"]
    conditions = rule["conditions"]

    if operator == "AND":
        degrees: list[float] = []
        for var_name, term_name in conditions:
            var_membership = memberships.get(var_name)
            if var_membership is None:
                return 0.0
            degrees.append(var_membership[term_name])
        return min(degrees) if degrees else 0.0

    if operator == "OR":
        known_degrees: list[float] = []
        for var_name, term_name in conditions:
            var_membership = memberships.get(var_name)
            if var_membership is not None:
                known_degrees.append(var_membership[term_name])
        return max(known_degrees) if known_degrees else 0.0

    raise ValueError(f"Desteklenmeyen kural işleci: {operator}")


def mamdani_inference(
    memberships: dict[str, dict[str, float] | None],
    rules: list[dict] | None = None,
) -> tuple[dict[str, float], list[dict]]:
    """Tüm kuralları Mamdani min-max yöntemiyle işletir.

    Dönüş:
        aggregated_heights: Çıkış dilsel terimlerinin kırpma yükseklikleri
        fired_rules: Ateşleme gücü > 0 olan kuralların iz listesi
    """
    active_rules = get_fuzzy_rules() if rules is None else rules

    aggregated_heights: dict[str, float] = {
        term_name: 0.0 for term_name in OUTPUT_VARIABLE["terms"]
    }
    fired_rules: list[dict] = []

    for rule in active_rules:
        strength = evaluate_rule_strength(rule, memberships)
        if strength > 0.0:
            consequent = rule["consequent"]
            # Aynı çıkış kümesini hedefleyen kurallar max operatörüyle birleştirilir
            if strength > aggregated_heights[consequent]:
                aggregated_heights[consequent] = strength

            fired_rules.append(
                {
                    "id": rule["id"],
                    "description": rule["description"],
                    "strength": round(strength, 4),
                    "consequent": consequent,
                }
            )

    return aggregated_heights, fired_rules


def centroid_defuzzification(
    aggregated_heights: dict[str, float],
    step: float = 0.5,
) -> float | None:
    """Birleştirilmiş bulanık çıkış kümesinin Ağırlık Merkezini (Centroid) hesaplar.

    Formül: sum(x * mu_agg(x)) / sum(mu_agg(x))
    Hiçbir kural ateşlenmemişse (toplam alan 0 ise) None döner.
    """
    if step <= 0:
        raise ValueError("Örnekleme adımı (step) pozitif olmalıdır.")

    active_terms = {
        term: height
        for term, height in aggregated_heights.items()
        if height > 0.0
    }
    if not active_terms:
        return None

    x_min = OUTPUT_VARIABLE["min"]
    x_max = OUTPUT_VARIABLE["max"]
    output_terms = OUTPUT_VARIABLE["terms"]

    numerator = 0.0
    denominator = 0.0

    steps_count = int(round((x_max - x_min) / step))
    for i in range(steps_count + 1):
        x = x_min + i * step
        if x > x_max:
            x = x_max

        # Her çıkış terimi için kırpma (min) ve tüm terimler arasında birleştirme (max)
        mu_agg = 0.0
        for term_name, alpha in active_terms.items():
            raw_mu = evaluate_term(x, output_terms[term_name])
            clipped_mu = min(alpha, raw_mu)
            if clipped_mu > mu_agg:
                mu_agg = clipped_mu

        numerator += x * mu_agg
        denominator += mu_agg

    if denominator == 0.0:
        return None

    return numerator / denominator


def classify_urgency_score(score: float | None) -> str:
    """Sayısal aciliyet katsayısını (0-100) dilsel düzeye eşler."""
    if score is None:
        return "insufficient_data"
    if score < 30.0:
        return "low"
    if score < 58.0:
        return "moderate"
    if score < 82.0:
        return "high"
    return "critical"
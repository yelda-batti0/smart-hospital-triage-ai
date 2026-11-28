"""
Rol 8: çıkarım sürecinin açıklanması ve kural bağımlılıklarının izlenmesi.

Tetiklenen kurallar, kullanılan olgular, üretilen sonuçlar ve
çakışma çözümleme sonuçları adım adım açıklanır.
"""

def explain_inference(trace, final_result):
    """
    Çıkarım sürecini ve nihai kararın gerekçesini açıklar.
    """

    explanations = []

    explanations.append("=== ÇIKARIM SÜRECİ ===")

    # Ara olgu üretim adımlarını açıkla.
    if not trace:
        explanations.append("Herhangi bir ara kural çalıştırılmadı.")

    for record in trace:

        explanations.append(
            f"\nAdım {record['step']}: "
            f"{record['rule_id']} - {record['rule_name']}"
        )

        explanations.append("Kullanılan olgular:")

        for fact, value in record["used_facts"].items():
            explanations.append(f"  - {fact}: {value}")

        conclusion = record["conclusion"]

        explanations.append(
            f"Üretilen sonuç: "
            f"{conclusion['fact']} = {conclusion['value']}"
        )

        explanations.append(
            f"Gerekçe: {record['explanation']}"
        )

    # Nihai karar bilgilerini al.
    decision = final_result["decision"]

    explanations.append("\n=== NİHAİ KARAR ADAYLARI ===")

    for rule in final_result["candidates"]:

        explanations.append(
            f"{rule['id']} - {rule['name']}"
        )

        explanations.append(
            f"Önerilen sonuç: "
            f"{rule['conclusion']['fact']} = "
            f"{rule['conclusion']['value']}"
        )

        explanations.append(
            f"Öncelik: {rule['priority']}"
        )

    # Kazanan kararları açıkla.
    explanations.append("\n=== KAZANAN KARARLAR ===")

    if not decision["winners"]:
        explanations.append("Herhangi bir nihai karar üretilemedi.")

    for fact, rule in decision["winners"].items():

        explanations.append(
            f"Karar: {fact} = {decision['facts'][fact]}"
        )

        explanations.append(
            f"Seçilen kural: {rule['id']} - {rule['name']}"
        )

        explanations.append(
            f"Gerekçe: {rule['explanation']}"
        )

        explanations.append(
            f"Destekleyen kurallar: "
            f"{decision['supporting_rules'][fact]}"
        )

    # Elenen karar adaylarını açıkla.
    explanations.append("\n=== ELENEN KARAR ADAYLARI ===")

    rejected_found = False

    for fact, rules in decision["rejected"].items():

        # Bu karar alanında seçilen kazanan kuralı al.
        winner = decision["winners"].get(fact)

        for rule in rules:

            rejected_found = True

            explanations.append(
                f"\nElenen kural: {rule['id']} - {rule['name']}"
            )

            explanations.append(
                f"Önerdiği sonuç: {rule['conclusion']['value']}"
            )

            explanations.append(
                f"Önceliği: {rule['priority']}"
            )

            explanations.append(
                f"Seçilen sonuç: {decision['facts'][fact]}"
            )

            if winner:
                explanations.append(
                    f"Seçilen kural: {winner['id']} - {winner['name']}"
                )

                explanations.append(
                    f"Seçilen kuralın önceliği: {winner['priority']}"
                )

                if winner["priority"] > rule["priority"]:
                    explanations.append(
                        "Elendi çünkü seçilen kuralın önceliği daha yüksektir."
                    )

                elif winner["priority"] == rule["priority"]:
                    explanations.append(
                        "Öncelikler eşit olduğu için kural kimliği "
                        "alfabetik sıralamasında önce gelen seçilmiştir."
                    )

            explanations.append(
                f"Çakışan karar alanı: {fact}"
            )

    if not rejected_found:
        explanations.append("Elenen karar adayı bulunmuyor.")

    return "\n".join(explanations)


def explain_rule_dependencies(trace, final_trace=None):
    """
    Kuralların kullandığı olguların hangi önceki
    kurallar tarafından üretildiğini gösterir.
    """
    lines = ["=== KURAL BAĞIMLILIKLARI ==="]

    # Hangi olgunun hangi kurallar tarafından üretildiğini tutar.
    fact_sources = {}
    all_records = trace + (final_trace or [])

    for record in all_records:
        rule_id = record["rule_id"]

        lines.append(
            f"\n{rule_id} - {record['rule_name']}"
        )

        # Bu kuralın kullandığı olguları inceler.
        for fact in record["used_facts"]:
            producers = fact_sources.get(fact)

            if producers:
                source = ", ".join(producers)
                lines.append(f"  - {fact} <- {source}")
            else:
                lines.append(
                    f"  - {fact} <- başlangıç olgusu"
                )

        # Kuralın ürettiği olguyu kaydeder.
        conclusion_fact = record["conclusion"]["fact"]

        fact_sources.setdefault(
            conclusion_fact, []
        ).append(rule_id)

    return "\n".join(lines)

"""
Rol 8: hasta olguları üzerinden ileri zincirleme ve çıkarım motoru.

Başlangıç olguları hasta verilerinden elde edilir. Ara olgular,
IF-THEN kuralları değerlendirilerek çalışma belleğine eklenir.
Ara olgu zincirlemesi tamamlandıktan sonra nihai karar adayları
Rol 7'nin çakışma çözümleme modülüne gönderilir.
"""

from src.rules.knowledge_base import (
    get_rules,
    INTERMEDIATE_FACTS,
    FINAL_FACT_VALUES,
)

from src.rules.explanation import (
    explain_inference,
    explain_rule_dependencies
)

from src.rules.patient_model import PatientData, patient_to_facts

from src.rules.conflict_resolution import resolve_conflicts


def evaluate_condition(condition, facts):
    """
    Bir kural koşulunun sağlanıp sağlanmadığını kontrol eder.
    """

    field = condition["field"]
    operator = condition["operator"]
    expected_value = condition["value"]

    # Olgu mevcut değilse veya None ise koşul sağlanmaz.
    if field not in facts or facts[field] is None:
        return False

    actual_value = facts[field]

    if operator == "==":
        return actual_value == expected_value

    elif operator == "!=":
        return actual_value != expected_value

    elif operator == "<":
        return actual_value < expected_value

    elif operator == "<=":
        return actual_value <= expected_value

    elif operator == ">":
        return actual_value > expected_value

    elif operator == ">=":
        return actual_value >= expected_value

    return False


def evaluate_rule(rule, facts):
    """
    Bir kuralın bütün koşullarının sağlanıp sağlanmadığını kontrol eder.
    """

    for condition in rule["conditions"]:

        if not evaluate_condition(condition, facts):
            return False

    return True

def separate_rules(rules):
    """
    Kuralları ara olgu ve nihai karar kuralları olarak ayırır.
    """

    intermediate_rules = []
    final_rules = []

    for rule in rules:
        conclusion_fact = rule["conclusion"]["fact"]

        if conclusion_fact in INTERMEDIATE_FACTS:
            intermediate_rules.append(rule)

        elif conclusion_fact in FINAL_FACT_VALUES:
            final_rules.append(rule)

    return intermediate_rules, final_rules


def forward_chaining(initial_facts, intermediate_rules):
    """
    Başlangıç olgularından hareket ederek yeni ara olgular üretir.
    Yeni olgu üretilemediğinde zincirleme işlemini bitirir.
    """

    # Başlangıç olgularının bağımsız kopyasını oluştur.
    working_facts = initial_facts.copy()

    # Çalıştırılmış kuralları takip et.
    fired_rule_ids = set()

    # Çalıştırılan kuralların kayıtlarını tut.
    trace = []

    step = 0

    while True:

        new_fact_added = False

        for rule in intermediate_rules:

            rule_id = rule["id"]

            # Aynı kuralı tekrar çalıştırma.
            if rule_id in fired_rule_ids:
                continue

            # Kuralın bütün koşullarını değerlendir.
            if evaluate_rule(rule, working_facts):

                conclusion = rule["conclusion"]
                fact_name = conclusion["fact"]
                fact_value = conclusion["value"]

                # Kullanılan olguları ve değerlerini kaydet.
                used_facts = {
                    condition["field"]: working_facts[condition["field"]]
                    for condition in rule["conditions"]
                }

                # Mevcut olguyla çelişen sonuç üretme.
                if fact_name in working_facts:
                    if working_facts[fact_name] != fact_value:
                        raise ValueError(
                            f"Çelişen olgu: {fact_name}"
                        )
                else:
                    working_facts[fact_name] = fact_value
                    new_fact_added = True

                fired_rule_ids.add(rule_id)
                step += 1

                # Açıklama kaydını oluştur.
                trace.append({
                    "step": step,
                    "rule_id": rule["id"],
                    "rule_name": rule["name"],
                    "used_facts": used_facts,
                    "conclusion": {
                        "fact": fact_name,
                        "value": fact_value
                    },
                    "explanation": rule["explanation"]
                })

        # Yeni olgu üretilemiyorsa zincirleme biter.
        if not new_fact_added:
            break

    return {
        "facts": working_facts,
        "fired_rule_ids": fired_rule_ids,
        "trace": trace
    }


##Nihai karar kuralları, ara olgu zincirlemesi bittikten sonra çalıştırılmalı.


def evaluate_final_rules(facts, final_rules):
    """
    Ara olgular tamamlandıktan sonra nihai karar adaylarını bulur.
    Nihai kuralların kullandığı olguları da kaydeder.
    """

    candidates = []
    final_trace = []

    for rule in final_rules:

        if evaluate_rule(rule, facts):

            candidates.append(rule)

            # Nihai kuralın kullandığı olguları ve değerlerini kaydet.
            used_facts = {
                condition["field"]: facts[condition["field"]]
                for condition in rule["conditions"]
            }

            # Nihai karar kuralının açıklama kaydını oluştur.
            final_trace.append({
                "step": len(final_trace) + 1,
                "rule_id": rule["id"],
                "rule_name": rule["name"],
                "used_facts": used_facts,
                "conclusion": rule["conclusion"],
                "explanation": rule["explanation"]
            })

    # Nihai adaylar arasındaki çakışmayı çöz.
    decision_result = resolve_conflicts(candidates)

    return {
        "candidates": candidates,
        "decision": decision_result,
        "final_trace": final_trace
    }

def evaluate_rule_based_triage(patient: PatientData) -> dict:
    """
    Hasta verilerini alarak uçtan uca kural tabanlı çıkarım sürecini yürütür.

    Hasta verilerinden başlangıç olgularını oluşturur, ileri zincirleme
    uygular, nihai karar adaylarını değerlendirir ve açıklama üretir.
    """

    # 1. Hasta verilerinden başlangıç olgularını oluştur.
    initial_facts = patient_to_facts(patient)

    # 2. Bilgi tabanındaki kuralları al ve ayır.
    rules = get_rules()
    intermediate_rules, final_rules = separate_rules(rules)

    # 3. Ara olgular için ileri zincirleme uygula.
    inference_result = forward_chaining(
        initial_facts,
        intermediate_rules
    )

    facts = inference_result["facts"]
    trace = inference_result["trace"]

    # 4. Nihai karar kurallarını değerlendir.
    final_result = evaluate_final_rules(
        facts,
        final_rules
    )

    # 5. Çıkarım sürecini açıklama metnine dönüştür.
    explanation = explain_inference(
        trace,
        final_result
    )

    # 6. Kural bağımlılıklarını oluştur.
    dependencies = explain_rule_dependencies(
        trace,
        final_result["final_trace"]
    )

    # 7. Sonuçları bir arada döndür.
    return {
        "facts": facts,
        "final_result": final_result,
        "explanation": explanation,
        "dependencies": dependencies,
    }

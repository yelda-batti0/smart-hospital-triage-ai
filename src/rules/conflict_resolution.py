"""Rol 7: uygulanabilir kural adaylarının deterministik çakışma çözümü.

Koşulların sağlanıp sağlanmadığı burada kontrol edilmez. Nihai adaylar,
Rol 8 ara olgu zincirlemesini tamamladıktan sonra bu modüle verilmelidir.
"""

from copy import deepcopy

from src.rules.knowledge_base import validate_knowledge_base


def sort_rules(rules: list[dict]) -> list[dict]:
    """Kuralları (-priority, id) sırasında bağımsız kopyalarla döndürür.

    Boş liste kabul edilir. Diğer girdiler mevcut katalog sözleşmesiyle
    doğrulanır; tekrarlanan kimlikler dahil geçersiz kurallar reddedilir.
    Girdi listesi ve iç içe kural sözlükleri değiştirilmez.
    """
    if not isinstance(rules, list):
        raise TypeError("rules: list olmalıdır.")
    if rules:
        validate_knowledge_base(rules)
    return deepcopy(sorted(rules, key=lambda rule: (-rule["priority"], rule["id"])))


def resolve_conflicts(candidates: list[dict]) -> dict:
    """Koşulları sağlanmış adaylardan olguları ve seçim kayıtlarını üretir.

    Dönen sözlük:
        facts: Olgu adı -> seçilen değer.
        supporting_rules: Olgu adı -> seçilen değeri destekleyen tüm ID'ler.
        winners: Olgu adı -> seçilen değerin en öncelikli kuralının kopyası.
        rejected: Olgu adı -> farklı değer önerdiği için elenen kural kopyaları.

    Bütün listeler öncelik azalan, eşitlikte ID artan sıradadır. Aynı değeri
    destekleyen düşük öncelikli kurallar elenmez. Bağımsız ara riskler birlikte
    korunur. Bu fonksiyon hasta üzerinde çıkarım veya dinamik açıklama yapmaz.
    """
    result = {"facts": {}, "supporting_rules": {}, "winners": {}, "rejected": {}}

    for rule in sort_rules(candidates):
        fact = rule["conclusion"]["fact"]
        value = rule["conclusion"]["value"]

        if fact not in result["facts"]:
            result["facts"][fact] = value
            result["supporting_rules"][fact] = []
            result["winners"][fact] = rule
            result["rejected"][fact] = []

        if value == result["facts"][fact]:
            result["supporting_rules"][fact].append(rule["id"])
        else:
            result["rejected"][fact].append(rule)

    return result

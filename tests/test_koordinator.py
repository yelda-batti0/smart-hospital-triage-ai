"""Koordinatör ajanın testleri (Rol 1).

Koordinatör, kural tabanının kararını ve bulanık triyajın skorunu alıp
arama modülünün hedefini ve kaynak paylaşım oyununun hasta girdisini üretir.
Burada sınanan şey bu birleştirmenin doğruluğudur.
"""

import pytest

from src.adversarial.minimax import minimax_search
from src.adversarial.resource_game import (
    apply_move,
    create_initial_state,
    get_legal_moves,
    is_terminal,
)
from src.agent.koordinator import (
    HASTA_OYUNCU_KIMLIGI,
    hasta_oyun_temeli,
    ONCELIKLI_YATAK,
    RUTIN_YATAK,
    hasta_oyun_durumu,
    hasta_oyuncu_puani,
    hasta_yatak_ihtiyaci,
    hedef_birim_sec,
    koordinator_plani,
)
from src.fuzzy.controller import evaluate_fuzzy_triage
from src.rules.inference_engine import evaluate_rule_based_triage
from src.rules.patient_model import PatientData
from src.search import hospital_graph


def bulanik(seviye, skor=50.0):
    """Testlerde kullanılacak en küçük bulanık sonuç sözlüğü."""
    return {"urgency_level": seviye, "urgency_score": skor}


# --- hedef birim seçimi ---

def test_gogus_troponin_gostergesi_ameliyathaneye_yonlendirir():
    karar = {
        "decision.review_level": "priority_review",
        "indicator.chest_troponin_pattern": "present",
    }
    hedef, gerekce = hedef_birim_sec(karar, bulanik("high"))
    assert hedef == "AMELIYATHANE"
    assert "troponin" in gerekce.lower()


def test_kritik_aciliyet_yogun_bakima_yonlendirir():
    hedef, _ = hedef_birim_sec({"decision.review_level": "routine_review"}, bulanik("critical", 92.0))
    assert hedef == "YOGUN_BAKIM"


def test_oncelikli_inceleme_yogun_bakima_yonlendirir():
    hedef, _ = hedef_birim_sec({"decision.review_level": "priority_review"}, bulanik("moderate"))
    assert hedef == "YOGUN_BAKIM"


def test_rutin_inceleme_laboratuvara_yonlendirir():
    hedef, _ = hedef_birim_sec({"decision.review_level": "routine_review"}, bulanik("low", 12.0))
    assert hedef == "LAB"


def test_karar_uretilemezse_varsayilan_hedef_kullanilir():
    hedef, gerekce = hedef_birim_sec(None, None)
    assert hedef == "LAB"
    assert "varsayılan" in gerekce.lower()


def test_troponin_gostergesi_kritik_aciliyetten_once_gelir():
    """Kural sırası bilinçli: göğüs-troponin göstergesi aciliyet seviyesini geçer."""
    karar = {
        "decision.review_level": "priority_review",
        "indicator.chest_troponin_pattern": "present",
    }
    hedef, _ = hedef_birim_sec(karar, bulanik("critical", 95.0))
    assert hedef == "AMELIYATHANE"


@pytest.mark.parametrize("karar,seviye", [
    ({"decision.review_level": "priority_review"}, "critical"),
    ({"decision.review_level": "routine_review"}, "low"),
    ({"indicator.chest_troponin_pattern": "present"}, "high"),
    (None, None),
    ({}, "insufficient_data"),
])
def test_hedef_her_zaman_haritada_bulunan_bir_dugumdur(karar, seviye):
    hedef, _ = hedef_birim_sec(karar, bulanik(seviye) if seviye else None)
    assert hedef in hospital_graph.nodes
    assert hedef in hospital_graph.graph


# --- oyun puanı ve yatak ihtiyacı ---

def test_oyun_puani_bulanik_skordan_yuvarlanir():
    assert hasta_oyuncu_puani(bulanik("high", 76.4)) == 76
    assert hasta_oyuncu_puani(bulanik("high", 76.6)) == 77


def test_skor_yoksa_oyun_puani_uretilmez():
    assert hasta_oyuncu_puani({"urgency_level": "insufficient_data", "urgency_score": None}) is None
    assert hasta_oyuncu_puani(None) is None


def test_oncelikli_hasta_iki_yatak_ister():
    assert hasta_yatak_ihtiyaci({"decision.review_level": "priority_review"}) == ONCELIKLI_YATAK
    assert hasta_yatak_ihtiyaci({"decision.review_level": "routine_review"}) == RUTIN_YATAK
    assert hasta_yatak_ihtiyaci(None) == RUTIN_YATAK


# --- oyun durumu ---

def test_hasta_oyuna_acil_taraf_hastasi_olarak_eklenir():
    durum = hasta_oyun_durumu(
        {"decision.review_level": "priority_review"}, bulanik("critical", 88.0),
    )
    hastalar = {h["id"]: h for h in durum["emergency_patients"]}
    assert HASTA_OYUNCU_KIMLIGI in hastalar
    assert hastalar[HASTA_OYUNCU_KIMLIGI]["score"] == 88
    assert hastalar[HASTA_OYUNCU_KIMLIGI]["beds"] == ONCELIKLI_YATAK
    # Rakip acil hastalar da yerinde durmalı.
    assert {"A1", "A2"} <= set(hastalar)


def test_hasta_oyunda_yasal_hamle_olarak_gorunur():
    durum = hasta_oyun_durumu(None, bulanik("high", 70.0))
    assert HASTA_OYUNCU_KIMLIGI in get_legal_moves(durum)


def test_oyun_durumu_temel_durumu_bozmaz():
    temel = create_initial_state()
    onceki_sayi = len(temel["emergency_patients"])
    hasta_oyun_durumu(None, bulanik("high", 70.0), temel_durum=temel)
    assert len(temel["emergency_patients"]) == onceki_sayi
    assert all(h["id"] != HASTA_OYUNCU_KIMLIGI for h in temel["emergency_patients"])


def test_skor_yoksa_oyun_durumu_uretilemez():
    with pytest.raises(ValueError, match="aciliyet skoru"):
        hasta_oyun_durumu(None, {"urgency_level": "insufficient_data", "urgency_score": None})


# --- gerçek modüllerle uçtan uca ---

def test_gercek_hasta_uctan_uca_plana_donusur():
    """Yaş 70 + düşük tansiyon hastası: kural tabanı ve bulanık triyaj birlikte çalışır."""
    hasta = PatientData(
        age=70, temperature=37.0, heart_rate=80, systolic_bp=85,
        diastolic_bp=70, pain_level=2, chest_pain=False, lab_results={},
    )
    karar = evaluate_rule_based_triage(hasta)["final_result"]["decision"]["facts"]
    plan = koordinator_plani(karar, evaluate_fuzzy_triage(hasta))

    assert plan["baslangic"] == "ACIL"
    assert plan["hedef"] == "YOGUN_BAKIM"
    assert plan["karar"] == "priority_review"
    assert plan["yatak_ihtiyaci"] == ONCELIKLI_YATAK
    assert plan["gerekce"]


# --- hastanın oyunun sonucunu gerçekten değiştirmesi ---

def yatak_alanlar(durum):
    """Oyunu minimax ile sonuna kadar oynayıp acil tarafta yatak alanları döndürür."""
    while not is_terminal(durum):
        hamle = minimax_search(durum, 20)["best_move"]
        if hamle is None:
            break
        durum = apply_move(durum, hamle)
    return [hasta["id"] for hasta in durum["allocated_emergency"]]


def test_aciliyeti_yuksek_hasta_yatagi_alir():
    durum = hasta_oyun_durumu({"decision.review_level": "priority_review"}, bulanik("high", 81.0))
    assert HASTA_OYUNCU_KIMLIGI in yatak_alanlar(durum)


def test_aciliyeti_dusuk_hasta_yatagi_alamaz():
    """Kıt kaynakta düşük puanlı hasta rakiplerine yeniliyor: oyunun anlamı bu."""
    durum = hasta_oyun_durumu({"decision.review_level": "routine_review"}, bulanik("low", 13.0))
    assert HASTA_OYUNCU_KIMLIGI not in yatak_alanlar(durum)


def test_oyun_temeli_hastanin_belirleyici_olabilecegi_kitlikta():
    """Rakip acil hastaların puanı gerçekçi bulanık skorların altında kalmalı."""
    temel = hasta_oyun_temeli()
    assert temel["remaining_beds"] == 3
    assert max(h["score"] for h in temel["emergency_patients"]) < 70

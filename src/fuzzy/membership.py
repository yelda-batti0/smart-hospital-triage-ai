"""Rol 9 — Üçgen/yamuk üyelik fonksiyonları ve bulanıklaştırma (Fuzzification).

Tüm evren sınırları src.rules.patient_model.PatientData içindeki eğitim
amaçlı simülasyon sınırlarıyla birebir uyumludur. Eksik (None) ölçümler
sıfır veya normal kabul edilmez.
"""

from math import isfinite
from numbers import Real


def _check_finite_number(name: str, value: Real) -> float:
    """Sayısal değeri doğrular; bool, NaN ve sonsuz değerleri reddeder."""
    if isinstance(value, bool) or not isinstance(value, Real):
        raise TypeError(f"{name}: gerçek sayı (int/float) olmalıdır; bool kabul edilmez.")
    numeric = float(value)
    if not isfinite(numeric):
        raise ValueError(f"{name}: NaN veya sonsuz olamaz.")
    return numeric


def triangular(x: Real, a: float, b: float, c: float) -> float:
    """Üçgen üyelik fonksiyonu: mu(x; a, b, c) -> [0.0, 1.0].

    Parametreler a <= b <= c koşulunu sağlamalıdır.
    """
    x_val = _check_finite_number("x", x)
    a_val = _check_finite_number("a", a)
    b_val = _check_finite_number("b", b)
    c_val = _check_finite_number("c", c)

    if not (a_val <= b_val <= c_val):
        raise ValueError("Üçgen parametreleri a <= b <= c koşulunu sağlamalıdır.")

    if x_val < a_val or x_val > c_val:
        return 0.0
    if x_val == b_val:
        return 1.0
    if x_val < b_val:
        if a_val == b_val:
            return 1.0
        return (x_val - a_val) / (b_val - a_val)
    if c_val == b_val:
        return 1.0
    return (c_val - x_val) / (c_val - b_val)


def trapezoidal(
    x: Real, a: float, b: float, c: float, d: float
) -> float:
    """Yamuk üyelik fonksiyonu: mu(x; a, b, c, d) -> [0.0, 1.0].

    Parametreler a <= b <= c <= d koşulunu sağlamalıdır.
    """
    x_val = _check_finite_number("x", x)
    a_val = _check_finite_number("a", a)
    b_val = _check_finite_number("b", b)
    c_val = _check_finite_number("c", c)
    d_val = _check_finite_number("d", d)

    if not (a_val <= b_val <= c_val <= d_val):
        raise ValueError("Yamuk parametreleri a <= b <= c <= d koşulunu sağlamalıdır.")

    if x_val < a_val or x_val > d_val:
        return 0.0
    if b_val <= x_val <= c_val:
        return 1.0
    if x_val < b_val:
        if a_val == b_val:
            return 1.0
        return (x_val - a_val) / (b_val - a_val)
    if d_val == c_val:
        return 1.0
    return (d_val - x_val) / (d_val - c_val)


# Giriş değişkenlerinin evren kümeleri ve dilsel terimleri (PatientData sınırlarıyla uyumlu)
INPUT_VARIABLES: dict[str, dict] = {
    "temperature": {
        "unit": "°C",
        "min": 30.0,
        "max": 45.0,
        "terms": {
            "hipotermi": ("trapezoidal", (30.0, 30.0, 35.0, 36.2)),
            "normal": ("triangular", (35.8, 36.8, 37.8)),
            "tam_normal": ("trapezoidal", (36.15, 36.5, 37.1, 37.45)),
            "hafif_ates": ("triangular", (37.4, 38.2, 39.2)),
            "yuksek_ates": ("trapezoidal", (38.8, 39.8, 45.0, 45.0)),
        },
    },
    "heart_rate": {
        "unit": "bpm",
        "min": 20.0,
        "max": 250.0,
        "terms": {
            "bradikardi": ("trapezoidal", (20.0, 20.0, 50.0, 62.0)),
            "normal": ("triangular", (55.0, 78.0, 105.0)),
            "tam_normal": ("trapezoidal", (61.5, 68.0, 90.0, 95.5)),
            "tasikardi": ("trapezoidal", (95.0, 115.0, 250.0, 250.0)),
        },
    },
    "systolic_bp": {
        "unit": "mmHg",
        "min": 40.0,
        "max": 300.0,
        "terms": {
            "hipotansiyon": ("trapezoidal", (40.0, 40.0, 85.0, 98.0)),
            "normal": ("triangular", (90.0, 118.0, 145.0)),
            "tam_normal": ("trapezoidal", (97.5, 105.0, 130.0, 138.5)),
            "hipertansiyon": ("trapezoidal", (138.0, 160.0, 300.0, 300.0)),
        },
    },
    "pain_level": {
        "unit": "0-10",
        "min": 0.0,
        "max": 10.0,
        "terms": {
            "hafif": ("trapezoidal", (0.0, 0.0, 2.0, 4.0)),
            "tam_hafif": ("trapezoidal", (0.0, 0.0, 2.0, 3.2)),
            "orta": ("triangular", (3.0, 5.0, 7.5)),
            "siddetli": ("trapezoidal", (6.5, 8.0, 10.0, 10.0)),
        },
    },
}

# Çıkış değişkeni: Aciliyet Katsayısı (0 - 100)
OUTPUT_VARIABLE: dict = {
    "name": "urgency",
    "min": 0.0,
    "max": 100.0,
    "terms": {
        "dusuk": ("trapezoidal", (0.0, 0.0, 18.0, 32.0)),
        "orta": ("triangular", (25.0, 45.0, 62.0)),
        "yuksek": ("triangular", (55.0, 72.0, 86.0)),
        "kritik": ("trapezoidal", (82.0, 92.0, 100.0, 100.0)),
    },
}


def evaluate_term(x: Real, term_spec: tuple[str, tuple[float, ...]]) -> float:
    """Verilen dilsel küme tanımına göre x değerinin üyelik derecesini hesaplar."""
    shape, params = term_spec
    if shape == "triangular":
        return triangular(x, *params)
    if shape == "trapezoidal":
        return trapezoidal(x, *params)
    raise ValueError(f"Desteklenmeyen üyelik fonksiyonu tipi: {shape}")


def fuzzify_variable(
    var_name: str, value: Real | None
) -> dict[str, float] | None:
    """Tek bir vital değişkeni dilsel kümelere bulanıklaştırır.

    Değer None ise eksik ölçüm kabul edilir ve None döner; asla sıfır veya
    varsayılan değer atanmaz.
    """
    if var_name not in INPUT_VARIABLES:
        raise ValueError(f"Desteklenmeyen bulanık değişken: {var_name}")

    if value is None:
        return None

    spec = INPUT_VARIABLES[var_name]
    numeric = _check_finite_number(var_name, value)
    if not (spec["min"] <= numeric <= spec["max"]):
        raise ValueError(
            f"{var_name}: {spec['min']}–{spec['max']} aralığında olmalıdır."
        )

    return {
        term_name: evaluate_term(numeric, term_spec)
        for term_name, term_spec in spec["terms"].items()
    }

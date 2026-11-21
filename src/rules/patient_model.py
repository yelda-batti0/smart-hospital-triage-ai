"""Rol 7 hasta modeli ve başlangıç olguları.

Aralıklar yalnızca eğitim amaçlı simülasyon sınırlarıdır; klinik normal
aralıkları veya tanı eşikleri değildir. Bu modül tıbbi karar üretmez.
"""

from dataclasses import dataclass, field
from math import isfinite


# Tahlil değerleri bu birimlerle girilir; otomatik birim dönüşümü yapılmaz.
LAB_TESTS = {
    "glucose": {"type": float, "unit": "mg/dL", "min": 0, "max": 1000},
    "crp": {"type": float, "unit": "mg/L", "min": 0, "max": 500},
    "troponin_positive": {"type": bool, "unit": None},
}


def _validate_number(
    name: str,
    value: int | float | None,
    minimum: int,
    maximum: int,
    *,
    integer: bool = False,
    optional: bool = True,
) -> None:
    """Türü, sonluluğu ve dahil sınırları kontrol eder; bool kabul etmez."""
    if value is None and optional:
        return

    allowed_types = (int,) if integer else (int, float)
    if type(value) not in allowed_types:
        expected = "int" if integer else "int veya float"
        raise TypeError(f"{name}: {expected} olmalıdır; bool kabul edilmez.")

    if isinstance(value, float) and not isfinite(value):
        raise ValueError(f"{name}: NaN veya sonsuz olamaz.")

    if not minimum <= value <= maximum:
        raise ValueError(f"{name}: {minimum}–{maximum} aralığında olmalıdır.")


@dataclass
class PatientData:
    """Oluşturulurken doğrulanan hasta girdisi; None bilinmeyen değerdir.

    Sayısal sıcaklık ve tahlil girdileri float olarak saklanır. Tamsayı
    alanları kesirli değer veya metin kabul etmez. lab_results kopyalanır;
    eksik tahliller sözlükte yer almaz.
    """

    age: int
    temperature: float | None = None
    heart_rate: int | None = None
    systolic_bp: int | None = None
    diastolic_bp: int | None = None
    pain_level: int | None = None
    chest_pain: bool | None = None
    lab_results: dict[str, float | bool] = field(default_factory=dict)

    def __post_init__(self) -> None:
        _validate_number("age", self.age, 0, 120, integer=True, optional=False)
        _validate_number("temperature", self.temperature, 30, 45)
        _validate_number("heart_rate", self.heart_rate, 20, 250, integer=True)
        _validate_number("systolic_bp", self.systolic_bp, 40, 300, integer=True)
        _validate_number("diastolic_bp", self.diastolic_bp, 20, 200, integer=True)
        _validate_number("pain_level", self.pain_level, 0, 10, integer=True)

        if self.chest_pain is not None and type(self.chest_pain) is not bool:
            raise TypeError("chest_pain: bool veya None olmalıdır.")

        if self.systolic_bp is not None and self.diastolic_bp is not None:
            if self.systolic_bp <= self.diastolic_bp:
                raise ValueError("systolic_bp, diastolic_bp değerinden büyük olmalıdır.")

        if not isinstance(self.lab_results, dict):
            raise TypeError("lab_results: dict olmalıdır.")

        # Çağıranın sözlüğünü ve içindeki değerleri değiştirmeden doğrula.
        validated_labs = {}
        for name, value in self.lab_results.items():
            if not isinstance(name, str):
                raise TypeError("Tahlil anahtarları str olmalıdır.")
            if name not in LAB_TESTS:
                raise ValueError(f"Desteklenmeyen tahlil: {name}")

            specification = LAB_TESTS[name]
            if specification["type"] is bool:
                if type(value) is not bool:
                    raise TypeError(f"lab.{name}: bool olmalıdır.")
                validated_labs[name] = value
            else:
                _validate_number(
                    f"lab.{name}", value,
                    specification["min"], specification["max"],
                    optional=False,
                )
                validated_labs[name] = float(value)

        if self.temperature is not None:
            self.temperature = float(self.temperature)
        self.lab_results = validated_labs


def patient_to_facts(patient: PatientData) -> dict[str, int | float | bool]:
    """Hastayı değiştirmeden yalnızca bilinen girdileri yeni sözlüğe aktarır.

    False ve 0 bilinen değerlerdir, korunur. Tahliller lab.<anahtar>
    adlarıyla aktarılır. Eksik ölçümlerden olumsuz bulgu türetilmez.
    """
    if not isinstance(patient, PatientData):
        raise TypeError("patient: PatientData olmalıdır.")

    facts = {}
    for name in (
        "age", "temperature", "heart_rate", "systolic_bp",
        "diastolic_bp", "pain_level", "chest_pain",
    ):
        value = getattr(patient, name)
        if value is not None:
            facts[name] = value

    for name, value in patient.lab_results.items():
        facts[f"lab.{name}"] = value

    return facts

"""Smart Hospital & Triage AI - giriş noktası (Rol 1 + Rol 10).

Proje kök klasöründen çalıştırılır:
    python main.py

Arayüzü açar. Beş sekme (hasta girişi/kural kararı, arama, ajan/PEAS,
Minimax/Alfa-Beta, bulanık mantık) src/gui/ana_pencere.py içinde kurulur.
"""

from src.gui.ana_pencere import arayuzu_baslat


def main():
    """Arayüzü açar ve pencere kapanana kadar bekler."""
    arayuzu_baslat()


if __name__ == "__main__":
    main()

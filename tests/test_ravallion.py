"""Test de mécanique sur données SYNTHÉTIQUES."""
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src" / "agrovoix"))
import ravallion


def test_estimer():
    rng = np.random.default_rng(5)
    n = 2000
    mois = np.arange(n) % 12 + 1
    x = np.cumsum(rng.standard_normal(n))
    lie = ravallion.estimer(x + 0.2 * rng.standard_normal(n), x, mois)
    assert abs(lie["b0"] - 1) < 0.05 and abs(lie["a"]) < 0.08 and lie["coupe"] == 0
    libre = ravallion.estimer(np.cumsum(rng.standard_normal(n)), x, mois)
    assert abs(libre["b0"]) < 0.1 and libre["complet_mois"] == 0


if __name__ == "__main__":
    test_estimer()
    print("TEST OK (données synthétiques)")

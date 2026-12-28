"""Test de mécanique sur données SYNTHÉTIQUES (la demi-vie vraie vaut 1 mois)."""
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src" / "agrovoix"))
import vecm


def test_demi_vie():
    rng = np.random.default_rng(3)
    n = 3000
    y2 = np.cumsum(rng.standard_normal(n))
    e = np.zeros(n)
    for t in range(1, n):
        e[t] = 0.5 * e[t - 1] + rng.standard_normal()
    rho = vecm.persistance(y2 + e, y2, 2)
    assert abs(rho - 0.5) < 0.08, rho
    assert abs(rho - vecm.persistance(y2, y2 + e, 2)) < 0.08
    assert abs(vecm.demi_vie(0.5) - 1) < 1e-9
    assert np.isnan(vecm.demi_vie(1.02)) and np.isnan(vecm.demi_vie(-0.1))


if __name__ == "__main__":
    test_demi_vie()
    print("TEST OK (données synthétiques)")

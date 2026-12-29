"""Test de mécanique sur données SYNTHÉTIQUES."""
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src" / "agrovoix"))
import tar


def test_seuil():
    rng = np.random.default_rng(4)
    z = np.zeros(500)
    for t in range(1, len(z)):
        z[t] = (1 if abs(z[t - 1]) <= 2 else 0.2) * z[t - 1] + rng.standard_normal()
    r = tar.tester(z, 99, rng)
    assert r["conforme"] == 1 and abs(r["seuil"] - 2) < 0.8, r


if __name__ == "__main__":
    test_seuil()
    print("TEST OK (données synthétiques)")

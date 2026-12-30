"""Test sur données fictives (mécanique seulement, pas un résultat)."""
import sys
from pathlib import Path
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src" / "agrovoix"))
from chocs import annuel, mensuel

dates = pd.date_range("2020-02-01", periods=30, freq="MS")
P = pd.concat([pd.DataFrame({"produit": "X", "marche": m, "date": dates,
                             "prix": base * np.where(np.arange(30) < 12, 1.0, 1.2)})
               for m, base in (("a", 100.0), ("b", 200.0))])
T = mensuel(P, "prix")
assert T["variation_12m_pct"].iloc[:12].isna().all()
assert np.isclose(T["variation_12m_pct"].iloc[12], 20)
assert np.isclose(T["variation_12m_pct"].iloc[24], 0)
assert np.isclose(T["dispersion_cv"].iloc[0], np.std([100, 200], ddof=1) / 150)
assert annuel(T).loc[("X", 2021), "mois"] == 12
print("test_chocs : OK")

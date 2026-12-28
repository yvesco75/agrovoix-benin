"""Test de mécanique des variantes A et observés seuls, sur données SYNTHÉTIQUES."""
import sys, tempfile
from pathlib import Path
import numpy as np
import pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src" / "agrovoix"))
import cointegration


def test_variantes():
    rng = np.random.default_rng(1)
    dates = pd.date_range("2020-02-01", "2026-10-01", freq="MS")
    commun = np.cumsum(rng.standard_normal(len(dates))) * 0.03
    lignes = []
    for m in "ABC":
        prix = 200 * np.exp(commun + rng.standard_normal(len(dates)) * 0.01)
        for d, x in zip(dates, prix):
            obs = int(d != pd.Timestamp("2022-03-01") and not (m == "C" and d.year == 2024))
            lignes.append(dict(produit="Maïs", marche=m, date=d, observe=obs,
                               prix_obs=x if obs else np.nan, prix_c=x,
                               exclu_manuel=0, incertain_manuel=0))
    with tempfile.TemporaryDirectory() as t:
        r = Path(t)
        (r / "data" / "processed").mkdir(parents=True)
        (r / "reports" / "stationnarite_principale").mkdir(parents=True)
        pd.DataFrame(lignes).to_csv(r / "data/processed/panel_prix_4produits.csv", index=False)
        pd.DataFrame(dict(produit="Maïs", marche=list("ABC"), classe="racine_unitaire")).to_csv(
            r / "reports/stationnarite_principale/resultats_par_serie.csv", index=False)
        pd.DataFrame(50.0, index=list("ABC"), columns=list("ABC")).to_csv(
            r / "data/processed/distances_marches.csv")
        a = cointegration.main(r, reps=5, echantillon="A")
        o = cointegration.main(r, reps=5, observes=True)
        assert "55 mois" in a and "Paires testées : 3 " in a
        assert "Paires testées : 1 " in o and "Maïs 2/3" in o
        assert (r / "reports/cointegration_A_obs_principale/rapport_cointegration.txt").exists()


if __name__ == "__main__":
    test_variantes()
    print("TEST OK (données synthétiques)")

"""Test sur DONNÉES SYNTHÉTIQUES : vérifie la mécanique, ne produit aucun résultat."""
import sys
from pathlib import Path
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src" / "agrovoix"))
import distribution_trust as dt


def test_trust(tmp_path):
    dates = pd.date_range("2020-02-01", periods=24, freq="MS")
    P = pd.DataFrame([dict(produit=p, marche="A", date=d, observe=int(i % 5 != 0),
                           trust=10.0 if i % 4 else 5.0)
                      for p in ["Maïs", "Riz"] for i, d in enumerate(dates)])
    (tmp_path / "data/processed").mkdir(parents=True)
    P.to_csv(tmp_path / "data/processed/panel_prix_4produits.csv", index=False)
    txt = dt.main(tmp_path)
    assert "trust < 6 : 25.0 %" in txt                       # 1 ligne sur 4 vaut 5
    assert (tmp_path / "reports/trust/rapport_trust.txt").exists()
    assert (tmp_path / "reports/trust/trust_par_annee_produit.csv").exists()

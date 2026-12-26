"""Test sur DONNÉES SYNTHÉTIQUES : vérifie la mécanique, ne produit aucun résultat."""
import sys
from pathlib import Path
import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src" / "agrovoix"))
import construire_panel as cp
import mesurer_prix_figes as mpf


def panel_synthetique():
    rng = np.random.default_rng(5)
    dates = pd.date_range("2020-02-01", periods=24, freq="MS")
    L = []
    for prod in ["Maïs", "Riz"]:
        for mk in ["A", "B", "C"]:
            prix = pd.Series(200 + 10 * rng.standard_normal(24)).round(2)
            if prod == "Riz" and mk == "A":
                prix.iloc[2:10] = 500.0                      # 8 mois figés
            seq = cp.longueurs_sequences(prix)
            for i, d in enumerate(dates):
                L.append(dict(produit=prod, marche=mk, date=d, prix_obs=prix.iloc[i],
                              prix_c=prix.iloc[i], observe=1, seq_len=seq[i],
                              exclu_manuel=0, incertain_manuel=0))
    P = pd.DataFrame(L)
    k = P.index[(P.produit == "Maïs") & (P.marche == "B")][4]
    P.loc[k, "exclu_manuel"] = 1
    return P


@pytest.mark.parametrize("regle,ecartees", [("principale", 1), ("sans_filtre", 0)])
def test_figes_tourne(tmp_path, regle, ecartees):
    (tmp_path / "data/processed").mkdir(parents=True)
    panel_synthetique().to_csv(tmp_path / "data/processed/panel_prix_4produits.csv", index=False)
    txt = mpf.main(tmp_path, regle)
    assert f"valeurs observées écartées : {ecartees}" in txt
    assert "Riz 8" in txt                                    # séquence figée injectée
    sortie = tmp_path / "reports" / f"figes_{regle}"
    for nom in ["rapport_figes.txt", "dispersion_avec_sans_figes.csv",
                "couples_les_plus_figes_2025_2026.csv"]:
        assert (sortie / nom).exists()


def test_panel_sans_seq_len(tmp_path):
    (tmp_path / "data/processed").mkdir(parents=True)
    panel_synthetique().drop(columns="seq_len").to_csv(
        tmp_path / "data/processed/panel_prix_4produits.csv", index=False)
    with pytest.raises(SystemExit):
        mpf.main(tmp_path, "principale")

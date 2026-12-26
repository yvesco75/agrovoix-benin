"""Test sur DONNÉES SYNTHÉTIQUES : vérifie la mécanique, ne produit aucun résultat."""
import sys
from pathlib import Path
import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src" / "agrovoix"))
import inspecter_marches as im


def panel():
    rng = np.random.default_rng(7)
    dates = pd.date_range("2020-02-01", periods=30, freq="MS")
    L = []
    for prod in ["Maïs", "Gari", "Riz", "Haricots"]:
        for mk in ["Tatonnoukon", "Savalou", "Bembèrèkè", "Djougou", "Karimama", "Dogbo", "X"]:
            for d in dates:
                c = 200 + 10 * rng.standard_normal()
                L.append(dict(produit=prod, marche=mk, date=d, prix_c=c, prix_obs=c, observe=1,
                              exclu_manuel=0, incertain_manuel=0))
    P = pd.DataFrame(L)
    a = P.index[(P.produit == "Maïs") & (P.marche == "Savalou")][4]
    b = P.index[(P.produit == "Riz") & (P.marche == "Dogbo")][9]
    P.loc[a, ["prix_obs", "exclu_manuel"]] = [900.0, 1]
    P.loc[b, ["prix_obs", "incertain_manuel"]] = [900.0, 1]
    return P


@pytest.mark.parametrize("regle,ec,inc", [("principale", 1, 1), ("stricte", 2, 0), ("sans_filtre", 0, 1)])
def test_inspection(tmp_path, regle, ec, inc):
    (tmp_path / "data/processed").mkdir(parents=True)
    panel().to_csv(tmp_path / "data/processed/panel_prix_4produits.csv", index=False)
    txt = im.main(tmp_path, regle)
    assert f"valeurs écartées par la règle : {ec} ; valeurs incertaines conservées : {inc}" in txt
    s = tmp_path / "reports" / f"inspection_{regle}"
    for nom in ["marches_atypiques.png", "series_inspectees.csv", "rapport_inspection.txt"]:
        assert (s / nom).exists()

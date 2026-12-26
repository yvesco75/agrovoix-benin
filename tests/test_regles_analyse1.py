"""Test sur DONNÉES SYNTHÉTIQUES : vérifie la mécanique, ne produit aucun résultat."""
import sys
from pathlib import Path
import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src" / "agrovoix"))
import regles
import analyse_dispersion_saison as ads


def mini():
    return pd.DataFrame({
        "produit": "Maïs", "marche": list("ABCD"), "date": pd.Timestamp("2020-02-01"),
        "observe": [1, 1, 1, 0], "prix_obs": [100.0, 999.0, 888.0, np.nan],
        "prix_c": [101.0, 150.0, 150.0, 120.0],
        "exclu_manuel": [0, 1, 0, 0], "incertain_manuel": [0, 0, 1, 0]})


def test_regles():
    p = regles.appliquer_regle(mini(), "principale")
    assert p.prix.tolist() == [100.0, 150.0, 888.0, 120.0]            # exclu -> c_, incertain gardé
    assert p.prix_oo.isna().tolist() == [False, True, False, True]
    s = regles.appliquer_regle(mini(), "stricte")
    assert s.prix.tolist() == [100.0, 150.0, 150.0, 120.0]            # incertain aussi écarté
    f = regles.appliquer_regle(mini(), "sans_filtre")
    assert f.prix.tolist() == [100.0, 999.0, 888.0, 120.0]            # rien écarté
    with pytest.raises(ValueError):
        regles.appliquer_regle(mini(), "autre")


def test_ancien_panel_refuse(tmp_path):
    f = tmp_path / "p.csv"
    mini().drop(columns=["exclu_manuel", "incertain_manuel"]).to_csv(f, index=False)
    with pytest.raises(SystemExit):
        regles.charger(f, "principale")


@pytest.mark.parametrize("regle,attendu", [("principale", 1), ("stricte", 2), ("sans_filtre", 0)])
def test_analyse1_tourne(tmp_path, regle, attendu):
    rng = np.random.default_rng(3)
    dates = pd.date_range("2020-02-01", periods=60, freq="MS")
    L = []
    for prod in ["Gari", "Haricots", "Maïs", "Riz"]:
        for mk in ["A", "B", "C"]:
            base = 200 + 30 * rng.random()
            for d in dates:
                c = base * (1 + 0.05 * rng.standard_normal())
                L.append(dict(produit=prod, marche=mk, date=d, prix_c=c, prix_obs=c,
                              observe=1, exclu_manuel=0, incertain_manuel=0))
    P = pd.DataFrame(L)
    i = P.index[(P.produit == "Maïs") & (P.marche == "A")][5]
    j = P.index[(P.produit == "Riz") & (P.marche == "B")][7]
    P.loc[i, ["prix_obs", "exclu_manuel"]] = [900.0, 1]
    P.loc[j, ["prix_obs", "incertain_manuel"]] = [900.0, 1]
    (tmp_path / "data/processed").mkdir(parents=True)
    P.to_csv(tmp_path / "data/processed/panel_prix_4produits.csv", index=False)
    txt = ads.main(tmp_path, regle)
    assert f"valeurs observées écartées : {attendu}" in txt
    sortie = tmp_path / "reports" / f"analyse1_{regle}"
    for nom in ["rapport_analyse1.txt", "dispersion_resume.csv", "saisonnalite.csv",
                "dispersion_brute.png", "dispersion_centree.png", "saisonnalite.png"]:
        assert (sortie / nom).exists()

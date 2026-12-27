"""Test sur DONNÉES SYNTHÉTIQUES : vérifie la mécanique, ne produit aucun résultat."""
import sys
from pathlib import Path
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src" / "agrovoix"))
import cointegration as ci


def projet(racine):
    rng = np.random.default_rng(21)
    dates = pd.date_range("2020-02-01", periods=81, freq="MS")
    marches = list("ABCDEF")
    commun = np.cumsum(0.08 * rng.standard_normal(81))
    L, classes = [], []
    for prod in ["Maïs", "Riz"]:
        for mk in marches:
            if mk in "ABC":                                   # cointégrées (tendance commune)
                lp = 5 + commun + 0.01 * rng.standard_normal(81)
            elif mk in "DE":                                  # marches indépendantes
                lp = 5 + np.cumsum(0.08 * rng.standard_normal(81))
            else:                                             # stationnaire
                lp = 5 + 0.05 * rng.standard_normal(81)
            classes.append(dict(produit=prod, marche=mk,
                                classe={"E": "indetermine", "F": "stationnaire"}.get(mk, "racine_unitaire")))
            for d, v in zip(dates, np.exp(lp)):
                L.append(dict(produit=prod, marche=mk, date=d, prix_obs=v, prix_c=v, observe=1,
                              exclu_manuel=0, incertain_manuel=0))
    (racine / "data/processed").mkdir(parents=True)
    pd.DataFrame(L).to_csv(racine / "data/processed/panel_prix_4produits.csv", index=False)
    D = pd.DataFrame(np.abs(np.subtract.outer(np.arange(6), np.arange(6))) * 80.0,
                     index=marches, columns=marches)
    D.to_csv(racine / "data/processed/distances_marches.csv")
    (racine / "reports/stationnarite_principale").mkdir(parents=True)
    pd.DataFrame(classes).to_csv(racine / "reports/stationnarite_principale/resultats_par_serie.csv",
                                 index=False)


def test_cointegration(tmp_path):
    projet(tmp_path)
    txt = ci.main(tmp_path, "principale", 2, 20)
    R = pd.read_csv(tmp_path / "reports/cointegration_principale/resultats_paires.csv")
    assert len(R) == 20 and R["principale"].sum() == 12      # large : A-E (10/produit) ; principal : A-D (6/produit)
    assert not R[["marche_1", "marche_2"]].isin(["F"]).any().any()   # stationnaire exclue
    coint3 = R[R.marche_1.isin(list("ABC")) & R.marche_2.isin(list("ABC"))]
    assert len(coint3) == 6 and (coint3.johansen_rejette == 1).all()  # tendance commune détectée
    assert "CALIBRATION" in txt and "JEU PRINCIPAL" in txt
    assert (R.distance_km > 0).all()

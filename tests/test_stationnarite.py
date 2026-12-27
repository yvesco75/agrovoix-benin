"""Test sur DONNÉES SYNTHÉTIQUES : vérifie la mécanique, ne produit aucun résultat."""
import sys
from pathlib import Path
import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src" / "agrovoix"))
import stationnarite as st


def panel_synthetique():
    rng = np.random.default_rng(11)
    dates = pd.date_range("2020-02-01", periods=81, freq="MS")
    L = []
    for prod in ["Gari", "Haricots", "Maïs", "Riz"]:
        for mk, genre in [("A", "bruit"), ("B", "marche"), ("C", "constante")]:
            if genre == "bruit":
                lp = 5.0 + 0.03 * rng.standard_normal(81)
            elif genre == "marche":
                lp = 5.0 + np.cumsum(0.08 * rng.standard_normal(81))
            else:
                lp = np.full(81, 5.0)
            for d, v in zip(dates, np.exp(lp)):
                L.append(dict(produit=prod, marche=mk, date=d, prix_obs=v, prix_c=v, observe=1,
                              fige6=0, exclu_manuel=0, incertain_manuel=0))
    return pd.DataFrame(L)


def test_stationnarite(tmp_path):
    (tmp_path / "data/processed").mkdir(parents=True)
    panel_synthetique().to_csv(tmp_path / "data/processed/panel_prix_4produits.csv", index=False)
    txt = st.main(tmp_path, "principale")
    R = pd.read_csv(tmp_path / "reports/stationnarite_principale/resultats_par_serie.csv")
    assert len(R) == 12
    assert (R[R.marche == "C"].classe == "constante").all()           # série constante signalée
    assert (R[R.marche == "A"].classe == "stationnaire").all()        # bruit autour d'une constante
    assert (R[R.marche == "B"].adf_p > 0.05).all()                    # marche aléatoire : pas de rejet
    assert "Spécification" in txt


def test_constante_seule(tmp_path):
    (tmp_path / "data/processed").mkdir(parents=True)
    panel_synthetique().to_csv(tmp_path / "data/processed/panel_prix_4produits.csv", index=False)
    st.main(tmp_path, "sans_filtre", "c")
    assert (tmp_path / "reports/stationnarite_c_sans_filtre/rapport_stationnarite.txt").exists()

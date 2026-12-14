"""Test sur DONNÉES SYNTHÉTIQUES : vérifie la mécanique, ne produit aucun résultat."""
import sys
from pathlib import Path
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src" / "agrovoix"))
import revue_manuelle as rm


def faire_projet(racine):
    rng = np.random.default_rng(0)
    dates = pd.date_range("2020-02-01", periods=40, freq="MS")
    L = []
    for prod in ["Maïs", "Riz", "Gari"]:
        for mk in ["Sinendé", "Sèdjè-Dénou", "Malanville (CBM)", "D"]:
            base = 200 + 50 * rng.random()
            for d in dates:
                c = base * (1 + 0.02 * rng.standard_normal())
                L.append(dict(produit=prod, marche=mk, date=d, prix_c=c, prix_obs=c, observe=1))
    P = pd.DataFrame(L)

    def regler(prod, mk, i, r):
        m = (P.produit == prod) & (P.marche == mk) & (P.date == dates[i])
        P.loc[m, "prix_obs"] = P.loc[m, "prix_c"] * r
    regler("Maïs", "Sinendé", 3, 0.4); regler("Maïs", "Sinendé", 4, 0.4)
    regler("Riz", "Sèdjè-Dénou", 10, 1.8)
    for i in (20, 21, 22):
        regler("Gari", "Malanville (CBM)", i, 0.668)
    P["ratio"] = P.prix_obs / P.prix_c
    P["hors_serre"] = ((P.ratio < 0.67) | (P.ratio > 1.5)).astype(int)
    (racine / "data/processed").mkdir(parents=True)
    P.to_csv(racine / "data/processed/panel_prix_4produits.csv", index=False)
    f = P[P.hors_serre == 1]
    ancien = f[f.ratio < 0.6667].copy()
    ancien = pd.concat([ancien, f[f.ratio > 1.5]])
    ancien = ancien.rename(columns={"date": "price_date", "marche": "mkt_name"})
    (racine / "reports/seuil").mkdir(parents=True)
    ancien[["price_date", "mkt_name", "ratio", "produit"]].to_csv(
        racine / "reports/seuil/observations_hors_seuil_serre.csv", index=False)


def test_revue(tmp_path):
    faire_projet(tmp_path)
    seul_panel, G = rm.main(tmp_path)
    out = tmp_path / "reports/revue_manuelle"
    assert len(seul_panel) == 3 and seul_panel.ratio_panel.between(1 / 1.5, 0.67).all()
    assert len(G) == 3 and G.n.sum() == 6
    assert G.iloc[0].marche == "Sinendé"            # prioritaire en premier
    assert len(list(out.glob("fig_*.png"))) == 3
    c = pd.read_csv(out / "corrections_manuelles.csv", encoding="utf-8-sig", keep_default_na=False)
    assert list(c.columns) == rm.COLS_CORR and len(c) == 6
    c.loc[0, ["decision", "motif"]] = ["garder", "test"]
    c.to_csv(out / "corrections_manuelles.csv", index=False, encoding="utf-8-sig")
    rm.main(tmp_path)                                # relance : rien d'écrasé ni de dupliqué
    c2 = pd.read_csv(out / "corrections_manuelles.csv", encoding="utf-8-sig", keep_default_na=False)
    assert len(c2) == 6 and c2.loc[0, "decision"] == "garder"

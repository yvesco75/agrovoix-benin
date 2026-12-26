"""Test sur DONNÉES SYNTHÉTIQUES : vérifie la mécanique, ne produit aucun résultat."""
import sys
from pathlib import Path
import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src" / "agrovoix"))
import construire_panel as cp


def raw_synthetique():
    rng = np.random.default_rng(1)
    dates = pd.date_range("2020-01-01", "2020-12-01", freq="MS")
    L = []
    for mk, geo in {"Sinendé": "g1", "Bohicon": "g2", "Market Average": "g0", "N'Dali": "g3"}.items():
        for d in dates:
            row = {"price_date": d, "mkt_name": mk, "geo_id": geo}
            for col in ["maize", "rice", "cassava_meal", "beans"]:
                c = 200 + rng.normal(0, 5)
                row[col], row["c_" + col], row["trust_" + col] = c, c, 10
            L.append(row)
    df = pd.DataFrame(L)
    m = (df.mkt_name == "Sinendé") & (df.price_date == "2020-03-01")
    df.loc[m, "maize"] = 25.0            # valeur hors seuil
    return df


def ecrire(tmp_path, lignes):
    f = tmp_path / "corr.csv"
    pd.DataFrame(lignes, columns=["produit", "marche", "date", "decision", "motif"]).to_csv(
        f, index=False, encoding="utf-8-sig")
    return f


def test_colonnes_et_comptes(tmp_path):
    f = ecrire(tmp_path, [("Maïs", "Sinendé", "2020-03-01", "mettre_a_vide", "t"),
                          ("Maïs", "Bohicon", "01/05/2020", "incertain", "date tableur"),
                          ("Riz", "Sinendé", "2020-06-01", "garder", "t")])
    corr = cp.lire_corrections(f)
    P = cp.construire(raw_synthetique(), corr)
    assert P.exclu_manuel.sum() == 1 and P.incertain_manuel.sum() == 1
    a = P[(P.produit == "Maïs") & (P.marche == "Sinendé") & (P.date == "2020-03-01")].iloc[0]
    assert a.exclu_manuel == 1 and a.hors_serre == 1 and a.prix_obs == 25.0   # rien n'est supprimé
    b = P[(P.produit == "Maïs") & (P.marche == "Bohicon") & (P.date == "2020-05-01")].iloc[0]
    assert b.incertain_manuel == 1
    assert "REVUE MANUELLE" in cp.rapport(P, corr)


@pytest.mark.parametrize("lignes", [
    [("Maïs", "Sinendé", "2020-03-01", "", "")],                       # décision vide
    [("Maïs", "Sinendé", "2020-03-01", "supprimer", "")],              # décision invalide
    [("Maïs", "Sinendé", "2020-03-01", "garder", ""),
     ("Maïs", "Sinendé", "2020-03-01", "incertain", "")],              # doublon
])
def test_fichier_invalide(tmp_path, lignes):
    with pytest.raises(SystemExit):
        cp.lire_corrections(ecrire(tmp_path, lignes))


def test_ligne_absente_du_panel(tmp_path):
    corr = cp.lire_corrections(ecrire(tmp_path, [("Maïs", "Inconnu", "2020-03-01", "garder", "")]))
    with pytest.raises(SystemExit):
        cp.construire(raw_synthetique(), corr)

"""Modèle de Ravallion (marché central), WP1 étape 5.

Usage (depuis la racine du projet) :
    python src/agrovoix/ravallion.py                      # central : Bohicon
    python src/agrovoix/ravallion.py --central Parakou    # robustesse
Entrées : data/processed/panel_prix_4produits.csv, data/processed/distances_marches.csv
Sorties : reports/ravallion_<central>_principale/

SPÉCIFICATION (fixée dans le journal AVANT de voir les résultats) :
  - règle principale, log du prix, série complète, 81 mois, un produit à la fois ;
  - pour chaque marché i autre que le central c, par MCO :
      P_it = cste + a P_i,t-1 + b0 P_ct + b1 P_c,t-1 + 11 indicatrices de mois + e ;
  - tests de Fisher au seuil de 5 % :
      coupé du central       : b0 = b1 = 0 NON rejeté ;
      complet dans le mois   : b0 = 1, a = 0, b1 = 0 NON rejeté ;
      complet à long terme   : a + b0 + b1 = 1 NON rejeté ;
  - classes de distance au central ; aucune part sous 10 marchés ;
  - calibration sur des séries fictives sans lien et parfaitement liées (81 mois).
Limites : le central est supposé influencer les autres sans retour ; « non rejeté » ne
prouve pas l'hypothèse ; séries à racine unitaire, donc seuils approchés.
"""
import argparse
from pathlib import Path
import numpy as np
import pandas as pd
import statsmodels.api as sm

import regles

ALPHA = 0.05
MIN_MARCHES = 10
BINS_KM = [0, 100, 250, 400, np.inf]
ETIQ_KM = ["< 100 km", "100-250 km", "250-400 km", ">= 400 km"]
CAS = ["coupe", "complet_mois", "complet_long"]


def estimer(y, x, mois):
    """y : marché, x : central (logs) ; mois : numéro du mois (1 à 12) de chaque date."""
    ind = [(mois[1:] == m).astype(float) for m in range(2, 13)]
    X = np.column_stack([np.ones(len(y) - 1), y[:-1], x[1:], x[:-1], *ind])
    r = sm.OLS(y[1:], X).fit()

    def p(lignes, valeurs):
        R = np.zeros((len(lignes), X.shape[1]))
        for i, ligne in enumerate(lignes):
            for j, c in ligne.items():
                R[i, j] = c
        return float(r.f_test((R, np.array(valeurs, float))).pvalue)

    a, b0, b1 = 1, 2, 3
    return dict(
        a=r.params[a], b0=r.params[b0], b1=r.params[b1],
        coupe=int(p([{b0: 1}, {b1: 1}], [0, 0]) >= ALPHA),
        complet_mois=int(p([{b0: 1}, {a: 1}, {b1: 1}], [1, 0, 0]) >= ALPHA),
        complet_long=int(p([{a: 1, b0: 1, b1: 1}], [1]) >= ALPHA))


def calibrer(mois, reps, seed=2026):
    """Part (%) de chaque conclusion sur des séries dont on connaît la vérité."""
    rng = np.random.default_rng(seed)
    n = len(mois)
    res = {"sans lien": [], "parfaitement liées": []}
    for _ in range(reps):
        x = np.cumsum(rng.standard_normal(n))
        res["sans lien"].append(estimer(np.cumsum(rng.standard_normal(n)), x, mois))
        res["parfaitement liées"].append(estimer(x + 0.5 * rng.standard_normal(n), x, mois))
    return pd.DataFrame({k: (100 * pd.DataFrame(v)[CAS].mean()).round(1) for k, v in res.items()}).T


def resumer(R, colonnes):
    lignes = []
    for cle, d in R.groupby(colonnes, observed=True):
        s = dict(zip(colonnes, cle))
        s["marches"] = len(d)
        for c in CAS:
            s[c + "_pct"] = f"{100 * d[c].mean():.1f}" if len(d) >= MIN_MARCHES else "< 10"
        lignes.append(s)
    return pd.DataFrame(lignes).to_string(index=False)


def main(racine=None, central="Bohicon", reps=1000):
    racine = Path(racine) if racine else Path(__file__).resolve().parents[2]
    P = regles.charger(racine / "data" / "processed" / "panel_prix_4produits.csv", "principale")
    D = pd.read_csv(racine / "data" / "processed" / "distances_marches.csv", index_col=0)
    if central not in set(P["marche"]):
        raise SystemExit(f"Marché central absent du panel : {central}")
    sortie = regles.dossier_sortie(racine, f"ravallion_{central}", "principale")
    lignes = []
    for prod, g in P.groupby("produit"):
        lp = np.log(g.pivot(index="date", columns="marche", values="prix").sort_index())
        mois = pd.DatetimeIndex(lp.index).month.to_numpy()
        for m in lp.columns.drop(central):
            r = estimer(lp[m].to_numpy(float), lp[central].to_numpy(float), mois)
            lignes.append(dict(produit=prod, marche=m, distance_km=float(D.loc[m, central]), **r))
    R = pd.DataFrame(lignes)
    R["classe_km"] = pd.cut(R["distance_km"], bins=BINS_KM, labels=ETIQ_KM, right=False)
    R.round(4).to_csv(sortie / "resultats_par_marche.csv", index=False)
    cal = calibrer(mois, reps)
    txt = "\n".join([
        regles.decrire(P, "principale"),
        f"Ravallion : marché central {central}, {len(mois)} mois, seuil {ALPHA:.0%}", "",
        "PAR PRODUIT (% de marchés)", resumer(R, ["produit"]), "",
        "PAR PRODUIT ET DISTANCE AU CENTRAL", resumer(R, ["produit", "classe_km"]), "",
        f"CALIBRATION ({reps} paires fictives par cas, % classés dans chaque cas)",
        cal.to_string()])
    (sortie / "rapport_ravallion.txt").write_text(txt, encoding="utf-8")
    print(txt)
    print(f"\nFichiers écrits dans : {sortie}")
    return txt


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--central", default="Bohicon")
    ap.add_argument("--racine", default=None)
    a = ap.parse_args()
    main(a.racine, a.central)

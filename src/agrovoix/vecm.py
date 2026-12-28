"""Vitesse d'ajustement (WP1, étape 5) : VECM par paire de marchés et demi-vie de l'écart.

Usage (depuis la racine du projet) :
    python src/agrovoix/vecm.py                          # principal
    python src/agrovoix/vecm.py --retards 1              # robustesse : 1 différence retardée
    python src/agrovoix/vecm.py --selection johansen     # robustesse : Johansen seul
Entrées : data/processed/panel_prix_4produits.csv
          reports/cointegration[_k1]_principale/resultats_paires.csv
Sorties : reports/vecm[_k1][_johansen]_principale/

SPÉCIFICATION (fixée dans le journal AVANT de voir les résultats) :
  - règle principale, log du prix, série complète, 81 mois ;
  - paires du jeu principal où Johansen ET Engle-Granger rejettent ;
  - VECM, rang 1, constante dans la relation, 2 différences retardées ;
  - persistance de l'écart : rho = 1 + alpha1 - b * alpha2 (relation y1 - b * y2) ;
  - demi-vie = ln(0,5) / ln(rho) en mois, seulement si 0 < rho < 1 ; autres cas comptés ;
  - médiane par produit et par classe de distance, aucune sous 10 paires ;
  - part des paires retenues toujours affichée.
Limites : demi-vie approchée (retards de court terme négligés) ; elle ne vaut que « parmi
les paires cointégrées », probablement celles qui s'ajustent le plus vite.
"""
import argparse
import warnings
from pathlib import Path
import numpy as np
import pandas as pd
from statsmodels.tsa.vector_ar.vecm import VECM

import regles

MIN_PAIRES = 10
BINS_KM = [0, 100, 250, 400, np.inf]
ETIQ_KM = ["< 100 km", "100-250 km", "250-400 km", ">= 400 km"]


def persistance(y1, y2, k):
    """rho = 1 + beta' alpha : part de l'écart qui subsiste le mois suivant."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        r = VECM(np.column_stack([y1, y2]), k_ar_diff=k, coint_rank=1, deterministic="ci").fit()
    return float(1 + r.beta[:, 0] @ r.alpha[:, 0])


def demi_vie(rho):
    return float(np.log(0.5) / np.log(rho)) if 0 < rho < 1 else np.nan


def resumer(d):
    """Une ligne de résumé pour un groupe de paires du jeu principal."""
    ret = d[d["retenue"]]
    dv = ret["demi_vie"].dropna()
    return pd.Series({
        "paires": len(d), "retenues": len(ret),
        "part_retenue_pct": round(100 * len(ret) / len(d), 1),
        "rho<=0": int((ret["rho"] <= 0).sum()), "rho>=1": int((ret["rho"] >= 1).sum()),
        "avec_demi_vie": len(dv),
        "demi_vie_mediane_mois": f"{dv.median():.1f}" if len(dv) >= MIN_PAIRES else "< 10 paires"})


def tableau(R, colonnes):
    lignes = []
    for cle, d in R.groupby(colonnes, observed=True):
        s = resumer(d)
        lignes.append({**dict(zip(colonnes, cle)), **s.to_dict()})
    return pd.DataFrame(lignes)


def main(racine=None, k=2, selection="deux"):
    racine = Path(racine) if racine else Path(__file__).resolve().parents[2]
    suffixe = "" if k == 2 else f"_k{k}"
    source = racine / "reports" / f"cointegration{suffixe}_principale" / "resultats_paires.csv"
    if not source.exists():
        raise SystemExit(f"Fichier introuvable : {source} (lancer d'abord cointegration.py).")
    nom = "vecm" + suffixe + ("_johansen" if selection == "johansen" else "")
    sortie = regles.dossier_sortie(racine, nom, "principale")

    P = regles.charger(racine / "data" / "processed" / "panel_prix_4produits.csv", "principale")
    R = pd.read_csv(source)
    R = R[R["principale"] == 1].reset_index(drop=True)
    R["retenue"] = R["johansen_rejette"] == 1
    if selection == "deux":
        R["retenue"] &= R["eg_rejette"] == 1
    logs = {prod: np.log(g.pivot(index="date", columns="marche", values="prix").sort_index())
            for prod, g in P.groupby("produit")}
    rhos, echecs = [], 0
    for x in R.itertuples():
        rho = np.nan
        if x.retenue:
            try:
                rho = persistance(logs[x.produit][x.marche_1].to_numpy(float),
                                  logs[x.produit][x.marche_2].to_numpy(float), k)
            except Exception:
                echecs += 1
        rhos.append(rho)
    R["rho"] = rhos
    R["demi_vie"] = R["rho"].map(demi_vie)
    R["classe_km"] = pd.cut(R["distance_km"], bins=BINS_KM, labels=ETIQ_KM, right=False)
    R.round(4).to_csv(sortie / "resultats_vecm.csv", index=False)

    critere = "Johansen ET Engle-Granger" if selection == "deux" else "Johansen seul"
    txt = "\n".join([
        regles.decrire(P, "principale"),
        f"VECM : {k} différences retardées, constante dans la relation ; paires retenues : {critere}",
        "Demi-vie approchée, valable seulement parmi les paires retenues.", "",
        "PAR PRODUIT", tableau(R, ["produit"]).to_string(index=False), "",
        "PAR PRODUIT ET DISTANCE", tableau(R, ["produit", "classe_km"]).to_string(index=False), "",
        f"Estimations impossibles : {echecs}"])
    (sortie / "rapport_vecm.txt").write_text(txt, encoding="utf-8")
    print(txt)
    print(f"\nFichiers écrits dans : {sortie}")
    return txt


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--retards", type=int, default=2, choices=(1, 2))
    ap.add_argument("--selection", default="deux", choices=("deux", "johansen"))
    ap.add_argument("--racine", default=None)
    a = ap.parse_args()
    main(a.racine, a.retards, a.selection)

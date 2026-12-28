"""Cointégration par paires de marchés (WP1, étape 5) : Johansen et Engle-Granger.

Usage (depuis la racine du projet) :
    python src/agrovoix/cointegration.py --regle principale
    python src/agrovoix/cointegration.py --regle toutes       # les 3 règles (quelques minutes)
    python src/agrovoix/cointegration.py --echantillon A      # avril 2022 - octobre 2026
    python src/agrovoix/cointegration.py --observes           # variante A, prix observés seuls
Entrées : data/processed/panel_prix_4produits.csv (panel v3)
          reports/stationnarite_<regle>/resultats_par_serie.csv (classement I(1))
          data/processed/distances_marches.csv
Sorties : reports/cointegration[_k<k>][_A][_obs]_<regle>/
          (resultats_paires.csv, rapport_cointegration.txt)

SPÉCIFICATION (fixée dans le journal AVANT de voir les résultats) :
  - série = log du prix, série complète de la règle (regles.py), 81 mois ;
  - paires d'un même produit : en PRINCIPAL, les deux séries classées racine_unitaire ;
    en ROBUSTESSE (jeu « large »), aucune des deux classée stationnaire ;
  - test principal : Johansen (trace, hypothèse nulle : aucune relation de
    cointégration), 2 variables, constante (det_order = 0), 2 différences retardées
    par défaut (--retards), seuil 5 % ;
  - test de robustesse : Engle-Granger avec constante, retards AIC (max 6), dans les
    DEUX sens ; la p-valeur retenue est la plus grande des deux (choix prudent) ;
  - classes de distance fixées d'avance : < 100 km, 100-250, 250-400, >= 400 ;
  - calibration : taux de faux positifs de chaque test sur des paires de marches
    aléatoires INDÉPENDANTES de même longueur (graine fixe) ;
  - variante A : avril 2022 à octobre 2026 (55 mois), mêmes paires ;
  - observés seuls : variante A, seules les séries sans aucun mois manquant sont
    gardées. Le classement I(1) reste celui de l'échantillon complet.
Limites : un même marché figure dans beaucoup de paires et les marchés sont corrélés,
donc les pourcentages sont descriptifs, pas des tests indépendants ; la distance est à
vol d'oiseau ; avec 81 mois (55 en variante A), les deux tests ont peu de puissance.
"""
import argparse
import warnings
from itertools import combinations
from pathlib import Path
import numpy as np
import pandas as pd
from statsmodels.tsa.stattools import coint
from statsmodels.tsa.vector_ar.vecm import coint_johansen

import regles

ALPHA = 0.05
MAXLAG_EG = 6
BINS_KM = [0, 100, 250, 400, np.inf]
ETIQ_KM = ["< 100 km", "100-250 km", "250-400 km", ">= 400 km"]
DEBUT_A = "2022-04-01"


def johansen(y1, y2, k):
    """Statistique de trace (rang 0 contre >= 1) et valeur critique à 5 %."""
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")        # avertissements numériques sans conséquence
            r = coint_johansen(np.column_stack([y1, y2]), det_order=0, k_ar_diff=k)
        return float(r.lr1[0]), float(r.cvt[0, 1])
    except Exception:
        return np.nan, np.nan


def engle_granger_pmax(y1, y2):
    """Plus grande p-valeur d'Engle-Granger entre les deux sens."""
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            p1 = coint(y1, y2, trend="c", maxlag=MAXLAG_EG, autolag="aic")[1]
            p2 = coint(y2, y1, trend="c", maxlag=MAXLAG_EG, autolag="aic")[1]
        return float(max(p1, p2))
    except Exception:
        return np.nan


def calibrer(n, reps, k, seed=2026):
    """Taux de rejet à 5 % sur des marches aléatoires indépendantes (devrait valoir ~5 %)."""
    rng = np.random.default_rng(seed)
    rj = re = 0
    for _ in range(reps):
        a = np.cumsum(rng.standard_normal(n))
        b = np.cumsum(rng.standard_normal(n))
        t, cv = johansen(a, b, k)
        rj += int(t > cv)
        re += int(engle_granger_pmax(a, b) < ALPHA)
    return 100 * rj / reps, 100 * re / reps


def main(racine=None, regle="principale", k=2, reps=500,
         echantillon="complet", observes=False):
    racine = Path(racine) if racine else Path(__file__).resolve().parents[2]
    panel = racine / "data" / "processed" / "panel_prix_4produits.csv"
    fichier_stat = racine / "reports" / f"stationnarite_{regle}" / "resultats_par_serie.csv"
    fichier_dist = racine / "data" / "processed" / "distances_marches.csv"
    for f in (fichier_stat, fichier_dist):
        if not f.exists():
            raise SystemExit(f"Fichier introuvable : {f} (lancer d'abord les étapes précédentes).")
    if observes:
        echantillon = "A"                      # mars 2022 n'a aucune observation
    nom = "cointegration" if k == 2 else f"cointegration_k{k}"
    if echantillon == "A":
        nom += "_A"
    if observes:
        nom += "_obs"
    sortie = regles.dossier_sortie(racine, nom, regle)

    P = regles.charger(panel, regle)
    if echantillon == "A":
        P = P[P["date"] >= DEBUT_A]
    colonne = "prix_oo" if observes else "prix"
    n_mois = P["date"].nunique()
    S = pd.read_csv(fichier_stat)
    D = pd.read_csv(fichier_dist, index_col=0)
    lignes, gardees = [], []
    for prod, Sp in S.groupby("produit"):
        classe = dict(zip(Sp["marche"], Sp["classe"]))
        large = sorted(m for m, c in classe.items() if c not in ("stationnaire", "constante"))
        lp = (np.log(P[P["produit"] == prod].pivot(index="date", columns="marche", values=colonne))
              .sort_index())
        total = len(large)
        large = [m for m in large if lp[m].notna().all()]
        gardees.append(f"{prod} {len(large)}/{total}")
        for m1, m2 in combinations(large, 2):
            y1, y2 = lp[m1].to_numpy(float), lp[m2].to_numpy(float)
            trace, cv = johansen(y1, y2, k)
            lignes.append(dict(
                produit=prod, marche_1=m1, marche_2=m2, distance_km=float(D.loc[m1, m2]),
                principale=int(classe[m1] == "racine_unitaire" and classe[m2] == "racine_unitaire"),
                trace=trace, cv95=cv, johansen_rejette=int(trace > cv),
                eg_pmax=engle_granger_pmax(y1, y2)))
    if not lignes:
        raise SystemExit("Aucune paire à tester. Séries gardées : " + ", ".join(gardees))
    R = pd.DataFrame(lignes)
    R["eg_rejette"] = (R["eg_pmax"] < ALPHA).astype(int)
    R["classe_km"] = pd.cut(R["distance_km"], bins=BINS_KM, labels=ETIQ_KM, right=False)
    R.drop(columns="classe_km").round(4).to_csv(sortie / "resultats_paires.csv", index=False)

    rap = [regles.decrire(P, regle),
           f"Échantillon : {echantillon}, {n_mois} mois, "
           f"{P['date'].min():%Y-%m} à {P['date'].max():%Y-%m} ; "
           f"{'prix observés seuls' if observes else 'série complète'}",
           "Séries gardées (sans mois manquant) / séries du jeu large : " + ", ".join(gardees),
           f"Spécification : Johansen (trace, constante, {k} différences retardées) en principal, "
           f"Engle-Granger (deux sens, p-valeur la plus grande) en robustesse, seuil {ALPHA:.0%}",
           f"Paires testées : {len(R)} (dont {int(R['principale'].sum())} dans le jeu principal)", ""]

    def resume(d):
        return d.groupby("produit").agg(
            paires=("johansen_rejette", "size"),
            johansen_pct=("johansen_rejette", lambda s: round(100 * s.mean(), 1)),
            eg_pct=("eg_rejette", lambda s: round(100 * s.mean(), 1)))

    rap += ["JEU PRINCIPAL (deux séries racine_unitaire) : part de paires cointégrées (%)",
            resume(R[R["principale"] == 1]).to_string(), "",
            "JEU LARGE (aucune série stationnaire) : part de paires cointégrées (%)",
            resume(R).to_string(), ""]
    Pp = R[R["principale"] == 1]
    for test, col in (("Johansen", "johansen_rejette"), ("Engle-Granger", "eg_rejette")):
        if Pp.empty:
            break
        t = (Pp.pivot_table(index="classe_km", columns="produit", values=col,
                            aggfunc="mean", observed=False) * 100).round(1)
        n = Pp.pivot_table(index="classe_km", columns="produit", values=col,
                           aggfunc="size", observed=False)
        rap += [f"Jeu principal, {test} : part cointégrée (%) selon la distance", t.to_string(),
                "nombre de paires :", n.to_string(), ""]
    fj, fe = calibrer(n_mois, reps, k)
    rap += [f"CALIBRATION : sur {reps} paires de marches aléatoires indépendantes de {n_mois} mois, "
            f"le test rejette à tort dans {fj:.1f} % des cas (Johansen) et {fe:.1f} % (Engle-Granger) ; "
            f"valeur attendue : {ALPHA:.0%}",
            f"Tests impossibles à calculer (Johansen) : {int(R['trace'].isna().sum())} ; "
            f"(Engle-Granger) : {int(R['eg_pmax'].isna().sum())}"]
    txt = "\n".join(rap)
    (sortie / "rapport_cointegration.txt").write_text(txt, encoding="utf-8")
    print(txt)
    print(f"\nFichiers écrits dans : {sortie}")
    return txt


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--regle", default="principale", choices=regles.REGLES + ("toutes",))
    ap.add_argument("--retards", type=int, default=2, help="différences retardées de Johansen")
    ap.add_argument("--echantillon", default="complet", choices=("complet", "A"))
    ap.add_argument("--observes", action="store_true", help="prix observés seuls (impose A)")
    ap.add_argument("--racine", default=None, help="racine du projet (par défaut : auto)")
    a = ap.parse_args()
    for r in (regles.REGLES if a.regle == "toutes" else (a.regle,)):
        main(a.racine, r, a.retards, echantillon=a.echantillon, observes=a.observes)

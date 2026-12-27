"""Stationnarité des séries de prix (WP1, étape 4) : tests ADF et KPSS.

Usage (depuis la racine du projet) :
    python src/agrovoix/stationnarite.py --regle principale
    python src/agrovoix/stationnarite.py --regle toutes            # les 3 règles d'un coup
    python src/agrovoix/stationnarite.py --regle principale --deterministe c
Entrée  : data/processed/panel_prix_4produits.csv (panel v3)
Sorties : reports/stationnarite_<regle>/   (ou stationnarite_c_<regle> avec --deterministe c)

SPÉCIFICATION (fixée dans le journal AVANT de voir les résultats) :
  - série = log du prix mensuel, série COMPLÈTE de la règle choisie (regles.py),
    soit 81 mois par série ; mars 2022 est comblé par c_ ;
  - ADF avec constante et tendance (« ct »), retards choisis par AIC, maximum 6 ;
    hypothèse nulle : racine unitaire ;
  - KPSS avec constante et tendance, retards « auto » ; hypothèse nulle : stationnarité ;
  - seuil 5 % pour les deux ;
  - classement : stationnaire (ADF rejette, KPSS ne rejette pas) ; racine_unitaire
    (ADF ne rejette pas, KPSS rejette) ; contradictoire (les deux rejettent) ;
    indetermine (aucun ne rejette : peu de puissance) ;
  - ADF sur la différence première (constante) pour vérifier que la série est I(1) ;
  - part_fige6 : part des prix observés de la série qui sont « figés » (>= 6 mois
    identiques), pour relier plus tard les résultats aux prix figés.
Pas de test de panel ici : les marchés sont très corrélés, or les tests de panel
usuels supposent l'indépendance entre unités.
Descriptif seulement : ce script ne conclut pas sur l'intégration des marchés.
"""
import argparse
import warnings
from pathlib import Path
import numpy as np
import pandas as pd
from statsmodels.tsa.stattools import adfuller, kpss

import regles

ALPHA = 0.05
MAXLAG = 6


def classer(adf_p, kpss_p):
    a, k = adf_p < ALPHA, kpss_p < ALPHA
    if a and not k:
        return "stationnaire"
    if k and not a:
        return "racine_unitaire"
    if a and k:
        return "contradictoire"
    return "indetermine"


def _adf(y, det):
    """ADF (statsmodels) en masquant l'avertissement de changement futur de format de sortie."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", FutureWarning)
        r = adfuller(y, regression=det, maxlag=MAXLAG, autolag="AIC")
    return r[0], r[1], r[2]


def tester_serie(y, det):
    """ADF + KPSS sur un vecteur numpy. Une série constante est signalée, pas testée."""
    res = {"n": len(y)}
    if np.ptp(y) == 0:
        res["classe"] = "constante"
        return res
    adf = _adf(y, det)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")           # p-valeurs KPSS bornées entre 0,01 et 0,1
        k = kpss(y, regression=det, nlags="auto")
    d = np.diff(y)
    res.update(adf_stat=adf[0], adf_p=adf[1], adf_retards=adf[2],
               kpss_stat=k[0], kpss_p=k[1])
    res["adf_diff_p"] = (np.nan if np.ptp(d) == 0
                         else _adf(d, "c")[1])
    res["classe"] = classer(res["adf_p"], res["kpss_p"])
    return res


def main(racine=None, regle="principale", det="ct"):
    racine = Path(racine) if racine else Path(__file__).resolve().parents[2]
    panel = racine / "data" / "processed" / "panel_prix_4produits.csv"
    nom = "stationnarite" if det == "ct" else f"stationnarite_{det}"
    sortie = regles.dossier_sortie(racine, nom, regle)

    P = regles.charger(panel, regle)
    fige = (P[P["observe"] == 1].groupby(["produit", "marche"])["fige6"].mean()
            if "fige6" in P.columns else None)
    lignes = []
    for (prod, mk), g in P.sort_values("date").groupby(["produit", "marche"]):
        y = np.log(g["prix"].to_numpy(dtype=float))
        r = tester_serie(y, det)
        r.update(produit=prod, marche=mk)
        r["part_fige6"] = float(fige.get((prod, mk), np.nan)) if fige is not None else np.nan
        lignes.append(r)
    R = pd.DataFrame(lignes)
    cols = ["produit", "marche", "n", "adf_stat", "adf_p", "adf_retards", "kpss_stat",
            "kpss_p", "adf_diff_p", "classe", "part_fige6"]
    R = R.reindex(columns=cols)
    R.round(4).to_csv(sortie / "resultats_par_serie.csv", index=False)

    spec = "constante et tendance" if det == "ct" else "constante seule"
    rap = [regles.decrire(P, regle),
           f"Spécification : log du prix (série complète), ADF et KPSS avec {spec}, "
           f"retards ADF par AIC (max {MAXLAG}), seuil {ALPHA:.0%}",
           f"Séries testées : {len(R)} ({R['produit'].nunique()} produits), "
           f"{int(R['n'].min())} à {int(R['n'].max())} mois", ""]
    ok = R[R["classe"] != "constante"]
    rap.append("Classement des séries en niveau, par produit :")
    rap.append(pd.crosstab(R["produit"], R["classe"]).to_string())
    rap += ["", "Part des séries où chaque test rejette son hypothèse nulle (%) :"]
    t = pd.DataFrame({
        "ADF rejette (racine unitaire)": ok.groupby("produit")["adf_p"].apply(lambda s: 100 * (s < ALPHA).mean()),
        "KPSS rejette (stationnarité)": ok.groupby("produit")["kpss_p"].apply(lambda s: 100 * (s < ALPHA).mean())})
    rap.append(t.round(1).to_string())
    ru = ok[ok["classe"] == "racine_unitaire"]
    rap += ["", f"Séries classées racine_unitaire : {len(ru)} ; parmi elles, différence première "
                f"stationnaire (ADF p < {ALPHA}) : {int((ru['adf_diff_p'] < ALPHA).sum())}"]
    rap += ["", "p-valeur ADF médiane par produit :",
            ok.groupby("produit")["adf_p"].median().round(3).to_string()]
    txt = "\n".join(rap)
    (sortie / "rapport_stationnarite.txt").write_text(txt, encoding="utf-8")
    print(txt)
    print(f"\nFichiers écrits dans : {sortie}")
    return txt


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--regle", default="principale", choices=regles.REGLES + ("toutes",))
    ap.add_argument("--deterministe", default="ct", choices=("ct", "c"))
    ap.add_argument("--racine", default=None, help="racine du projet (par défaut : auto)")
    a = ap.parse_args()
    for r in (regles.REGLES if a.regle == "toutes" else (a.regle,)):
        main(a.racine, r, a.deterministe)

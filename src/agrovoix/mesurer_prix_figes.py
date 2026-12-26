"""Mesure des prix « figés » : valeurs observées identiques sur plusieurs mois.

Usage (depuis la racine du projet) :
    python src/agrovoix/mesurer_prix_figes.py --regle principale
    python src/agrovoix/mesurer_prix_figes.py --regle stricte
    python src/agrovoix/mesurer_prix_figes.py --regle sans_filtre
Entrée  : data/processed/panel_prix_4produits.csv (panel v3)
Sorties : reports/figes_<regle>/

Règles de filtrage : voir regles.py et le journal du 2026-12-23. Ici, les prix
« observés » sont ceux retenus par la règle (colonne prix_oo).

Définition : une séquence = mois consécutifs d'un même marché et produit où le
prix observé est strictement identique. Un prix est « figé » s'il appartient à
une séquence d'au moins K mois (K = 3 puis 6). Les mois non observés (vides)
interrompent la séquence.
Changement par rapport à la version précédente : la longueur de séquence vient
du panel (colonne seq_len, calculée sur tout l'historique depuis 2007), et non
plus recalculée à partir de 2020. Les séquences qui commencent avant 2020-02 ne
sont donc plus tronquées : de petits écarts avec l'ancien rapport (reports/figes)
viennent de cette méthode, pas de la règle de filtrage.
Test : la dispersion centrée entre marchés (écart-type du log-prix moins la
moyenne de chaque marché), recalculée sans les prix figés (K = 6), baisse-t-elle
en 2026 ?
"""
import argparse
from pathlib import Path
import numpy as np
import pandas as pd

import regles


def main(racine=None, regle="principale"):
    racine = Path(racine) if racine else Path(__file__).resolve().parents[2]
    panel = racine / "data" / "processed" / "panel_prix_4produits.csv"
    sortie = regles.dossier_sortie(racine, "figes", regle)

    P = regles.charger(panel, regle)
    if "seq_len" not in P.columns:
        raise SystemExit("Colonne seq_len absente du panel : relancer construire_panel.py (version 3).")
    P["annee"] = P["date"].dt.year
    P["long_seq"] = P["seq_len"].where(P["prix_oo"].notna())
    obs = P[P["prix_oo"].notna()]
    rap = [regles.decrire(P, regle), ""]

    rap.append("== PART DES PRIX OBSERVÉS FIGÉS (séquence >= K mois identiques) ==")
    for k in (3, 6):
        t = (obs.assign(fige=obs["long_seq"] >= k)
                .pivot_table(index="annee", columns="produit", values="fige", aggfunc="mean") * 100).round(1)
        rap.append(f"\nK = {k} (en %) :\n{t.to_string()}")
    rap.append("\nSéquence la plus longue par produit (mois) : "
               + ", ".join(f"{p} {int(v)}" for p, v in obs.groupby("produit")["long_seq"].max().items()))

    fige6 = obs.assign(fige=obs["long_seq"] >= 6)
    top = (fige6[fige6["date"] >= "2025-01-01"].groupby(["produit", "marche"])["fige"]
           .mean().mul(100).round(0).sort_values(ascending=False).head(15))
    rap.append("\n15 couples les plus figés en 2025-2026 (% des mois, K = 6) :\n" + top.to_string())
    top.to_csv(sortie / "couples_les_plus_figes_2025_2026.csv")

    rap.append("\n== TEST : dispersion centrée, tous prix observés vs sans prix figés (K=6) ==")
    res = []
    for nom, x in P.groupby("produit"):
        for etiq, masque in (("tous_observes", x["prix_oo"].notna()),
                             ("sans_figes", x["prix_oo"].notna() & ~(x["long_seq"] >= 6))):
            y = x.assign(v=x["prix_oo"].where(masque))
            lp = np.log(y.pivot(index="date", columns="marche", values="v"))
            d = (lp - lp.mean()).std(axis=1, ddof=1)
            res.append(d.groupby(d.index.year).mean().rename((nom, etiq)))
    R = pd.concat(res, axis=1).round(3)
    R.columns.names = ["produit", "variante"]
    rap.append(R.to_string())
    R.to_csv(sortie / "dispersion_avec_sans_figes.csv")

    txt = "\n".join(rap)
    (sortie / "rapport_figes.txt").write_text(txt, encoding="utf-8")
    print(txt)
    print(f"\nFichiers écrits dans : {sortie}")
    return txt


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--regle", default="principale", choices=regles.REGLES)
    ap.add_argument("--racine", default=None, help="racine du projet (par défaut : auto)")
    a = ap.parse_args()
    main(a.racine, a.regle)

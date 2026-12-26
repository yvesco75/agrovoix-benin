"""Inspection de couples marché-produit atypiques (2020-2026).

Usage (depuis la racine du projet) :
    python src/agrovoix/inspecter_marches.py --regle principale
Entrée  : data/processed/panel_prix_4produits.csv (panel v3)
Sorties : reports/inspection_<regle>/ (figure, CSV, court rapport)

Pour chaque couple : prix du marché (FCFA/kg) contre prix médian des autres
marchés. Règles de filtrage : voir regles.py et le journal du 2026-12-23.
  - ligne bleue : prix de la règle (observé retenu, sinon c_)
  - croix noires : mois NON observés (estimés)
  - ronds rouges : valeurs observées ÉCARTÉES par la règle (valeur observée tracée)
  - losanges orange : valeurs « incertain » conservées par la règle
Sans filtre, rien n'est écarté. Avec les 9 couples actuels, les trois règles
donnent normalement le même graphique : le rapport indique combien de valeurs
sont écartées dans ces couples, à vérifier.
"""
import argparse
from pathlib import Path
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

import regles

COUPLES = [("Maïs", "Tatonnoukon"), ("Maïs", "Savalou"), ("Maïs", "Bembèrèkè"),
           ("Gari", "Djougou"), ("Gari", "Savalou"), ("Gari", "Karimama"),
           ("Riz", "Savalou"), ("Riz", "Dogbo"), ("Haricots", "Dogbo")]


def main(racine=None, regle="principale"):
    racine = Path(racine) if racine else Path(__file__).resolve().parents[2]
    panel = racine / "data" / "processed" / "panel_prix_4produits.csv"
    sortie = regles.dossier_sortie(racine, "inspection", regle)

    P = regles.charger(panel, regle)
    P["ecarte"] = ((P["observe"] == 1) & P["prix_oo"].isna()).astype(int)
    fig, axes = plt.subplots(3, 3, figsize=(15, 11), sharex=True)
    sorties = []
    for ax, (prod, mk) in zip(axes.flat, COUPLES):
        x = P[P["produit"] == prod]
        mediane = x[x["marche"] != mk].groupby("date")["prix"].median()
        m = x[x["marche"] == mk].set_index("date").sort_index()
        if m.empty:
            ax.set_title(f"{prod} / {mk} : introuvable")
            continue
        ax.plot(m["prix"], lw=1.6, label=mk)
        ax.plot(mediane, lw=1.2, ls="--", color="gray", label="médiane des autres")
        ne = m[m["observe"] == 0]
        ax.scatter(ne.index, ne["prix"], marker="x", color="k", s=25, zorder=3, label="non observé")
        ec = m[m["ecarte"] == 1]
        ax.scatter(ec.index, ec["prix_obs"], facecolors="none", edgecolors="red", s=60,
                   zorder=4, label="écarté par la règle")
        inc = m[(m["incertain_manuel"] == 1) & (m["ecarte"] == 0)]
        ax.scatter(inc.index, inc["prix_obs"], marker="D", color="orange", s=30,
                   zorder=4, label="incertain (gardé)")
        ax.set_title(f"{prod} / {mk} [{regle}]", fontsize=10)
        ax.legend(fontsize=7)
        out = pd.DataFrame({"prix_marche": m["prix"], "mediane_autres": mediane,
                            "observe": m["observe"], "ecarte": m["ecarte"],
                            "incertain_manuel": m["incertain_manuel"]})
        out.insert(0, "marche", mk)
        out.insert(0, "produit", prod)
        sorties.append(out.reset_index())
    fig.tight_layout()
    fig.savefig(sortie / "marches_atypiques.png", dpi=150)
    plt.close(fig)
    if sorties:
        S = pd.concat(sorties)
        S.to_csv(sortie / "series_inspectees.csv", index=False)
        n_ec = int(S["ecarte"].sum())
        n_inc = int(((S["incertain_manuel"] == 1) & (S["ecarte"] == 0)).sum())
    else:
        n_ec = n_inc = 0
    txt = "\n".join([regles.decrire(P, regle),
                     f"Couples tracés : {len(sorties)} sur {len(COUPLES)}",
                     f"Dans ces couples : valeurs écartées par la règle : {n_ec} ; "
                     f"valeurs incertaines conservées : {n_inc}"])
    (sortie / "rapport_inspection.txt").write_text(txt, encoding="utf-8")
    print(txt)
    print(f"\nFichiers écrits dans : {sortie}")
    return txt


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--regle", default="principale", choices=regles.REGLES)
    ap.add_argument("--racine", default=None, help="racine du projet (par défaut : auto)")
    a = ap.parse_args()
    main(a.racine, a.regle)

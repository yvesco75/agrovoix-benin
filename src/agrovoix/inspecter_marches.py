"""Inspection de couples marché-produit atypiques en 2026.

Usage : python src/agrovoix/inspecter_marches.py
Sorties : reports/inspection/ (figure + CSV)

Pour chaque couple : prix du marché (FCFA/kg) contre prix médian des autres
marchés, 2020-2026. Les croix marquent les mois NON observés (estimés) et
les ronds rouges les valeurs hors seuil [0,5 ; 2].
Prix = variante principale (observé si observé et hors_moyen==0, sinon c_).
"""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

RACINE = Path(__file__).resolve().parents[2]
PANEL = RACINE / "data" / "processed" / "panel_prix_4produits.csv"
SORTIE = RACINE / "reports" / "inspection"
SORTIE.mkdir(parents=True, exist_ok=True)

COUPLES = [("Maïs", "Tatonnoukon"), ("Maïs", "Savalou"), ("Maïs", "Bembèrèkè"),
           ("Gari", "Djougou"), ("Gari", "Savalou"), ("Gari", "Karimama"),
           ("Riz", "Savalou"), ("Riz", "Dogbo"), ("Haricots", "Dogbo")]


def main():
    P = pd.read_csv(PANEL, parse_dates=["date"])
    b = (P["observe"] == 1) & (P["hors_moyen"] == 0)
    P["prix"] = np.where(b, P["prix_obs"], P["prix_c"])
    fig, axes = plt.subplots(3, 3, figsize=(15, 11), sharex=True)
    sorties = []
    for ax, (prod, mk) in zip(axes.flat, COUPLES):
        x = P[P["produit"] == prod]
        mediane = x[x["marche"] != mk].groupby("date")["prix"].median()
        m = x[x["marche"] == mk].set_index("date").sort_index()
        if m.empty:
            ax.set_title(f"{prod} / {mk} : introuvable"); continue
        ax.plot(m["prix"], lw=1.6, label=mk)
        ax.plot(mediane, lw=1.2, ls="--", color="gray", label="médiane des autres")
        ne = m[m["observe"] == 0]
        ax.scatter(ne.index, ne["prix"], marker="x", color="k", s=25, zorder=3, label="non observé")
        hs = m[m["hors_moyen"] == 1]
        ax.scatter(hs.index, hs["prix_obs"], color="red", s=30, zorder=3, label="hors seuil (observé)")
        ax.set_title(f"{prod} / {mk}", fontsize=10)
        ax.legend(fontsize=7)
        out = pd.DataFrame({"prix_marche": m["prix"], "mediane_autres": mediane,
                            "observe": m["observe"], "hors_moyen": m["hors_moyen"]})
        out.insert(0, "marche", mk); out.insert(0, "produit", prod)
        sorties.append(out.reset_index())
    fig.tight_layout()
    fig.savefig(SORTIE / "marches_atypiques.png", dpi=150)
    if sorties:
        pd.concat(sorties).to_csv(SORTIE / "series_inspectees.csv", index=False)
    print(f"Écrit dans : {SORTIE}")


if __name__ == "__main__":
    main()

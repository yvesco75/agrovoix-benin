"""Exploration des prix : maïs, riz, gari, haricots (2020-01 -> 2026-10).

Usage : python src/agrovoix/explore_prix.py
Sorties : reports/exploration/

Conventions (voir journal des décisions) :
- 'observé' = colonne sans préfixe (hypothèse H1, à confirmer)
- 'complet' = colonne c_<produit> (clôture estimée ; égale à l'observé quand il existe)
- 'Market Average' est exclu ; novembre 2026 est exclu (mois non documenté).
"""
from pathlib import Path
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

RACINE = Path(__file__).resolve().parents[2]
FICHIER = RACINE / "data" / "raw" / "BEN_RTFP_mkt_2007_2026-11-17.csv"
SORTIE = RACINE / "reports" / "exploration"
SORTIE.mkdir(parents=True, exist_ok=True)

PRODUITS = {"maize": "Maïs", "rice": "Riz (importé)",
            "cassava_meal": "Gari", "beans": "Haricots"}
DEBUT, FIN = "2020-01-01", "2026-10-01"


def main():
    df = pd.read_csv(FICHIER, parse_dates=["price_date"])
    df = df[(df["mkt_name"] != "Market Average")
            & (df["price_date"] >= DEBUT) & (df["price_date"] <= FIN)]
    n_mois = df["price_date"].nunique()
    rapport = [f"Période : {DEBUT[:7]} -> {FIN[:7]} ({n_mois} mois), "
               f"{df['mkt_name'].nunique()} marchés"]

    fig1, axes1 = plt.subplots(2, 2, figsize=(12, 8), sharex=True)
    fig2, axes2 = plt.subplots(2, 2, figsize=(12, 8), sharex=True)

    for ax1, ax2, (p, nom) in zip(axes1.flat, axes2.flat, PRODUITS.items()):
        obs = df.pivot(index="price_date", columns="mkt_name", values=p)
        comp = df.pivot(index="price_date", columns="mkt_name", values=f"c_{p}")

        # prix médian entre marchés : observé vs complet
        ax1.plot(comp.median(axis=1), label="complet (médiane)", lw=1.5)
        ax1.plot(obs.median(axis=1), label="observé (médiane)", lw=1, ls="--")
        ax1.set_title(f"{nom} : prix médian entre marchés (FCFA/kg)")
        ax1.legend(fontsize=8)

        # nombre de marchés observés chaque mois
        ax2.bar(obs.index, obs.notna().sum(axis=1), width=25)
        ax2.set_title(f"{nom} : nb de marchés observés par mois (sur 51)")

        # marchés avec peu d'observations
        part = obs.notna().mean().sort_values()
        part.round(3).to_csv(SORTIE / f"part_observee_par_marche_{p}.csv",
                             header=["part_observee"])
        bons = (part >= 0.8).sum()
        rapport.append(f"\n[{nom}] marchés avec >= 80 % de mois observés : "
                       f"{bons}/51 | médiane des prix observés : "
                       f"{obs.stack().median():.0f} FCFA/kg")
        rapport.append("  5 marchés les moins observés : "
                       + ", ".join(f"{k} ({v:.0%})" for k, v in part.head(5).items()))

        # écart observé vs complet
        ecart = (comp - obs).abs().stack()
        rapport.append(f"  |complet - observé| : max {ecart.max():.2f}, "
                       f"part > 1 FCFA : {(ecart > 1).mean():.1%}")

    for f, nom in ((fig1, "prix_medians"), (fig2, "marches_observes")):
        f.tight_layout()
        f.savefig(SORTIE / f"{nom}.png", dpi=150)

    texte = "\n".join(rapport)
    (SORTIE / "rapport_exploration.txt").write_text(texte, encoding="utf-8")
    print(texte)
    print(f"\nFichiers écrits dans : {SORTIE}")


if __name__ == "__main__":
    main()

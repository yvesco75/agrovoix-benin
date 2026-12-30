"""Analyse descriptive des chocs (WP1, étape 3).

Par produit et par mois :
  - variation sur 12 mois du prix de chaque marché, puis médiane des marchés ;
  - dispersion entre marchés : coefficient de variation (écart-type / moyenne).
Descriptif seulement : aucune cause n'est testée.

Lancement (depuis la racine) : python src/agrovoix/chocs.py
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from regles import REGLES, charger, decrire, dossier_sortie

PANEL = "data/processed/panel_prix_4produits.csv"


def mensuel(P, col):
    """Une ligne par produit et mois, pour la colonne de prix col."""
    lignes = []
    for produit, g in P.groupby("produit"):
        M = g.pivot(index="date", columns="marche", values=col).sort_index()
        M = M.asfreq("MS")  # garantit que décaler de 12 lignes = 12 mois
        var = (M / M.shift(12) - 1) * 100
        lignes.append(pd.DataFrame({
            "produit": produit, "date": M.index,
            "variation_12m_pct": var.median(axis=1).values,
            "marches_variation": var.count(axis=1).values,
            "dispersion_cv": (M.std(axis=1) / M.mean(axis=1)).values,
            "marches_dispersion": M.count(axis=1).values}))
    return pd.concat(lignes, ignore_index=True)


def annuel(T):
    T = T.assign(annee=T["date"].dt.year)
    A = T.groupby(["produit", "annee"]).agg(
        mois=("dispersion_cv", "count"),
        mois_avec_variation=("variation_12m_pct", "count"),
        variation_moyenne_pct=("variation_12m_pct", "mean"),
        variation_min_pct=("variation_12m_pct", "min"),
        variation_max_pct=("variation_12m_pct", "max"),
        dispersion_moyenne=("dispersion_cv", "mean"))
    return A.round({"variation_moyenne_pct": 1, "variation_min_pct": 1,
                    "variation_max_pct": 1, "dispersion_moyenne": 3})


def figure(T, chemin):
    fig, axes = plt.subplots(2, 1, figsize=(10, 7), sharex=True)
    for produit, g in T.groupby("produit"):
        axes[0].plot(g["date"], g["variation_12m_pct"], label=produit)
        axes[1].plot(g["date"], g["dispersion_cv"], label=produit)
    axes[0].axhline(0, color="grey", linewidth=0.8)
    axes[0].set_title("Variation sur 12 mois (%), marché médian")
    axes[1].set_title("Dispersion entre marchés (coefficient de variation)")
    axes[0].legend()
    fig.tight_layout()
    fig.savefig(chemin, dpi=120)
    plt.close(fig)


def main():
    for regle in REGLES:
        P = charger(PANEL, regle)
        d = dossier_sortie(".", "chocs", regle)
        texte = [decrire(P, regle), "Mars 2022 : aucune observation (estimé en série complète).",
                 "2020 : panel à partir de février, aucune variation sur 12 mois."]
        for col, nom in (("prix", "serie_complete"), ("prix_oo", "observes_seuls")):
            T = mensuel(P, col)
            T.to_csv(d / f"mensuel_{nom}.csv", index=False, encoding="utf-8-sig")
            texte += ["", f"=== {nom} : par produit et année ===", annuel(T).to_string()]
            if col == "prix":
                figure(T, d / "chocs.png")
        (d / "rapport_chocs.txt").write_text("\n".join(texte), encoding="utf-8")
        if regle == "principale":
            print("\n".join(texte))
        print(f"Fichiers écrits dans : {d}")


if __name__ == "__main__":
    main()

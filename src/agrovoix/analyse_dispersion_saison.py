"""Analyse 1 : dispersion des prix entre marchés et saisonnalité.

Usage (depuis la racine du projet) :
    python src/agrovoix/analyse_dispersion_saison.py --regle principale
    python src/agrovoix/analyse_dispersion_saison.py --regle stricte
    python src/agrovoix/analyse_dispersion_saison.py --regle sans_filtre
Entrée  : data/processed/panel_prix_4produits.csv (panel v3)
Sorties : reports/analyse1_<regle>/

Règles de filtrage : voir regles.py et le journal du 2026-12-23.
Deux séries : « complet » (observé retenu, sinon c_) et « observé » (observés
retenus seuls, le reste vide).

1) Dispersion = écart-type, entre marchés, du logarithme du prix, mois par mois
   (en gros : écart relatif entre marchés ; 0,10 ~ 10 %).
   - brute : inclut les écarts permanents entre marchés (transport, région).
   - centrée : on retire la moyenne de chaque marché sur la période, il reste
     les écarts qui changent dans le temps (c'est la mesure de convergence).
2) Saisonnalité = écart du prix médian national à sa moyenne mobile centrée
   sur 12 mois (2x12), moyenné par mois du calendrier. Résultat en % (log x 100).
Descriptif seulement : aucune inférence ici.
"""
import argparse
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

import regles

MOIS = ["Jan", "Fév", "Mar", "Avr", "Mai", "Juin", "Juil", "Août", "Sep", "Oct", "Nov", "Déc"]


def pente_par_an(serie):
    s = serie.dropna()
    t = (s.index - s.index[0]).days / 365.25
    return np.polyfit(t, s.values, 1)[0]


def main(racine=None, regle="principale"):
    racine = Path(racine) if racine else Path(__file__).resolve().parents[2]
    panel = racine / "data" / "processed" / "panel_prix_4produits.csv"
    SORTIE = regles.dossier_sortie(racine, "analyse1", regle)

    P = regles.charger(panel, regle)
    produits = list(P["produit"].unique())
    rap = [regles.decrire(P, regle),
           f"Panel : {P['marche'].nunique()} marchés, {P['date'].nunique()} mois, "
           f"{P['date'].min():%Y-%m} -> {P['date'].max():%Y-%m}"]

    # ---------- 1. Dispersion ----------
    disp = {}
    for nom in produits:
        x = P[P["produit"] == nom]
        for var, col in (("complet", "prix"), ("observe", "prix_oo")):
            lp = np.log(x.pivot(index="date", columns="marche", values=col))
            disp[(nom, var, "brute")] = lp.std(axis=1, ddof=1)
            disp[(nom, var, "centree")] = (lp - lp.mean()).std(axis=1, ddof=1)
    D = pd.DataFrame(disp)
    D.columns.names = ["produit", "variante", "mesure"]
    D.to_csv(SORTIE / "dispersion_mensuelle.csv")

    rap.append("\n== 1. DISPERSION entre marchés (écart-type du log-prix) ==")
    lignes = []
    for nom in produits:
        for mes in ("brute", "centree"):
            s = D[(nom, "complet", mes)]
            s_oo = D[(nom, "observe", mes)]
            lignes.append({"produit": nom, "mesure": mes,
                           "moy_2020-21": round(s[:"2021-12-31"].mean(), 4),
                           "moy_2025-26": round(s["2025-01-01":].mean(), 4),
                           "pente_par_an": round(pente_par_an(s), 4),
                           "pente_obs_seuls": round(pente_par_an(s_oo), 4),
                           "max": round(s.max(), 3), "mois_du_max": f"{s.idxmax():%Y-%m}"})
    T = pd.DataFrame(lignes)
    T.to_csv(SORTIE / "dispersion_resume.csv", index=False)
    rap.append(T.to_string(index=False))

    for mes, titre in (("brute", "brute (écarts permanents inclus)"),
                       ("centree", "centrée (écarts permanents retirés)")):
        fig, axes = plt.subplots(2, 2, figsize=(12, 8), sharex=True)
        for ax, nom in zip(axes.flat, produits):
            c = D[(nom, "complet", mes)]
            ax.plot(c, lw=0.8, alpha=.6, label="mensuel")
            ax.plot(c.rolling(12, min_periods=6).mean(), lw=2, label="moyenne 12 mois")
            ax.plot(D[(nom, "observe", mes)].rolling(12, min_periods=6).mean(),
                    lw=1.2, ls="--", label="12 mois, observés seuls")
            ax.set_title(f"{nom} : dispersion {titre} [{regle}]", fontsize=10)
            ax.legend(fontsize=7)
        fig.tight_layout()
        fig.savefig(SORTIE / f"dispersion_{mes}.png", dpi=150)
        plt.close(fig)

    # ---------- 2. Saisonnalité ----------
    rap.append("\n== 2. SAISONNALITÉ (écart en % à la moyenne mobile 12 mois, prix médian national) ==")
    fig, axes = plt.subplots(2, 2, figsize=(12, 8), sharex=True)
    saison = {}
    for ax, nom in zip(axes.flat, produits):
        x = P[P["produit"] == nom]
        s = np.log(x.pivot(index="date", columns="marche", values="prix").median(axis=1))
        ma = s.rolling(12).mean().rolling(2).mean().shift(-6)
        e = (s - ma).dropna() * 100
        g = e.groupby(e.index.month)
        m, sd, n = g.mean(), g.std(), g.count()
        saison[nom] = pd.DataFrame({"moyenne_%": m.round(1), "ecart_type_%": sd.round(1), "n_annees": n})
        ax.bar(range(1, 13), m.reindex(range(1, 13)).values,
               yerr=sd.reindex(range(1, 13)).values, capsize=2)
        ax.set_xticks(range(1, 13)); ax.set_xticklabels(MOIS, fontsize=8)
        ax.axhline(0, color="k", lw=.5)
        ax.set_title(f"{nom} : indice saisonnier [{regle}] (barres = écart-type entre années)", fontsize=10)
        top, bas = m.idxmax(), m.idxmin()
        rap.append(f"{nom}: plus haut en {MOIS[top-1]} ({m[top]:+.1f} %), "
                   f"plus bas en {MOIS[bas-1]} ({m[bas]:+.1f} %) ; "
                   f"amplitude {m.max()-m.min():.1f} pts ; écart-type typique entre années {sd.mean():.1f} pts ; "
                   f"{int(n.min())}-{int(n.max())} années par mois")
    pd.concat(saison, axis=1).to_csv(SORTIE / "saisonnalite.csv")
    fig.tight_layout()
    fig.savefig(SORTIE / "saisonnalite.png", dpi=150)
    plt.close(fig)

    txt = "\n".join(rap)
    (SORTIE / "rapport_analyse1.txt").write_text(txt, encoding="utf-8")
    print(txt)
    print(f"\nFichiers écrits dans : {SORTIE}")
    return txt


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--regle", default="principale", choices=regles.REGLES)
    ap.add_argument("--racine", default=None, help="racine du projet (par défaut : auto)")
    a = ap.parse_args()
    main(a.racine, a.regle)

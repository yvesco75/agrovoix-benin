"""Mesure des prix « figés » : valeurs observées identiques sur plusieurs mois.

Usage : python src/agrovoix/mesurer_prix_figes.py
Sorties : reports/figes/

Définition : une séquence = mois consécutifs d'un même marché et produit où
prix_obs est strictement identique. Un prix est « figé » s'il appartient à une
séquence d'au moins K mois (K = 3 puis 6). Les mois non observés (vides)
interrompent la séquence.
Test : la dispersion centrée entre marchés (écart-type du log-prix moins la
moyenne de chaque marché), recalculée sans les prix figés (K = 6), baisse-t-elle
en 2026 ?
"""
from pathlib import Path
import numpy as np
import pandas as pd

RACINE = Path(__file__).resolve().parents[2]
PANEL = RACINE / "data" / "processed" / "panel_prix_4produits.csv"
SORTIE = RACINE / "reports" / "figes"
SORTIE.mkdir(parents=True, exist_ok=True)


def longueur_sequences(df):
    df = df.sort_values(["produit", "marche", "date"]).copy()
    g = df.groupby(["produit", "marche"])
    nouveau = df["prix_obs"].ne(g["prix_obs"].shift()) | df["prix_obs"].isna()
    df["seq"] = nouveau.groupby([df["produit"], df["marche"]]).cumsum()
    df["long_seq"] = df.groupby(["produit", "marche", "seq"])["prix_obs"].transform("size")
    df.loc[df["prix_obs"].isna(), "long_seq"] = np.nan
    return df


def main():
    P = pd.read_csv(PANEL, parse_dates=["date"])
    P = longueur_sequences(P)
    P["annee"] = P["date"].dt.year
    obs = P[P["prix_obs"].notna()]
    rap = []

    rap.append("== PART DES PRIX OBSERVÉS FIGÉS (séquence >= K mois identiques) ==")
    for k in (3, 6):
        t = (obs.assign(fige=obs["long_seq"] >= k)
                .pivot_table(index="annee", columns="produit", values="fige", aggfunc="mean") * 100).round(1)
        rap.append(f"\nK = {k} (en %) :\n{t.to_string()}")
    rap.append("\nSéquence la plus longue par produit (mois) : "
               + ", ".join(f"{p} {int(v)}" for p, v in obs.groupby('produit')['long_seq'].max().items()))

    fige6 = obs.assign(fige=obs["long_seq"] >= 6)
    top = (fige6[fige6["date"] >= "2025-01-01"].groupby(["produit", "marche"])["fige"]
           .mean().mul(100).round(0).sort_values(ascending=False).head(15))
    rap.append("\n15 couples les plus figés en 2025-2026 (% des mois, K = 6) :\n" + top.to_string())
    top.to_csv(SORTIE / "couples_les_plus_figes_2025_2026.csv")

    rap.append("\n== TEST : dispersion centrée, tous prix observés vs sans prix figés (K=6) ==")
    res = []
    for nom, x in P.groupby("produit"):
        for etiq, masque in (("tous_observes", x["prix_obs"].notna()),
                             ("sans_figes", x["prix_obs"].notna() & ~(x["long_seq"] >= 6))):
            y = x.assign(v=x["prix_obs"].where(masque))
            lp = np.log(y.pivot(index="date", columns="marche", values="v"))
            d = (lp - lp.mean()).std(axis=1, ddof=1)
            res.append(d.groupby(d.index.year).mean().rename((nom, etiq)))
    R = pd.concat(res, axis=1).round(3)
    R.columns.names = ["produit", "variante"]
    rap.append(R.to_string())
    R.to_csv(SORTIE / "dispersion_avec_sans_figes.csv")

    txt = "\n".join(rap)
    (SORTIE / "rapport_figes.txt").write_text(txt, encoding="utf-8")
    print(txt)
    print(f"\nFichiers écrits dans : {SORTIE}")


if __name__ == "__main__":
    main()

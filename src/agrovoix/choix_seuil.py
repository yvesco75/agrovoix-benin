"""Aide au choix du seuil de détection des valeurs suspectes.

Rapport r = prix observé / clôture estimée (c_), pour maïs, riz, gari, haricots,
février 2020 -> octobre 2026, 51 marchés (hors 'Market Average').

Pour trois seuils, on compte les observations hors intervalle et on les classe :
- ISOLÉE      : les autres marchés, le même mois, ont un rapport médian proche
                de 1 (0,9 à 1,1) -> écart propre au marché (erreur de saisie
                probable, ou choc strictement local) ;
- GÉNÉRALE    : les autres marchés dévient aussi -> écart partagé (choc commun
                ou problème du modèle pour ce mois) ;
- RÉPÉTÉE     : le même marché est aussi hors intervalle le mois d'avant ou
                d'après (ex. 300 FCFA deux mois de suite).

Usage : python src/agrovoix/choix_seuil.py   -> reports/seuil/
"""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

RACINE = Path(__file__).resolve().parents[2]
FICHIER = RACINE / "data" / "raw" / "BEN_RTFP_mkt_2007_2026-11-17.csv"
SORTIE = RACINE / "reports" / "seuil"
SORTIE.mkdir(parents=True, exist_ok=True)

PRODUITS = {"maize": "Maïs", "rice": "Riz", "cassava_meal": "Gari", "beans": "Haricots"}
SEUILS = {"serré [0,67 ; 1,5]": (1 / 1.5, 1.5),
          "moyen [0,5 ; 2]": (0.5, 2.0),
          "large [0,33 ; 3]": (1 / 3, 3.0)}


def main():
    df = pd.read_csv(FICHIER, parse_dates=["price_date"])
    df = df[(df["mkt_name"] != "Market Average")
            & (df["price_date"] >= "2020-02-01") & (df["price_date"] <= "2026-10-01")]
    rapport = []
    tous = []
    for p, nom in PRODUITS.items():
        r = (df.pivot(index="price_date", columns="mkt_name", values=p)
             / df.pivot(index="price_date", columns="mkt_name", values=f"c_{p}"))
        # médiane des AUTRES marchés, mois par mois
        autres = pd.DataFrame({m: r.drop(columns=m).median(axis=1) for m in r.columns})
        autres.columns.name = "mkt_name"
        autres.index.name = "price_date"
        long = (r.stack().rename("ratio").reset_index()
                .merge(autres.stack().rename("med_autres").reset_index(),
                       on=["price_date", "mkt_name"]))
        long["produit"] = nom
        tous.append(long)

    L = pd.concat(tous, ignore_index=True)
    n_tot = len(L)
    egal1 = (L["ratio"].sub(1).abs() < 1e-6).mean()
    rapport.append(f"Observations comparables : {n_tot}")
    rapport.append(f"Part de rapports exactement égaux à 1 : {egal1:.1%}")
    q = L["ratio"].quantile([.001, .01, .05, .5, .95, .99, .999]).round(3)
    rapport.append("Quantiles du rapport (0,1 % ; 1 % ; 5 % ; 50 % ; 95 % ; 99 % ; 99,9 %) :")
    rapport.append("  " + " | ".join(f"{v}" for v in q.values))

    L = L.sort_values(["produit", "mkt_name", "price_date"])
    resume = []
    for nom_s, (lo, hi) in SEUILS.items():
        L["hors"] = (L["ratio"] < lo) | (L["ratio"] > hi)
        g = L.groupby(["produit", "mkt_name"])["hors"]
        L["repetee"] = L["hors"] & (g.shift(1, fill_value=False) | g.shift(-1, fill_value=False))
        L["isolee"] = L["hors"] & L["med_autres"].between(0.9, 1.1)
        f = L[L["hors"]]
        resume.append({
            "seuil": nom_s, "n_hors": len(f), "part_%": round(100 * len(f) / n_tot, 2),
            "trop_haut_%": round(100 * (f["ratio"] > 1).mean(), 1),
            "isolees_%": round(100 * f["isolee"].mean(), 1),
            "repetees_%": round(100 * f["repetee"].mean(), 1)})
        if nom_s.startswith("serré"):
            f.sort_values("ratio").to_csv(SORTIE / "observations_hors_seuil_serre.csv", index=False)
    S = pd.DataFrame(resume)
    S.to_csv(SORTIE / "resume_seuils.csv", index=False)
    rapport.append("\n" + S.to_string(index=False))

    # détail par produit et par année pour le seuil moyen
    lo, hi = SEUILS["moyen [0,5 ; 2]"]
    L["hors"] = (L["ratio"] < lo) | (L["ratio"] > hi)
    rapport.append("\nSeuil moyen : nombre hors intervalle par produit")
    rapport.append(L.groupby("produit")["hors"].sum().to_string())
    rapport.append("\nSeuil moyen : nombre hors intervalle par année")
    rapport.append(L.groupby(L["price_date"].dt.year)["hors"].sum().to_string())
    rapport.append("\nSeuil moyen : 10 marchés les plus touchés")
    rapport.append(L[L["hors"]].groupby("mkt_name").size().sort_values(ascending=False).head(10).to_string())

    # figure : répartition du log-rapport (hors rapports = 1)
    x = np.log(L.loc[(L["ratio"].sub(1).abs() > 1e-6), "ratio"])
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.hist(x.clip(-2, 2), bins=120)
    for lo_, hi_ in SEUILS.values():
        ax.axvline(np.log(lo_), color="r", lw=.7); ax.axvline(np.log(hi_), color="r", lw=.7)
    ax.set_title("Répartition de log(observé / estimé), hors rapports = 1 (traits : 3 seuils)")
    fig.tight_layout(); fig.savefig(SORTIE / "repartition_ratio.png", dpi=150)

    texte = "\n".join(rapport)
    (SORTIE / "rapport_seuil.txt").write_text(texte, encoding="utf-8")
    print(texte)
    print(f"\nFichiers écrits dans : {SORTIE}")


if __name__ == "__main__":
    main()

"""Distribution de trust dans le panel : aide à fixer (ou non) un seuil trust_.

Usage (depuis la racine du projet) :
    python src/agrovoix/distribution_trust.py
Entrée  : data/processed/panel_prix_4produits.csv
Sorties : reports/trust/rapport_trust.txt, reports/trust/trust_par_annee_produit.csv

Rappel de la documentation de la Banque mondiale : trust_ est un score de 1 à 10
qui juge la fiabilité du calcul d'INFLATION sur les 12 mois précédents (10 =
12 mois précédents entièrement observés ; moins de 6 = confiance extrêmement
faible). Il ne mesure pas directement la fiabilité d'un prix. Descriptif seulement :
ce script ne filtre rien et ne décide rien.
"""
import argparse
from pathlib import Path
import pandas as pd


def main(racine=None):
    racine = Path(racine) if racine else Path(__file__).resolve().parents[2]
    panel = racine / "data" / "processed" / "panel_prix_4produits.csv"
    sortie = racine / "reports" / "trust"
    sortie.mkdir(parents=True, exist_ok=True)

    P = pd.read_csv(panel, parse_dates=["date"])
    if "trust" not in P.columns:
        raise SystemExit("Colonne trust absente du panel.")
    t = P["trust"]
    P["annee"] = P["date"].dt.year
    rap = [f"Panel : {len(P)} lignes, trust renseigné sur {int(t.notna().sum())}",
           "", "Résumé de trust (toutes lignes) :", t.describe().round(2).to_string(),
           "", "Part des lignes sous chaque seuil (%) :"]
    for s in (6, 8, 9, 10):
        rap.append(f"  trust < {s} : {100 * (t < s).mean():.1f} %")
    rap.append(f"  trust = 10 : {100 * (t == 10).mean():.1f} %")

    par = P.pivot_table(index="annee", columns="produit", values="trust", aggfunc="mean").round(2)
    par.to_csv(sortie / "trust_par_annee_produit.csv")
    rap += ["", "trust moyen par année et produit :", par.to_string()]

    bas = P.assign(bas=(P["trust"] < 9)).pivot_table(
        index="annee", columns="produit", values="bas", aggfunc="mean").mul(100).round(1)
    rap += ["", "Part des lignes avec trust < 9, par année et produit (%) :", bas.to_string()]

    obs = P.groupby("observe")["trust"].agg(["count", "mean"]).round(2)
    obs["part_<8_%"] = P.groupby("observe")["trust"].apply(lambda s: round(100 * (s < 8).mean(), 1))
    rap += ["", "Selon que le prix du mois est observé (1) ou non (0) :", obs.to_string()]

    txt = "\n".join(rap)
    (sortie / "rapport_trust.txt").write_text(txt, encoding="utf-8")
    print(txt)
    print(f"\nFichiers écrits dans : {sortie}")
    return txt


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--racine", default=None, help="racine du projet (par défaut : auto)")
    main(ap.parse_args().racine)

"""Construit le panel propre (format long) : maïs, riz, gari, haricots.

Usage : python src/agrovoix/construire_panel.py
Sortie : data/processed/panel_prix_4produits.csv  (+ rapport dans reports/panel/)

Périmètre : février 2020 -> octobre 2026 (81 mois) ; 'Market Average' et
N'Dali (0 % observé sur 2020-2026) exclus. Aucune ligne n'est supprimée ni
modifiée : tout est conservé avec des indicateurs, et les variantes sont
des filtres choisis à l'étape d'analyse.

Colonnes :
  prix_c        clôture estimée c_ (= observé quand il existe, dans 91,7 % des cas)
  prix_obs      prix observé (colonne sans préfixe, hypothèse H1) ; vide si imputé
  observe       1 si prix_obs existe
  ratio         prix_obs / prix_c
  hors_moyen    1 si ratio hors [0,5 ; 2]       (échantillon principal : à mettre à vide)
  hors_serre    1 si ratio hors [0,67 ; 1,5]    (variante de robustesse)
  mois_sans_obs 1 si aucun marché n'est observé ce mois-là pour ce produit (mars 2022)
  trust         score de confiance trust_<produit> (1-10)
Variantes :
  PRINCIPALE : prix = prix_obs si observe==1 et hors_moyen==0, sinon prix_c
  SERRÉE     : idem avec hors_serre
  SANS FILTRE: prix = prix_obs si observe==1, sinon prix_c
  OBSERVÉS SEULS : lignes avec observe==1 et hors_moyen==0 (test de robustesse A)
"""
from pathlib import Path
import numpy as np
import pandas as pd

RACINE = Path(__file__).resolve().parents[2]
FICHIER = RACINE / "data" / "raw" / "BEN_RTFP_mkt_2007_2026-11-17.csv"
SORTIE = RACINE / "data" / "processed" / "panel_prix_4produits.csv"
RAPPORT = RACINE / "reports" / "panel"
SORTIE.parent.mkdir(parents=True, exist_ok=True)
RAPPORT.mkdir(parents=True, exist_ok=True)

PRODUITS = {"maize": "Maïs", "rice": "Riz", "cassava_meal": "Gari", "beans": "Haricots"}
EXCLUS = ["Market Average", "N'Dali"]
DEBUT, FIN = "2020-02-01", "2026-10-01"


def main():
    df = pd.read_csv(FICHIER, parse_dates=["price_date"])
    n0 = df["mkt_name"].nunique()
    df = df[~df["mkt_name"].isin(EXCLUS)
            & (df["price_date"] >= DEBUT) & (df["price_date"] <= FIN)]
    morceaux = []
    for p, nom in PRODUITS.items():
        x = df[["mkt_name", "adm1_name", "geo_id", "lat", "lon", "price_date",
                p, f"c_{p}", f"trust_{p}"]].copy()
        x.columns = ["marche", "departement", "geo_id", "lat", "lon", "date",
                     "prix_obs", "prix_c", "trust"]
        x.insert(0, "produit", nom)
        morceaux.append(x)
    P = pd.concat(morceaux, ignore_index=True)

    P["observe"] = P["prix_obs"].notna().astype(int)
    P["ratio"] = P["prix_obs"] / P["prix_c"]
    P["hors_moyen"] = ((P["ratio"] < 0.5) | (P["ratio"] > 2.0)).astype(int)
    P["hors_serre"] = ((P["ratio"] < 1 / 1.5) | (P["ratio"] > 1.5)).astype(int)
    nb = P.groupby(["produit", "date"])["observe"].transform("sum")
    P["mois_sans_obs"] = (nb == 0).astype(int)
    P = P.sort_values(["produit", "marche", "date"]).reset_index(drop=True)
    P.to_csv(SORTIE, index=False, encoding="utf-8")

    # --- contrôles ---
    r = []
    r.append(f"Marchés : {P['marche'].nunique()} (sur {n0 - 1} hors Market Average) ; "
             f"exclus : {EXCLUS}")
    r.append(f"Mois : {P['date'].nunique()} ({P['date'].min().date()} -> {P['date'].max().date()})")
    r.append(f"Lignes : {len(P)} | attendu {P['marche'].nunique()} x {P['date'].nunique()} x 4 = "
             f"{P['marche'].nunique() * P['date'].nunique() * 4}")
    r.append(f"Doublons (produit, marché, date) : {P.duplicated(['produit','marche','date']).sum()}")
    r.append(f"prix_c manquants : {P['prix_c'].isna().sum()}")
    r.append(f"Part observée : {P['observe'].mean():.1%}")
    r.append("Part observée par produit :\n" + (P.groupby('produit')['observe'].mean() * 100).round(1).to_string())
    r.append(f"hors_moyen : {P['hors_moyen'].sum()} | hors_serre : {P['hors_serre'].sum()}")
    ms = P[P["mois_sans_obs"] == 1]
    r.append("Mois sans observation : "
             + (", ".join(sorted({f"{a} {d:%Y-%m}" for a, d in zip(ms['produit'], ms['date'])})) or "aucun"))
    # longueur de la plus longue période continue observée (principale) par produit
    r.append("Cellules à remplir par c_ dans la variante PRINCIPALE (part) : "
             f"{((P['observe'] == 0) | (P['hors_moyen'] == 1)).mean():.1%}")
    txt = "\n".join(r)
    (RAPPORT / "rapport_panel.txt").write_text(txt, encoding="utf-8")
    print(txt)
    print(f"\nPanel écrit : {SORTIE}")


if __name__ == "__main__":
    main()
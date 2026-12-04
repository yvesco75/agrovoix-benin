"""Audit des données RTFP Bénin (Banque mondiale), version 2026-11-17.

Usage (depuis la racine du projet) :
    python src/agrovoix/audit_donnees.py

Sorties : tableaux CSV et figures dans reports/audit/.
Hypothèse H1 (à confirmer auprès de la Banque mondiale) : les colonnes sans
préfixe (maize, rice...) sont les prix OBSERVÉS en FCFA/kg ; vides = imputé.
"""
from pathlib import Path
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

RACINE = Path(__file__).resolve().parents[2]
FICHIER = RACINE / "data" / "raw" / "BEN_RTFP_mkt_2007_2026-11-17.csv"
SORTIE = RACINE / "reports" / "audit"
SORTIE.mkdir(parents=True, exist_ok=True)

PRODUITS = ["beans", "cassava_meal", "coconut", "fish_silvi", "groundnuts",
            "leafy_vegetables", "lemons", "maize", "millet", "oil", "okra",
            "onions", "oranges", "peppers", "potatoes", "rice", "sorghum",
            "soybeans", "tomatoes", "wheat_flour", "yam"]
# Part observée annoncée dans le fichier ticker (%), pour comparaison
OFFICIEL = {"beans": 41.41, "cassava_meal": 39.57, "coconut": 28.95,
            "fish_silvi": 32.54, "groundnuts": 33.22, "leafy_vegetables": 27.77,
            "lemons": 31.98, "maize": 40.71, "millet": 29.9, "oil": 34.82,
            "okra": 32.57, "onions": 34.66, "oranges": 32.42, "peppers": 32.87,
            "potatoes": 21.6, "rice": 42.0, "sorghum": 34.02, "soybeans": 34.74,
            "tomatoes": 34.25, "wheat_flour": 29.7, "yam": 24.85}


def main():
    df = pd.read_csv(FICHIER, parse_dates=["price_date"])
    rapport = []

    # 1. Structure
    agg = df["mkt_name"] == "Market Average"
    m = df[~agg]
    rapport.append("== 1. STRUCTURE ==")
    rapport.append(f"Lignes : {len(df)} | colonnes : {df.shape[1]}")
    rapport.append(f"Marchés (hors 'Market Average') : {m['mkt_name'].nunique()}")
    rapport.append(f"Dates : {df['price_date'].min().date()} -> "
                   f"{df['price_date'].max().date()} ({df['price_date'].nunique()} mois)")
    rapport.append(f"Doublons (marché, date) : {df.duplicated(['mkt_name','price_date']).sum()}")
    rapport.append(f"geo_id uniques (hors moyenne) : {m['geo_id'].nunique()}")
    rapport.append(f"Lignes sans coordonnées : {df['lat'].isna().sum()}")

    # 2. Part observée par produit vs officiel
    obs = m[PRODUITS].notna()
    t = pd.DataFrame({"observe_pct": (obs.mean() * 100).round(2)})
    t["officiel_pct"] = pd.Series(OFFICIEL)
    t["ecart_pts"] = (t["observe_pct"] - t["officiel_pct"]).round(2)
    t.to_csv(SORTIE / "part_observee_par_produit.csv")
    rapport.append("\n== 2. PART OBSERVÉE PAR PRODUIT (hors Market Average) ==")
    rapport.append(t.to_string())

    # 3. Part observée par marché et par année
    par_marche = obs.groupby(m["mkt_name"]).mean().mul(100).round(1)
    par_marche.to_csv(SORTIE / "part_observee_par_marche.csv")
    par_annee = obs.groupby(m["year"]).mean().mul(100).round(1)
    par_annee.to_csv(SORTIE / "part_observee_par_annee.csv")
    jamais = [(mk, p) for mk in par_marche.index for p in PRODUITS
              if par_marche.loc[mk, p] == 0]
    pd.DataFrame(jamais, columns=["marche", "produit"]).to_csv(
        SORTIE / "marche_produit_jamais_observe.csv", index=False)
    rapport.append("\n== 3. COUVERTURE ==")
    rapport.append(f"Couples marché-produit jamais observés : {len(jamais)} "
                   f"sur {len(par_marche) * len(PRODUITS)}")

    # 4. Valeurs aberrantes : prix observé vs clôture estimée c_
    lignes = []
    for p in PRODUITS:
        x = m[["mkt_name", "price_date", p, f"c_{p}"]].dropna().copy()
        x["produit"] = p
        x["ratio"] = x[p] / x[f"c_{p}"]
        x = x.rename(columns={p: "observe", f"c_{p}": "estime_c"})
        lignes.append(x)
    r = pd.concat(lignes)
    aberr = r[(r["ratio"] > 2) | (r["ratio"] < 0.5)].sort_values("ratio")
    aberr.to_csv(SORTIE / "valeurs_suspectes.csv", index=False)
    rapport.append("\n== 4. VALEURS SUSPECTES (observé / clôture estimée > 2 ou < 0,5) ==")
    rapport.append(f"{len(aberr)} sur {len(r)} observations comparables")
    rapport.append(r["ratio"].describe().round(3).to_string())

    # 5. Qualité : trust et interpolation spatiale
    rapport.append("\n== 5. QUALITÉ ==")
    rapport.append("spatially_interpolated (part des lignes) : "
                   f"{m['spatially_interpolated'].mean() * 100:.1f} %")
    tr = m[[f"trust_{p}" for p in PRODUITS]]
    rapport.append("trust_* (moyenne tous produits) : "
                   f"{tr.stack().mean():.2f} | part < 6 : "
                   f"{(tr.stack() < 6).mean() * 100:.1f} %")
    rapport.append("index_confidence_score : "
                   f"{df['index_confidence_score'].dropna().unique()[:5]}")

    # 6. Figure : carte de chaleur observé/imputé pour le maïs
    piv = m.assign(o=m["maize"].notna().astype(int)).pivot_table(
        index="mkt_name", columns="year", values="o", aggfunc="mean")
    fig, ax = plt.subplots(figsize=(10, 12))
    im = ax.imshow(piv.values, aspect="auto", cmap="viridis", vmin=0, vmax=1)
    ax.set_yticks(range(len(piv.index)))
    ax.set_yticklabels(piv.index, fontsize=6)
    ax.set_xticks(range(len(piv.columns)))
    ax.set_xticklabels(piv.columns, rotation=90, fontsize=7)
    ax.set_title("Maïs : part de mois observés (1) vs imputés (0), par marché et année")
    fig.colorbar(im, ax=ax, shrink=0.5)
    fig.tight_layout()
    fig.savefig(SORTIE / "maize_observe_marche_annee.png", dpi=150)

    texte = "\n".join(rapport)
    (SORTIE / "rapport_audit.txt").write_text(texte, encoding="utf-8")
    print(texte)
    print(f"\nFichiers écrits dans : {SORTIE}")


if __name__ == "__main__":
    main()

"""Revue manuelle tracée des valeurs hors seuil serré [0,67 ; 1,5].

Usage (depuis la racine du projet) :
    python src/agrovoix/revue_manuelle.py

Entrées : data/processed/panel_prix_4produits.csv
          reports/seuil/observations_hors_seuil_serre.csv (liste de choix_seuil.py)
Sorties (reports/revue_manuelle/) :
    comparaison_panel_vs_seuil.txt : étape 1, les valeurs en écart entre les deux listes
    liste_hors_serre.csv           : détail des valeurs hors_serre == 1 (régénéré à chaque lancement)
    fig_NN_*.png                   : une figure par groupe de mois consécutifs (+/- 12 mois)
    corrections_manuelles.csv      : À REMPLIR À LA MAIN ; jamais écrasé (les nouvelles lignes
                                     sont ajoutées, les décisions déjà saisies sont conservées)

Le script ne modifie ni le panel ni aucune donnée et ne prend aucune décision.
Lecture et écriture du fichier de corrections : encodage utf-8-sig.
"""
import argparse
import re
import unicodedata
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

FENETRE = 12  # mois avant et après le groupe
DECISIONS = {"garder", "mettre_a_vide", "incertain"}
COLS_CORR = ["produit", "marche", "date", "decision", "motif"]
CLES = ["produit", "marche", "date"]
SEUIL_BAS_PANEL = 0.67          # valeur utilisée dans construire_panel.py
SEUIL_BAS_ANALYSE = 1 / 1.5     # valeur utilisée dans choix_seuil.py
PRIORITAIRES = [("Maïs", "Sinendé"), ("Gari", "Azovè"),
                ("Gari", "Sèdjè-Dénou"), ("Maïs", "Bembèrèkè")]
COLS_LISTE = ["produit", "marche", "date", "prix_obs", "prix_c", "ratio",
              "ratio_prec", "ratio_suiv", "hors_moyen", "aberrant_moyen",
              "aberrant_serre", "seq_len", "trust"]


def _nfc(s):
    return unicodedata.normalize("NFC", str(s))


def slug(s):
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode()
    return re.sub(r"[^A-Za-z0-9]+", "_", s).strip("_")


def lire_panel(chemin):
    P = pd.read_csv(chemin, parse_dates=["date"])
    requis = {"produit", "marche", "date", "prix_c", "prix_obs", "observe",
              "ratio", "hors_serre"}
    manque = requis - set(P.columns)
    if manque:
        raise SystemExit(f"Colonnes absentes du panel : {sorted(manque)}")
    return P


def comparer(flag, chemin_seuil):
    """Étape 1 : compare les valeurs du panel à la liste de reports/seuil."""
    S = pd.read_csv(chemin_seuil, parse_dates=["price_date"]).rename(
        columns={"price_date": "date", "mkt_name": "marche"})
    m = flag[CLES + ["ratio"]].merge(S[CLES + ["ratio"]], on=CLES, how="outer",
                                     suffixes=("_panel", "_seuil"), indicator=True)
    seul_panel = m[m["_merge"] == "left_only"].drop(columns=["_merge", "ratio_seuil"])
    seul_seuil = m[m["_merge"] == "right_only"].drop(columns=["_merge", "ratio_panel"])
    lignes = [f"Valeurs hors_serre == 1 dans le panel : {len(flag)}",
              f"Valeurs dans reports/seuil/observations_hors_seuil_serre.csv : {len(S)}",
              "",
              f"Dans le panel mais pas dans la liste du seuil : {len(seul_panel)}"]
    if len(seul_panel):
        lignes.append(seul_panel.to_string(index=False))
        r = seul_panel["ratio_panel"]
        dans = ((r >= SEUIL_BAS_ANALYSE) & (r < SEUIL_BAS_PANEL)).sum()
        lignes += ["",
                   "Hypothèse testée : l'écart vient de la borne basse "
                   f"({SEUIL_BAS_PANEL} dans construire_panel.py, 1/1,5 = {SEUIL_BAS_ANALYSE:.4f} "
                   "dans choix_seuil.py).",
                   f"Valeurs en écart dont le ratio est dans [{SEUIL_BAS_ANALYSE:.4f} ; {SEUIL_BAS_PANEL}[ : "
                   f"{dans} sur {len(r)}"]
    lignes += ["", f"Dans la liste du seuil mais pas dans le panel : {len(seul_seuil)}"]
    if len(seul_seuil):
        lignes.append(seul_seuil.to_string(index=False))
    return "\n".join(lignes), seul_panel, seul_seuil


def rang(produit, marche):
    cle = (_nfc(produit), _nfc(marche))
    for i, (p, m) in enumerate(PRIORITAIRES):
        if cle == (_nfc(p), _nfc(m)):
            return i
    return len(PRIORITAIRES)


def construire_groupes(flag):
    """Groupes de mois consécutifs (même produit, même marché), prioritaires d'abord."""
    f = flag.sort_values(["produit", "marche", "date"]).copy()
    mois = f["date"].dt.year * 12 + f["date"].dt.month
    nouveau = (f["produit"].ne(f["produit"].shift()) | f["marche"].ne(f["marche"].shift())
               | mois.diff().ne(1))
    f["groupe"] = nouveau.cumsum()
    G = (f.groupby("groupe").agg(produit=("produit", "first"), marche=("marche", "first"),
                                 debut=("date", "min"), fin=("date", "max"), n=("date", "size"))
         .reset_index())
    G["rang"] = [rang(p, m) for p, m in zip(G["produit"], G["marche"])]
    G = G.sort_values(["rang", "produit", "marche", "debut"]).reset_index(drop=True)
    G["num"] = G.index + 1
    ordre = dict(zip(G["groupe"], G["num"]))
    f["num"] = f["groupe"].map(ordre)
    return G, f.sort_values(["num", "date"])


def mediane_autres(P, produit, marche):
    x = P[P["produit"] == produit].pivot(index="date", columns="marche", values="prix_c")
    return x.drop(columns=marche, errors="ignore").median(axis=1)


def tracer(P, g, dossier):
    deb = g["debut"] - pd.DateOffset(months=FENETRE)
    fin = g["fin"] + pd.DateOffset(months=FENETRE)
    m = (P[(P["produit"] == g["produit"]) & (P["marche"] == g["marche"])
           & (P["date"] >= deb) & (P["date"] <= fin)].sort_values("date").set_index("date"))
    med = mediane_autres(P, g["produit"], g["marche"]).reindex(m.index)
    fig, ax = plt.subplots(figsize=(10, 5))
    ax.axvspan(g["debut"] - pd.Timedelta(days=15), g["fin"] + pd.Timedelta(days=15),
               color="red", alpha=0.08)
    ax.plot(m.index, m["prix_c"], lw=2, color="tab:blue", label="estimé c_")
    ax.plot(m.index, med, ls="--", color="gray", label="médiane des autres marchés (c_)")
    ax.plot(m.index, m["prix_obs"], ls="none", marker="o", ms=4, color="tab:orange",
            label="observé")
    ne = m[m["observe"] == 0]
    if len(ne):
        ax.scatter(ne.index, ne["prix_c"], marker="x", color="k", s=30, zorder=3,
                   label="non observé (estimé)")
    hs = m[m["hors_serre"] == 1]
    ax.scatter(hs.index, hs["prix_obs"], facecolors="none", edgecolors="red", s=100,
               zorder=4, label="hors seuil serré")
    ax.set_title(f"{g['produit']} / {g['marche']} : hors seuil serré "
                 f"{g['debut']:%Y-%m} à {g['fin']:%Y-%m} ({g['n']} mois)", fontsize=10)
    ax.set_ylabel("FCFA/kg")
    ax.legend(fontsize=8)
    fig.tight_layout()
    nom = f"fig_{g['num']:02d}_{slug(g['produit'])}_{slug(g['marche'])}_{g['debut']:%Y-%m}.png"
    fig.savefig(dossier / nom, dpi=130)
    plt.close(fig)
    return nom


def maj_corrections(f_ordonne, chemin):
    """Crée ou complète corrections_manuelles.csv sans jamais écraser une saisie."""
    nouv = f_ordonne[CLES].copy()
    nouv["date"] = nouv["date"].dt.strftime("%Y-%m-%d")
    nouv["decision"] = ""
    nouv["motif"] = ""
    avertissements = []
    if chemin.exists():
        old = pd.read_csv(chemin, dtype=str, keep_default_na=False, encoding="utf-8-sig")
        d = pd.to_datetime(old["date"], format="%Y-%m-%d", errors="coerce")
        autre = d.isna()
        if autre.any():  # dates réécrites par un tableur (ex. 01/05/2020) : jour en premier
            d[autre] = pd.to_datetime(old.loc[autre, "date"], dayfirst=True,
                                      format="mixed", errors="coerce")
        if d.isna().any():
            avertissements.append(f"{int(d.isna().sum())} date(s) illisible(s) dans le fichier existant.")
        old["date"] = d.dt.strftime("%Y-%m-%d").fillna(old["date"])
        deja = set(zip(old["produit"], old["marche"], old["date"]))
        ajout = nouv[[k not in deja for k in zip(nouv["produit"], nouv["marche"], nouv["date"])]]
        sortie = pd.concat([old[COLS_CORR], ajout], ignore_index=True)
        n_ajout = len(ajout)
        valides = sortie["decision"].isin(DECISIONS | {""})
        if not valides.all():
            avertissements.append("Decision invalide (attendu : garder / mettre_a_vide / incertain) : "
                                  + ", ".join(sorted(set(sortie.loc[~valides, "decision"]))))
        courantes = set(zip(f_ordonne["produit"], f_ordonne["marche"],
                            f_ordonne["date"].dt.strftime("%Y-%m-%d")))
        orph = [k for k in zip(sortie["produit"], sortie["marche"], sortie["date"])
                if k not in courantes]
        if orph:
            avertissements.append(f"{len(orph)} ligne(s) du fichier ne sont plus hors_serre dans le panel "
                                  "(conservées telles quelles).")
    else:
        sortie, n_ajout = nouv, len(nouv)
    sortie.to_csv(chemin, index=False, encoding="utf-8-sig")
    return sortie, n_ajout, avertissements


def main(racine=None):
    racine = Path(racine) if racine else Path(__file__).resolve().parents[2]
    panel = racine / "data" / "processed" / "panel_prix_4produits.csv"
    seuil = racine / "reports" / "seuil" / "observations_hors_seuil_serre.csv"
    sortie = racine / "reports" / "revue_manuelle"
    sortie.mkdir(parents=True, exist_ok=True)

    P = lire_panel(panel)
    flag = P[P["hors_serre"] == 1].copy()
    rap = ["== ÉTAPE 1 : panel contre reports/seuil =="]
    if seuil.exists():
        texte, seul_panel, _ = comparer(flag, seuil)
        rap.append(texte)
    else:
        seul_panel = pd.DataFrame()
        rap.append(f"Fichier absent : {seuil}. Comparaison sautée.")

    G, f = construire_groupes(flag)
    rap += ["", f"== ÉTAPE 2 : {len(G)} groupe(s) de mois consécutifs =="]
    rap.append(G[["num", "produit", "marche", "debut", "fin", "n"]]
               .assign(debut=G["debut"].dt.strftime("%Y-%m"), fin=G["fin"].dt.strftime("%Y-%m"))
               .to_string(index=False))
    for _, g in G.iterrows():
        tracer(P, g, sortie)

    liste = f[["num"] + [c for c in COLS_LISTE if c in f.columns]].copy()
    liste["date"] = liste["date"].dt.strftime("%Y-%m-%d")
    liste.round(3).to_csv(sortie / "liste_hors_serre.csv", index=False, encoding="utf-8")
    rap += ["", "Valeurs hors seuil serré (détail) :", liste.round(2).to_string(index=False)]

    corr, n_ajout, avert = maj_corrections(f, sortie / "corrections_manuelles.csv")
    rap += ["", "== ÉTAPE 3 : corrections_manuelles.csv ==",
            f"{len(corr)} ligne(s) au total, {n_ajout} ajoutée(s) à ce lancement, "
            f"{int((corr['decision'] != '').sum())} décision(s) déjà saisie(s)."] + avert
    texte = "\n".join(rap)
    (sortie / "comparaison_panel_vs_seuil.txt").write_text(
        texte.split("== ÉTAPE 2")[0], encoding="utf-8")
    print(texte)
    print(f"\nFichiers écrits dans : {sortie}")
    return seul_panel, G


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--racine", default=None, help="racine du projet (par défaut : auto)")
    main(ap.parse_args().racine)

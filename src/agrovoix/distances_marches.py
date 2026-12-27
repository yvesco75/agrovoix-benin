"""Distances à vol d'oiseau entre marchés, à partir des coordonnées du fichier brut.

Usage (depuis la racine du projet) :
    python src/agrovoix/distances_marches.py
Entrée  : data/raw/BEN_RTFP_mkt_2007_2026-11-17.csv (colonnes mkt_name, geo_id, lat, lon)
Sorties : data/processed/coordonnees_marches.csv
          data/processed/distances_marches.csv   (matrice marché x marché, en km)
          reports/distances/rapport_distances.txt

Distance = grand cercle (formule de haversine, rayon terrestre moyen 6371,0088 km).
Ce n'est PAS la distance par la route : les coûts de transport réels peuvent
différer (routes, relief, frontières). La ligne « Market Average » est exclue.
Le script s'arrête si un marché a plusieurs positions ou si les coordonnées sont
hors du Bénin (latitude et longitude inversées, par exemple).
Pour un marché, la position est celle du fichier brut : plusieurs marchés peuvent
partager presque la même position (la fiche de métadonnées le signale) ; ils sont
listés dans le rapport.
"""
import argparse
from pathlib import Path
import numpy as np
import pandas as pd

R_TERRE_KM = 6371.0088
LAT_BENIN = (6.0, 13.0)
LON_BENIN = (0.5, 4.0)
SEUIL_PROCHE_KM = 5.0


def haversine(lat, lon):
    """Matrice des distances (km) entre tous les points."""
    la, lo = np.radians(np.asarray(lat, float)), np.radians(np.asarray(lon, float))
    dla = la[:, None] - la[None, :]
    dlo = lo[:, None] - lo[None, :]
    a = np.sin(dla / 2) ** 2 + np.cos(la)[:, None] * np.cos(la)[None, :] * np.sin(dlo / 2) ** 2
    return 2 * R_TERRE_KM * np.arcsin(np.sqrt(np.clip(a, 0, 1)))


def lire_coordonnees(chemin_raw):
    df = pd.read_csv(chemin_raw, usecols=["mkt_name", "geo_id", "lat", "lon"])
    df = df[df["mkt_name"] != "Market Average"]
    sans = sorted(set(df["mkt_name"]) - set(df.dropna(subset=["lat", "lon"])["mkt_name"]))
    g = (df.dropna(subset=["lat", "lon"])
           .drop_duplicates(["mkt_name", "geo_id", "lat", "lon"])
           .sort_values("mkt_name").reset_index(drop=True))
    multi = g.groupby("mkt_name").size()
    multi = list(multi[multi > 1].index)
    if multi:
        raise SystemExit(f"Marchés avec plusieurs positions dans le fichier brut : {multi}")
    hors = g[~g["lat"].between(*LAT_BENIN) | ~g["lon"].between(*LON_BENIN)]
    if len(hors):
        raise SystemExit("Coordonnées hors du Bénin (latitude et longitude inversées ?) : "
                         + ", ".join(hors["mkt_name"].head(5)))
    return g[["mkt_name", "geo_id", "lat", "lon"]], sans


def main(racine=None):
    racine = Path(racine) if racine else Path(__file__).resolve().parents[2]
    raw = racine / "data" / "raw" / "BEN_RTFP_mkt_2007_2026-11-17.csv"
    if not raw.exists():
        raise SystemExit(f"Fichier brut introuvable : {raw}")
    proc = racine / "data" / "processed"
    rep = racine / "reports" / "distances"
    proc.mkdir(parents=True, exist_ok=True)
    rep.mkdir(parents=True, exist_ok=True)

    C, sans = lire_coordonnees(raw)
    C.to_csv(proc / "coordonnees_marches.csv", index=False)
    D = pd.DataFrame(haversine(C["lat"], C["lon"]), index=C["mkt_name"], columns=C["mkt_name"])
    D.round(1).to_csv(proc / "distances_marches.csv")

    iu = np.triu_indices(len(D), k=1)
    paires = pd.DataFrame({"marche_1": D.index[iu[0]], "marche_2": D.columns[iu[1]],
                           "km": D.to_numpy()[iu]}).sort_values("km").reset_index(drop=True)
    rap = [f"Marchés avec coordonnées : {len(C)} ; paires : {len(paires)}",
           f"Marchés sans coordonnées : {sans if sans else 'aucun'}", "",
           "Distances entre paires (km) :", paires["km"].describe().round(1).to_string(), "",
           f"Paires à moins de {SEUIL_PROCHE_KM:.0f} km : {int((paires['km'] < SEUIL_PROCHE_KM).sum())}",
           "10 paires les plus proches :", paires.head(10).round(1).to_string(index=False), "",
           "Paire la plus éloignée :", paires.tail(1).round(1).to_string(index=False)]
    panel = proc / "panel_prix_4produits.csv"
    if panel.exists():
        mk = set(pd.read_csv(panel, usecols=["marche"])["marche"])
        manque = sorted(mk - set(C["mkt_name"]))
        rap += ["", f"Marchés du panel sans coordonnées : {manque if manque else 'aucun'}"]
    txt = "\n".join(rap)
    (rep / "rapport_distances.txt").write_text(txt, encoding="utf-8")
    print(txt)
    print(f"\nFichiers écrits dans : {proc} et {rep}")
    return txt


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--racine", default=None, help="racine du projet (par défaut : auto)")
    main(ap.parse_args().racine)

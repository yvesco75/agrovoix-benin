"""Modèle à seuil (TAR symétrique) : chaque marché contre le marché central. WP1, étape 5.

Usage (depuis la racine du projet) :
    python src/agrovoix/tar.py                      # central : Bohicon
    python src/agrovoix/tar.py --central Parakou    # robustesse
Entrées : data/processed/panel_prix_4produits.csv, data/processed/distances_marches.csv
Sorties : reports/tar_<central>_principale/

SPÉCIFICATION (fixée dans le journal AVANT de voir les résultats) :
  - règle principale, série complète, 81 mois ; z = log(prix marché) - log(prix central),
    moins sa moyenne ;
  - modèle linéaire : dz_t = r z_{t-1} + g dz_{t-1} + e ;
  - modèle à seuil : r_in si |z_{t-1}| <= s, r_out si |z_{t-1}| > s ; même g ;
  - s choisi par moindres carrés parmi les valeurs de |z_{t-1}|, 15 % au moins de chaque côté ;
  - test : statistique F maximale, p-valeur par bootstrap des résidus du modèle linéaire
    (999 tirages, graine fixe), seuil 5 % ;
  - « seuil conforme » : détecté ET r_out < r_in ET r_out < 0 ;
  - aucun résultat par case sous 10 paires ; calibration sur séries fictives.
Limites : seuil constant sur 81 mois ; s est borné par la dispersion de z, donc il
grandit mécaniquement avec elle ; pas de TVECM.
"""
import argparse
from pathlib import Path
import numpy as np
import pandas as pd

import regles

ALPHA = 0.05
TRIM = 0.15
MIN_PAIRES = 10
BINS_KM = [0, 100, 250, 400, np.inf]
ETIQ_KM = ["< 100 km", "100-250 km", "250-400 km", ">= 400 km"]


def _ssr(X, y):
    """SSR des MCO pour une pile de régressions : X (..., n, k), y (..., n)."""
    Xt = np.swapaxes(X, -1, -2)
    b = np.linalg.solve(Xt @ X, Xt @ y[..., None])
    e = y - (X @ b)[..., 0]
    return (e ** 2).sum(-1), b[..., 0]


def supF(Z):
    """Pour chaque ligne de Z : F maximal, seuil, r_in, r_out."""
    Z = Z - Z.mean(1, keepdims=True)
    d = np.diff(Z, axis=1)
    y, z1, d1 = d[:, 1:], Z[:, 1:-1], d[:, :-1]
    n = y.shape[1]
    s0, _ = _ssr(np.stack([z1, d1], -1), y)
    lo, hi = int(np.ceil(TRIM * n)), int(np.floor((1 - TRIM) * n))
    seuils = np.sort(np.abs(z1), axis=1)[:, lo - 1:hi]                 # (B, G)
    dedans = np.abs(z1)[:, None, :] <= seuils[:, :, None]             # (B, G, n)
    z = z1[:, None, :]
    X = np.stack([z * dedans, z * ~dedans, np.broadcast_to(d1[:, None, :], dedans.shape)], -1)
    s1, b = _ssr(X, np.broadcast_to(y[:, None, :], dedans.shape))
    i = s1.argmin(1)
    lignes = np.arange(len(Z))
    F = (s0 - s1[lignes, i]) / (s1[lignes, i] / (n - 3))
    return F, seuils[lignes, i], b[lignes, i, 0], b[lignes, i, 1]


def tester(z, B, rng):
    z = np.asarray(z, float) - np.mean(z)
    F, s, r_in, r_out = (float(v[0]) for v in supF(z[None, :]))
    d = np.diff(z)
    y, X = d[1:], np.column_stack([z[1:-1], d[:-1]])
    r, g = np.linalg.lstsq(X, y, rcond=None)[0]
    e = y - X @ [r, g]
    e = e - e.mean()
    sim = np.empty((B, len(z)))
    sim[:, :2] = z[:2]
    tir = rng.choice(e, size=(B, len(z) - 2))
    for t in range(2, len(z)):
        sim[:, t] = sim[:, t - 1] * (1 + r) + g * (sim[:, t - 1] - sim[:, t - 2]) + tir[:, t - 2]
    p = (1 + int((supF(sim)[0] >= F).sum())) / (B + 1)
    return dict(F=F, p=p, seuil=s, r_in=r_in, r_out=r_out, detecte=int(p < ALPHA),
                conforme=int(p < ALPHA and r_out < r_in and r_out < 0))


def calibrer(n=81, reps=300, B=199, seed=2026):
    """Part (%) de seuils détectés et conformes sur des séries dont on connaît la vérité."""
    rng = np.random.default_rng(seed)
    cas = {"sans seuil, retour rapide": lambda z: 0.5 * z,
           "sans seuil, marche aléatoire": lambda z: z,
           "avec seuil (vrai)": lambda z: z if abs(z) <= 1.5 else 0.3 * z}
    lignes = {}
    for nom, f in cas.items():
        res = []
        for _ in range(reps):
            z = np.zeros(n + 50)
            for t in range(1, len(z)):
                z[t] = f(z[t - 1]) + rng.standard_normal()
            res.append(tester(z[50:], B, rng))
        lignes[nom] = (100 * pd.DataFrame(res)[["detecte", "conforme"]].mean()).round(1)
    return pd.DataFrame(lignes).T


def resumer(R, colonnes):
    lignes = []
    for cle, d in R.groupby(colonnes, observed=True):
        s = dict(zip(colonnes, cle))
        ok = d[d["conforme"] == 1]
        s["paires"] = len(d)
        for c in ("detecte", "conforme"):
            s[c + "_pct"] = f"{100 * d[c].mean():.1f}" if len(d) >= MIN_PAIRES else "< 10"
        s["n_conformes"] = len(ok)
        s["seuil_median_pct"] = f"{100 * ok['seuil'].median():.1f}" if len(ok) >= MIN_PAIRES else "< 10"
        lignes.append(s)
    return pd.DataFrame(lignes).to_string(index=False)


def main(racine=None, central="Bohicon", B=999, reps=300):
    racine = Path(racine) if racine else Path(__file__).resolve().parents[2]
    P = regles.charger(racine / "data" / "processed" / "panel_prix_4produits.csv", "principale")
    D = pd.read_csv(racine / "data" / "processed" / "distances_marches.csv", index_col=0)
    if central not in set(P["marche"]):
        raise SystemExit(f"Marché central absent du panel : {central}")
    sortie = regles.dossier_sortie(racine, f"tar_{central}", "principale")
    rng = np.random.default_rng(2026)
    lignes = []
    for prod, g in P.groupby("produit"):
        lp = np.log(g.pivot(index="date", columns="marche", values="prix").sort_index())
        print(f"... {prod}", flush=True)
        for m in lp.columns.drop(central):
            r = tester((lp[m] - lp[central]).to_numpy(float), B, rng)
            lignes.append(dict(produit=prod, marche=m, distance_km=float(D.loc[m, central]), **r))
    R = pd.DataFrame(lignes)
    R["classe_km"] = pd.cut(R["distance_km"], bins=BINS_KM, labels=ETIQ_KM, right=False)
    R.round(4).to_csv(sortie / "resultats_par_paire.csv", index=False)
    txt = "\n".join([
        regles.decrire(P, "principale"),
        f"TAR à seuil symétrique : marché central {central}, {B} tirages, seuil {ALPHA:.0%}", "",
        "PAR PRODUIT", resumer(R, ["produit"]), "",
        "PAR PRODUIT ET DISTANCE AU CENTRAL", resumer(R, ["produit", "classe_km"]), "",
        f"CALIBRATION ({reps} séries fictives de 81 mois par cas, % détectés et conformes)",
        calibrer(81, reps).to_string()])
    (sortie / "rapport_tar.txt").write_text(txt, encoding="utf-8")
    print(txt)
    print(f"\nFichiers écrits dans : {sortie}")
    return txt


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--central", default="Bohicon")
    ap.add_argument("--racine", default=None)
    a = ap.parse_args()
    main(a.racine, a.central)

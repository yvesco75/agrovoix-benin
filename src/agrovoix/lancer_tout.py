"""Relance toute la chaîne WP1, de la donnée brute aux résultats.

Usage (depuis la racine du projet) :
    python src/agrovoix/lancer_tout.py           # lance tout, s'arrête à la première erreur
    python src/agrovoix/lancer_tout.py --liste   # affiche les étapes sans rien lancer
Le journal d'exécution est écrit dans reports/lancer_tout.log.
"""
import argparse
import hashlib
import os
import subprocess
import sys
from importlib import metadata
from pathlib import Path

BRUT = "data/raw/BEN_RTFP_mkt_2007_2026-11-17.csv"
SHA256 = "A626467D4A5B5F7FFB8D7D6018B70D0C8060DB241436E00D15EF30A546D55086"
REGLES = ("principale", "stricte", "sans_filtre")

# L'ordre compte : chaque étape peut lire les sorties des précédentes.
ETAPES = (
    [["audit_donnees"], ["explore_prix"], ["choix_seuil"], ["construire_panel"],
     ["revue_manuelle"], ["distribution_trust"], ["distances_marches"]]
    + [[script, "--regle", r] for script in
       ("analyse_dispersion_saison", "mesurer_prix_figes", "inspecter_marches")
       for r in REGLES if script != "inspecter_marches" or r == "principale"]
    + [["stationnarite", "--regle", "toutes"],
       ["stationnarite", "--regle", "principale", "--deterministe", "c"],
       ["cointegration", "--regle", "toutes"],
       ["cointegration", "--regle", "toutes", "--retards", "1"],
       ["cointegration", "--regle", "principale", "--echantillon", "A"],
       ["cointegration", "--regle", "principale", "--observes"],
       ["vecm"], ["vecm", "--retards", "1"], ["vecm", "--selection", "johansen"],
       ["ravallion"], ["ravallion", "--central", "Parakou"],
       ["tar"], ["tar", "--central", "Parakou"],
       ["chocs"]]
)


def empreinte(chemin):
    return hashlib.sha256(Path(chemin).read_bytes()).hexdigest().upper()


def versions():
    lignes = [f"Python {sys.version.split()[0]}"]
    for p in ("numpy", "pandas", "statsmodels", "matplotlib"):
        try:
            lignes.append(f"{p} {metadata.version(p)}")
        except metadata.PackageNotFoundError:
            lignes.append(f"{p} absent")
    return " ; ".join(lignes)


def main(racine=None, etapes=ETAPES, sha=SHA256):
    racine = Path(racine) if racine else Path(__file__).resolve().parents[2]
    brut = racine / BRUT
    if not brut.exists():
        raise SystemExit(f"Fichier brut introuvable : {brut}")
    if empreinte(brut) != sha:
        raise SystemExit("Le fichier brut n'a pas l'empreinte notée au registre des données (D1).")
    (racine / "reports").mkdir(exist_ok=True)
    env = dict(os.environ, PYTHONIOENCODING="utf-8", MPLBACKEND="Agg")
    with open(racine / "reports" / "lancer_tout.log", "w", encoding="utf-8") as log:
        log.write(versions() + "\n")
        for i, (script, *args) in enumerate(etapes, 1):
            titre = f"[{i}/{len(etapes)}] {' '.join([script, *args])}"
            print(titre, flush=True)
            r = subprocess.run([sys.executable, str(racine / "src" / "agrovoix" / f"{script}.py"), *args],
                               cwd=racine, env=env, capture_output=True, text=True,
                               encoding="utf-8", errors="replace")
            log.write(f"\n===== {titre} =====\n{r.stdout}{r.stderr}")
            log.flush()
            if r.returncode != 0:
                print(r.stderr[-1500:] or r.stdout[-1500:])
                raise SystemExit(f"ARRÊT à l'étape {titre}")
    print("TERMINÉ : toutes les étapes ont réussi.")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--liste", action="store_true")
    if ap.parse_args().liste:
        for e in ETAPES:
            print(" ".join(e))
    else:
        main()

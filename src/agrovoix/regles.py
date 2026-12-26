"""Règles de filtrage des prix, communes à toutes les analyses.

Règles fixées le 2026-12-23 (voir docs/journal_decisions.md), AVANT de relancer
les analyses sur le panel v3 :

  principale  : les valeurs observées marquées exclu_manuel = 1 (décision
                « mettre_a_vide » de la revue manuelle) sont écartées.
                Les valeurs incertain_manuel = 1 sont GARDÉES.
  stricte     : écarte aussi les valeurs incertain_manuel = 1.
  sans_filtre : n'écarte rien.

Pour chaque règle, deux séries de prix sont construites :
  prix    : série complète = prix observé s'il est retenu, sinon c_ (estimé)
  prix_oo : observés seuls = prix observé s'il est retenu, sinon vide
(« oo » = observés seuls.) Mars 2022 (aucune observation) reste estimé par c_
dans la série complète et vide dans les observés seuls.

Ces règles remplacent le filtre hors_moyen [0,5 ; 2] des versions précédentes.
"""
from pathlib import Path
import numpy as np
import pandas as pd

REGLES = ("principale", "stricte", "sans_filtre")
COLONNES_REQUISES = {"produit", "marche", "date", "observe", "prix_obs", "prix_c",
                     "exclu_manuel", "incertain_manuel"}


def appliquer_regle(P, regle):
    """Renvoie une copie de P avec les colonnes prix et prix_oo."""
    if regle not in REGLES:
        raise ValueError(f"Règle inconnue : {regle} (attendu : {', '.join(REGLES)})")
    P = P.copy()
    retenu = P["observe"] == 1
    if regle in ("principale", "stricte"):
        retenu &= P["exclu_manuel"] == 0
    if regle == "stricte":
        retenu &= P["incertain_manuel"] == 0
    P["prix"] = np.where(retenu, P["prix_obs"], P["prix_c"])
    P["prix_oo"] = np.where(retenu, P["prix_obs"], np.nan)
    return P


def charger(chemin_panel, regle):
    """Lit le panel v3 et applique la règle. Arrêt clair si le panel est une ancienne version."""
    P = pd.read_csv(chemin_panel, parse_dates=["date"])
    manque = COLONNES_REQUISES - set(P.columns)
    if manque:
        raise SystemExit(f"Colonnes absentes du panel : {sorted(manque)}. "
                         "Relancer python src/agrovoix/construire_panel.py (version 3).")
    return appliquer_regle(P, regle)


def decrire(P, regle):
    """Une ligne pour les rapports : combien de valeurs observées sont écartées."""
    n = int(((P["observe"] == 1) & P["prix_oo"].isna()).sum())
    return (f"Règle de filtrage : {regle} ; valeurs observées écartées : {n} "
            "(remplacées par c_ en série complète, vides en observés seuls)")


def dossier_sortie(racine, nom, regle):
    d = Path(racine) / "reports" / f"{nom}_{regle}"
    d.mkdir(parents=True, exist_ok=True)
    return d

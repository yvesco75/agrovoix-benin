"""
construire_panel.py  (version 3)
================================
Projet AgroVoix Bénin - construit le panel propre de prix.

ENTREE  : data/raw/BEN_RTFP_mkt_2007_2026-11-17.csv   (Banque mondiale, RTFP)
          reports/revue_manuelle/corrections_manuelles.csv   (revue manuelle, v3)
SORTIE  : data/processed/panel_prix_4produits.csv
          reports/panel/rapport_panel.txt

PERIMETRE
  - 4 produits : maïs, riz, gari (cassava_meal), haricots (beans)
  - 50 marchés (N'Dali et la ligne "Market Average" exclus)
  - février 2020 à octobre 2026 (81 mois)
  => 50 x 81 x 4 = 16 200 lignes attendues

RIEN N'EST SUPPRIME NI MODIFIE : on ajoute des indicateurs. Les filtres
(variantes principale, serrée, sans filtre, observés seuls) s'appliquent
plus tard, au moment de l'analyse.

COLONNES (inchangées depuis la v1)
  produit, marche, date, prix_c, prix_obs, observe, ratio,
  hors_moyen, hors_serre, mois_sans_obs, trust
COLONNES AJOUTEES EN v2
  seq_len   : longueur (en mois consécutifs) de la séquence de prix observés
              strictement identiques à laquelle appartient la ligne
              (vide si non observé). Calculée sur tout l'historique du
              marché depuis 2007, donc non tronquée au début du panel.
  fige3     : 1 si seq_len >= 3
  fige6     : 1 si seq_len >= 6
  voisin_prec, voisin_suiv : dernier / prochain prix observé du même
              marché et produit (distance <= 3 mois), vide sinon
  ratio_prec, ratio_suiv   : prix_obs / voisin (vide si pas de voisin)
  aberrant_moyen, aberrant_serre : règle v2, voir ci-dessous.
COLONNES AJOUTEES EN v3 (revue manuelle des valeurs hors seuil serré)
  exclu_manuel     : 1 si la décision manuelle est « mettre_a_vide »
  incertain_manuel : 1 si la décision manuelle est « incertain »
  (« garder » et les lignes non revues valent 0 dans les deux colonnes.)
  Le script s'arrête avec un message clair si le fichier de corrections est
  absent, s'il contient une décision vide ou invalide, un doublon, ou une
  ligne qui n'existe pas dans le panel.

REGLE v2 DES VALEURS ABERRANTES
  Une observation est d'abord signalée par la règle v1 (rapport
  observé / c_ hors de l'intervalle). Elle devient "aberrante" seulement si
  elle s'écarte AUSSI de ses voisins observés du même marché :
    - elle est hors de l'intervalle par rapport à chaque voisin disponible
      (précédent et suivant) -> pic isolé -> aberrant = 1
    - elle est cohérente avec au moins un voisin -> changement de niveau
      probable (cas de Bembèrèkè, maïs, fin 2022) -> aberrant = 0
    - aucun voisin disponible -> on ne peut pas trancher : aberrant = 1
      (prudence, signalé à part dans le rapport)
  Limite connue : deux erreurs consécutives identiques se valident
  mutuellement (ex. Tanguiéta, riz, 300 deux mois de suite). La revue
  manuelle (v3) tranche ces cas.
"""
import os
import numpy as np
import pandas as pd

RAW = "data/raw/BEN_RTFP_mkt_2007_2026-11-17.csv"
CORRECTIONS = "reports/revue_manuelle/corrections_manuelles.csv"
OUT = "data/processed/panel_prix_4produits.csv"
RAPPORT = "reports/panel/rapport_panel.txt"

PRODUITS = {"Maïs": "maize", "Riz": "rice", "Gari": "cassava_meal", "Haricots": "beans"}
DEBUT, FIN = "2020-02-01", "2026-10-01"
MARCHE_EXCLU = ["Market Average", "N'Dali"]
SEUIL_MOYEN = (0.5, 2.0)
SEUIL_SERRE = (0.67, 1.5)
DIST_VOISIN_MAX = 3  # mois
DECISIONS = {"garder", "mettre_a_vide", "incertain"}


def lire_corrections(chemin):
    """Lit corrections_manuelles.csv et le vérifie. Arrêt si quelque chose cloche."""
    if not os.path.exists(chemin):
        raise SystemExit(f"Fichier de corrections introuvable : {chemin}")
    c = pd.read_csv(chemin, dtype=str, keep_default_na=False, encoding="utf-8-sig")
    manque = {"produit", "marche", "date", "decision"} - set(c.columns)
    if manque:
        raise SystemExit(f"Colonnes absentes de {chemin} : {sorted(manque)}")
    d = pd.to_datetime(c["date"], format="%Y-%m-%d", errors="coerce")
    autre = d.isna()
    if autre.any():  # dates réécrites par un tableur (ex. 01/05/2020) : jour en premier
        d[autre] = pd.to_datetime(c.loc[autre, "date"], dayfirst=True,
                                  format="mixed", errors="coerce")
    if d.isna().any():
        raise SystemExit(f"{int(d.isna().sum())} date(s) illisible(s) dans {chemin}")
    c["date"] = d
    c["decision"] = c["decision"].str.strip()
    mauvaises = c[~c["decision"].isin(DECISIONS)]
    if len(mauvaises):
        raise SystemExit(f"{len(mauvaises)} ligne(s) sans décision valide dans {chemin} "
                         f"(attendu : garder, mettre_a_vide, incertain). Exemple : "
                         f"{mauvaises.iloc[0][['produit', 'marche']].tolist()}")
    n_dup = int(c.duplicated(["produit", "marche", "date"]).sum())
    if n_dup:
        raise SystemExit(f"{n_dup} doublon(s) (produit, marche, date) dans {chemin}")
    return c


def longueurs_sequences(prix):
    """Pour une série mensuelle (index = mois consécutifs), renvoie la longueur de
    la séquence de valeurs observées identiques pour chaque mois (NaN si non observé).
    Un mois non observé casse la séquence. Comparaison à 2 décimales."""
    v = prix.round(2).to_numpy()
    n = len(v)
    out = np.full(n, np.nan)
    i = 0
    while i < n:
        if np.isnan(v[i]):
            i += 1
            continue
        j = i
        while j + 1 < n and not np.isnan(v[j + 1]) and v[j + 1] == v[i]:
            j += 1
        out[i:j + 1] = j - i + 1
        i = j + 1
    return out


def voisins(prix, dist_max):
    """Dernier et prochain prix observé (strictement avant / après), à <= dist_max mois."""
    v = prix.to_numpy()
    n = len(v)
    prec = np.full(n, np.nan)
    suiv = np.full(n, np.nan)
    last_val, last_idx = np.nan, -10**9
    for k in range(n):
        if k - last_idx <= dist_max:
            prec[k] = last_val
        if not np.isnan(v[k]):
            last_val, last_idx = v[k], k
    next_val, next_idx = np.nan, 10**9
    for k in range(n - 1, -1, -1):
        if next_idx - k <= dist_max:
            suiv[k] = next_val
        if not np.isnan(v[k]):
            next_val, next_idx = v[k], k
    return prec, suiv


def hors(r, seuil):
    return (r < seuil[0]) | (r > seuil[1])


def construire(df_raw, corr):
    df = df_raw.copy()
    df["price_date"] = pd.to_datetime(df["price_date"])
    df = df[~df["mkt_name"].isin(["Market Average"])].copy()
    toutes_dates = pd.date_range(df["price_date"].min(), df["price_date"].max(), freq="MS")
    morceaux = []
    for nom, col in PRODUITS.items():
        for geo, g in df.groupby("geo_id"):
            marche = g["mkt_name"].iloc[0]
            if marche in MARCHE_EXCLU:
                continue
            g = g.set_index("price_date").reindex(toutes_dates)
            obs = g[col]
            c = g["c_" + col]
            seq = longueurs_sequences(obs)
            prec, suiv = voisins(obs, DIST_VOISIN_MAX)
            t = pd.DataFrame({
                "produit": nom, "marche": marche, "date": toutes_dates,
                "prix_c": c.to_numpy(), "prix_obs": obs.to_numpy(),
                "trust": g["trust_" + col].to_numpy(),
                "seq_len": seq, "voisin_prec": prec, "voisin_suiv": suiv,
            })
            morceaux.append(t)
    P = pd.concat(morceaux, ignore_index=True)
    P = P[(P["date"] >= DEBUT) & (P["date"] <= FIN)].copy()

    P["observe"] = P["prix_obs"].notna().astype(int)
    P["ratio"] = P["prix_obs"] / P["prix_c"]
    P["hors_moyen"] = (P["observe"] == 1) & hors(P["ratio"], SEUIL_MOYEN)
    P["hors_serre"] = (P["observe"] == 1) & hors(P["ratio"], SEUIL_SERRE)

    # Mois sans aucune observation pour un produit (tous marchés confondus)
    n_obs = P.groupby(["produit", "date"])["observe"].transform("sum")
    P["mois_sans_obs"] = (n_obs == 0).astype(int)

    P["fige3"] = (P["seq_len"] >= 3).astype(int)
    P["fige6"] = (P["seq_len"] >= 6).astype(int)

    P["ratio_prec"] = P["prix_obs"] / P["voisin_prec"]
    P["ratio_suiv"] = P["prix_obs"] / P["voisin_suiv"]

    def aberrant(flag, seuil):
        ecart_prec = hors(P["ratio_prec"], seuil)  # False si NaN
        ecart_suiv = hors(P["ratio_suiv"], seuil)
        a_prec, a_suiv = P["ratio_prec"].notna(), P["ratio_suiv"].notna()
        # écart avec CHAQUE voisin disponible
        ok_prec = ~a_prec | ecart_prec
        ok_suiv = ~a_suiv | ecart_suiv
        return (flag & ok_prec & ok_suiv).astype(int)

    P["aberrant_moyen"] = aberrant(P["hors_moyen"], SEUIL_MOYEN)
    P["aberrant_serre"] = aberrant(P["hors_serre"], SEUIL_SERRE)
    P["hors_moyen"] = P["hors_moyen"].astype(int)
    P["hors_serre"] = P["hors_serre"].astype(int)

    # v3 : décisions de la revue manuelle (rien n'est supprimé, on ajoute deux indicateurs)
    cles_panel = set(zip(P["produit"], P["marche"], P["date"]))
    absentes = [k for k in zip(corr["produit"], corr["marche"], corr["date"])
                if k not in cles_panel]
    if absentes:
        p, m, d = absentes[0]
        raise SystemExit(f"{len(absentes)} ligne(s) du fichier de corrections absente(s) du panel. "
                         f"Première : {p} / {m} / {d:%Y-%m-%d} (nom, accent ou date à vérifier).")
    dec = (corr.set_index(["produit", "marche", "date"])["decision"]
           .reindex(pd.MultiIndex.from_frame(P[["produit", "marche", "date"]])).to_numpy())
    P["exclu_manuel"] = (dec == "mettre_a_vide").astype(int)
    P["incertain_manuel"] = (dec == "incertain").astype(int)

    cols = ["produit", "marche", "date", "prix_c", "prix_obs", "observe", "ratio",
            "hors_moyen", "hors_serre", "mois_sans_obs", "trust",
            "seq_len", "fige3", "fige6", "voisin_prec", "voisin_suiv",
            "ratio_prec", "ratio_suiv", "aberrant_moyen", "aberrant_serre",
            "exclu_manuel", "incertain_manuel"]
    return P[cols].sort_values(["produit", "marche", "date"]).reset_index(drop=True)


def joli(d, cols):
    t = d[cols].copy()
    t["date"] = t["date"].dt.strftime("%Y-%m")
    for c in cols:
        if c not in ("produit", "marche", "date"):
            t[c] = t[c].round(2)
    return t.to_string(index=False)


def rapport(P, corr):
    L = []
    ecr = L.append
    ecr("RAPPORT DU PANEL (v3)")
    ecr("=" * 60)
    ecr(f"Lignes : {len(P)}  (attendu 16200)")
    ecr(f"Marchés : {P.marche.nunique()}   Produits : {P.produit.nunique()}   "
        f"Mois : {P.date.nunique()}  ({P.date.min():%Y-%m} à {P.date.max():%Y-%m})")
    ecr(f"Doublons produit-marché-date : {P.duplicated(['produit','marche','date']).sum()}")
    ecr(f"prix_c manquants : {P.prix_c.isna().sum()}")
    ecr(f"Marchés exclus présents par erreur : "
        f"{P.marche.isin(MARCHE_EXCLU).sum()}")
    ecr("")
    ecr("REVUE MANUELLE (reports/revue_manuelle/corrections_manuelles.csv) :")
    ecr(f"  lignes lues : {len(corr)} | garder : {(corr.decision == 'garder').sum()} | "
        f"mettre_a_vide : {(corr.decision == 'mettre_a_vide').sum()} | "
        f"incertain : {(corr.decision == 'incertain').sum()}")
    ecr(f"  dans le panel : exclu_manuel = 1 sur {int(P.exclu_manuel.sum())} ligne(s), "
        f"incertain_manuel = 1 sur {int(P.incertain_manuel.sum())} ligne(s)")
    touchees = P[(P.exclu_manuel == 1) | (P.incertain_manuel == 1)]
    ecr(f"  parmi elles, lignes qui ne sont plus hors_serre : {int((touchees.hors_serre == 0).sum())}")
    ecr("  exclu_manuel par produit : "
        + ", ".join(f"{k} {int(v)}" for k, v in P.groupby("produit").exclu_manuel.sum().items()))
    ecr("")
    ecr("PART OBSERVEE par produit (%) :")
    ecr((P.groupby("produit").observe.mean() * 100).round(1).to_string())
    ecr("")
    ecr("MOIS SANS AUCUNE OBSERVATION :")
    ms = P[P.mois_sans_obs == 1].groupby(["produit"]).date.unique()
    for p, d in ms.items():
        ecr(f"  {p} : " + ", ".join(pd.to_datetime(d).strftime("%Y-%m")))
    ecr("")
    ecr("REGLE V1 (rapport observé / c_) vs REGLE V2 (avec voisins) :")
    t = P.groupby("produit")[["hors_moyen", "aberrant_moyen", "hors_serre", "aberrant_serre"]].sum()
    t.loc["TOTAL"] = t.sum()
    ecr(t.to_string())
    ecr("")
    ecr("PRIX FIGES (observations dans une séquence identique), % des prix observés :")
    o = P[P.observe == 1]
    f = o.groupby("produit")[["fige3", "fige6"]].mean().mul(100).round(1)
    f["seq_max"] = o.groupby("produit").seq_len.max().astype(int)
    ecr(f.to_string())
    ecr("")
    ecr("PRIX FIGES PAR ANNEE (>= 6 mois, % des prix observés) :")
    o2 = o.assign(annee=o.date.dt.year)
    ecr(o2.pivot_table(index="annee", columns="produit", values="fige6", aggfunc="mean")
        .mul(100).round(1).to_string())
    ecr("")
    # Cas rejetés par la règle v2 (hors seuil mais confirmés par un voisin)
    sauves = P[(P.hors_moyen == 1) & (P.aberrant_moyen == 0)]
    ecr(f"OBSERVATIONS hors seuil moyen CONFIRMEES par un voisin (non aberrantes en v2) : {len(sauves)}")
    ecr(joli(sauves, ["produit", "marche", "date", "prix_obs", "prix_c", "ratio_prec", "ratio_suiv"]))
    ecr("")
    ab = P[P.aberrant_moyen == 1]
    sans_voisin = ab[ab.ratio_prec.isna() & ab.ratio_suiv.isna()]
    ecr(f"OBSERVATIONS aberrantes v2 (seuil moyen) : {len(ab)} dont sans aucun voisin : {len(sans_voisin)}")
    ecr(joli(ab, ["produit", "marche", "date", "prix_obs", "prix_c", "ratio_prec", "ratio_suiv"]))
    ecr("")
    for nom, flag in [("seuil moyen", "hors_moyen"), ("seuil serré", "hors_serre")]:
        ecr(f"Paires consécutives hors {nom} dans le même marché (risque de validation mutuelle) :")
        h = P[P[flag] == 1].sort_values(["produit", "marche", "date"]).copy()
        h["gap"] = h.groupby(["produit", "marche"]).date.diff().dt.days
        idx = set(h[h.gap <= 31].index) | set(h.groupby(["produit", "marche"]).date.shift(-1)
                                              .sub(h.date).dt.days.le(31).pipe(lambda x: x[x].index))
        paires = h.loc[sorted(idx)]
        ecr(f"  {len(paires)} observation(s) concernée(s)")
        if len(paires):
            ecr(joli(paires, ["produit", "marche", "date", "prix_obs", "prix_c"]))
        ecr("")
    return "\n".join(L)


def main():
    df = pd.read_csv(RAW)
    corr = lire_corrections(CORRECTIONS)
    P = construire(df, corr)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    os.makedirs(os.path.dirname(RAPPORT), exist_ok=True)
    P.to_csv(OUT, index=False)
    txt = rapport(P, corr)
    with open(RAPPORT, "w", encoding="utf-8") as fh:
        fh.write(txt)
    print(txt)
    print(f"\nPanel écrit : {OUT}\nRapport : {RAPPORT}")


if __name__ == "__main__":
    main()

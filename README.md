# AgroVoix Bénin (nom provisoire)

Service d'information sur les prix des marchés agricoles **par la voix en fon**, avec analyse économétrique, prévision, prototype vocal et évaluation d'impact sur le terrain.

- **Porteur** : [PRÉNOM NOM]
- **Statut** : phase P0 (cadrage)
- **Référence** : `docs/cahier_des_charges.md` (à lire en entier avant toute contribution)

## Règles du projet
1. Pas de saut d'étape : chaque phase se termine par une porte validée par le porteur.
2. Ne rien inventer : données, références, résultats.
3. Tout est reproductible : code versionné, versions de données notées, graines fixées.
4. Chaque décision est notée dans `docs/journal_decisions.md`.

## Structure
- `data/raw/` : données brutes (NON versionnées, voir `data/README.md`)
- `data/processed/` : données nettoyées (non versionnées par défaut)
- `notebooks/` : exploration et analyses numérotées (`01_`, `02_`...)
- `src/agrovoix/` : code réutilisable
- `reports/` : tableaux, figures, brouillons d'articles
- `docs/` : cahier des charges, journal, registres, fiches de lecture, protocoles
- `tests/` : tests du code

## Installation
```bash
conda env create -f environment.yml
conda activate agrovoix
```

## Licence
À choisir (code : MIT ou Apache-2.0 ; textes : CC BY). Voir le cahier des charges §15.

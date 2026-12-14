# Journal des décisions

| Date | Décision | Raison | Alternatives écartées | Décidé par |
|---|---|---|---|---|
| 2026-12-03 | Projet mené par le porteur seul avec un assistant IA | Pas d'équipe pour l'instant ; ajustement si aide | Équipe d'amis | Porteur |
| 2026-12-03 | Inclure l'essai de terrain (WP4) dans le projet | Objectif : travail durable et publiable, au-delà du mémoire | Version sans terrain | Porteur |
| 2026-12-03 | Recherche de l'encadrant reportée | Solution à trouver plus tard | Contact immédiat | Porteur |
| 2026-12-03 | Dépôt GitHub privé au départ | Contenu en cours de construction | Public d'emblée | Porteur |



| 2026-12-04 | Base principale : RTFP Bénin v2026-11-17 (Banque mondiale), 51 marchés + ligne « Market Average » exclue des analyses par marché | Données ouvertes, structure vérifiée par audit | Autres sources (FEWS NET, PAM) à garder en complément | Porteur |
| 2026-12-04 | Colonnes sans préfixe (maize, rice...) traitées comme prix observés, à titre provisoire | Parts non vides cohérentes à 1,5 point près avec les couvertures officielles ; aucune définition publiée | Considérer toutes les valeurs comme estimées. À confirmer auprès du Data Help Desk | Porteur + assistant |
| 2026-12-04 | Toute analyse est faite sur deux échantillons : observés seuls et séries complètes | Le modèle d'imputation peut créer de la corrélation entre marchés | Séries complètes seules | Porteur + assistant |
| 2026-12-04 | Les 648 valeurs suspectes sont examinées avant usage ; seuil trust_ à fixer après lecture de sa distribution | 0,8 % d'écarts observé/estimé hors de [0,5 ; 2] ; 47 % des trust_ < 6 | Suppression automatique | Porteur + assistant |


| 2026-12-04 | Période principale d'analyse sur données observées : 2020-2026 ; 2007-2019 traitée comme période imputée, à interpréter avec prudence | Carte de chaleur du maïs : observations denses seulement depuis 2020, absentes en 2017-2018 | Utiliser 2007-2026 sans distinction | Porteur + assistant |


| 2026-12-04 | Produits de départ : maïs, riz, gari, haricots (igname en comparaison) | Couverture observée > 94 % en 2020-2025 ; un produit importé (riz) et des produits locaux (maïs, gari, haricots) | Les 17 autres produits, à reconsidérer plus tard | Porteur |



| 2026-12-04 | Échantillon « observé » : 50 marchés (N'Dali exclu, 0 % observé), 2020-01 à 2026-10 ; un mois sans observation début 2022 à traiter explicitement | Rapport d'exploration : 50/51 marchés ≥ 80 % observés ; trou de 2022 visible sur les 4 produits | Garder N'Dali en série imputée | Porteur + assistant |


| 2026-12-04 | Échantillon principal : février 2020 à octobre 2026, 50 marchés ; mars 2022 sans aucune observation, traité par deux variantes (mois interpolé, ou échantillon coupé en deux) | Janvier 2020 n'a que 32 marchés ; mars 2022 : 0 observation | Garder janvier 2020 ; combler mars 2022 par c_ | Porteur + assistant |
| 2026-12-04 | Observations avec rapport observé/c_ hors de [0,5 ; 2] : signalées, mises à vide dans l'échantillon principal, conservées dans une variante de sensibilité | Erreurs de saisie probables (ex. Ouègbo août 2020, Tanguiéta 2026) | Suppression définitive ; conserver telles quelles | Porteur + assistant |


| 2026-12-04 | Seuil de détection : rapport observé/estimé hors [0,5 ; 2] mis à vide (10 valeurs sur 15 842) dans l'échantillon principal ; variantes : seuil [0,67 ; 1,5] (52 valeurs) et aucun filtre | 91,7 % des rapports valent exactement 1 ; toutes les valeurs hors seuil sont isolées ; le choix du seuil touche moins de 0,4 % des données | Seuil unique sans test de robustesse | Porteur + assistant |



| 2026-12-04 | Alerte qualité : séries figées (prix identiques sur plusieurs mois) observées sur les graphiques (ex. Dogbo, Djougou, Karimama, Bembèrèkè). Mesure en cours avant tout test de cointégration ; question à poser au Data Help Desk (les valeurs des colonnes sans préfixe incluent-elles des valeurs reportées d'un mois à l'autre ?) | Graphique des 9 couples atypiques | Ignorer et lancer la cointégration | Porteur + assistant |
| 2026-12-04 | Règle des valeurs hors seuil à revoir : le point observé de Bembèrèkè (fin 2022) semble correct, c'est c_ qui était en retard | Bembèrèkè, maïs | Garder la règle [0,5 ; 2] telle quelle | Porteur + assistant |



| 2026-12-04 | Prix figés mesurés (séquences ≥ 6 mois identiques) : riz 23-53 % des prix observés selon l'année, gari 3-20 %, maïs 1-12 %, haricots 3-10 %. Hypothèse « ils expliquent la hausse de dispersion de 2026 » testée et rejetée | rapport_figes.txt | — | Porteur + assistant |
| 2026-12-04 | Riz : tout test d'intégration des marchés est à interpréter avec prudence (biais vers l'intégration). Question posée au Data Help Desk sur les valeurs reportées d'un mois à l'autre | Dispersion du riz plus élevée sans les prix figés (0,141 → 0,185 en 2020) | Retirer le riz du projet | Porteur + assistant |



| 2026-12-07 | Panel v2 : ajout de seq_len, fige3, fige6, des voisins et de aberrant_moyen/aberrant_serre ; hors_moyen et hors_serre conservés | Prix figés massifs (riz 23-53 %) ; Bembèrèkè montre que la règle v1 écarte un vrai changement de niveau | Garder la règle v1 seule | Porteur + assistant |
| 2026-12-07 | Règle v2 : valeur aberrante = hors seuil par rapport à c_ ET à chaque voisin observé du même marché (≤ 3 mois) | Distingue pic isolé et changement de niveau | Suppression automatique ; seuil seul | Porteur + assistant |




| 2026-12-14 | Écart 55 contre 52 valeurs hors seuil serré expliqué : borne basse 0,67 dans construire_panel.py contre 1/1,5 = 0,6667 dans choix_seuil.py ; 3 valeurs concernées (Gari Bassila 2024-02, Haricots Azovè 2022-12, Haricots Zinvié 2020-04, ratios 0,667 à 0,670). On garde 0,67 : la revue manuelle porte sur les 55 valeurs du panel | Résultat de revue_manuelle.py sur les données réelles ; 3 valeurs à la limite, la revue les couvre de toute façon | Aligner le panel sur 1/1,5 (52 valeurs) | Porteur + assistant |
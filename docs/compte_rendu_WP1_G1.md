# AgroVoix Bénin : compte rendu WP1 pour la porte G1

Date : 29 décembre 2026. Chiffres tirés du journal des décisions, sauf les critères (cahier des charges) et une précision sur les haricots (registre, L16). Résultats **préliminaires**.

## 1. Ce qui est demandé à la porte G1

| Critère (cahier des charges, §8) | État |
|---|---|
| Audit de données validé | Audit fait. La validation revient au porteur et n'est pas encore notée au journal |
| Résultats préliminaires reproductibles | Chaîne de 27 étapes réussie sur la machine du porteur, sans changement des rapports suivis par Git |

**La porte G0 n'est pas franchie** (encadrant et revue de littérature manquants). Le travail de WP1 a donc avancé avant G0.

## 2. Données

- Real Time Food Prices, Bénin, version du 17/11/2026 (Banque mondiale).
- Panel : 50 marchés, 4 produits (maïs, riz, gari, haricots), 81 mois (février 2020 à octobre 2026).
- Mars 2022 n'a aucune observation : comblé par l'estimation c_ en principal.
- Revue manuelle de 55 valeurs : 26 gardées, 20 écartées, 9 incertaines.
- Prix figés sur 6 mois ou plus : riz 23 à 53 % selon l'année, gari 5 à 20 %, maïs 1 à 12 %, haricots 3 à 10 %.

## 3. Question QR1 : les marchés sont-ils intégrés ?

**Réponse provisoire : partiellement, et de façon inégale selon le produit et la méthode.**

### Cointégration par paires (jeu principal, 81 mois)

| Produit | Johansen | Engle-Granger |
|---|---|---|
| Maïs | 74,5 % | 64,1 % |
| Haricots | 56,7 % | 27,5 % |
| Gari | 44,7 % | 16,8 % |
| Riz | 18,8 % | 11,6 % |

Sur des séries sans lien, Johansen conclut à tort dans 15,4 % des cas et Engle-Granger dans 0,6 %. Les niveaux dépendent du test et du nombre de retards. Le maïs est en tête du jeu principal, mais pas du jeu large ; le riz est dernier dans les deux. Sur 55 mois, toutes les parts baissent.

### Vitesse d'ajustement (VECM)

Demi-vie médiane d'environ 1 mois (0,9 à 1,2), **seulement parmi les paires cointégrées selon les deux tests** : maïs 58,6 % des paires, haricots 26,7 %, gari 15,3 %, riz 8,1 %. C'est à la limite de ce que des données mensuelles permettent de mesurer.

### Marché central (Ravallion) : part des marchés sans lien détecté

| Produit | Bohicon | Parakou |
|---|---|---|
| Maïs | 16 % | 69 % |
| Haricots | 20 % | 84 % |
| Gari | 69 % | 82 % |
| Riz | 80 % | 57 % |

Des séries fictives sans lien donnent 88 %. Le choix du marché central change fortement le résultat.

### Modèles à seuil (TAR)

Seuil conforme dans 2 à 8 % des paires avec Bohicon et 6 à 10 % avec Parakou, pour environ 4 % de fausses détections. Le test ne trouve un seuil net fictif que 63 fois sur 100. Cela **n'exclut pas** des coûts de transaction.

### Hypothèse H1 (frictions croissantes avec la distance)

**Ni confirmée ni rejetée.** La cointégration ne baisse pas régulièrement avec la distance. Quelques signaux descriptifs vont dans le sens de H1 (demi-vie du gari et du riz avec Johansen seul, maïs et haricots avec Ravallion et Bohicon), sans test statistique.

## 4. Limites principales

- Paires non indépendantes : les pourcentages sont descriptifs.
- L'effet des prix estimés sur la cointégration n'est pas mesuré.
- Le classement de stationnarité change avec ou sans tendance (109 contre 59 séries à racine unitaire), surtout pour le maïs. Avec constante seule, 23 séries de haricots sur 50 sont stationnaires.
- Prix figés, en particulier pour le riz.
- Définition des colonnes « observées » non confirmée par la Banque mondiale (relance envoyée le 28 décembre).

Liste complète : `docs/registre_hypotheses_limites.md`.

## 5. Ce qui n'est pas fait

| Élément | Remarque |
|---|---|
| Tests de racine unitaire en panel | Écartés : les marchés sont corrélés et les tests usuels supposent l'indépendance |
| TVECM | Écarté : trop de paramètres pour 81 mois |
| Prix réels (panel) | Aucune trace au journal |
| Analyse des chocs (2008, 2020, 2022) | Pas de résultat dédié au journal ; 2008 est dans la période presque entièrement estimée |
| Exécution sur une machine propre | Exigée pour dire WP1 « terminé » (§9) |
| Recalcul indépendant des résultats clés | Exigé avant toute publication (§11) |
| Licence des données | À lire sur la page du jeu de données |

## 6. Décision proposée au porteur

Ne pas déclarer G1 franchie maintenant. D'abord :

1. franchir G0 (encadrant, revue de littérature) ;
2. noter au journal la validation de l'audit ;
3. décider pour les prix réels et l'analyse des chocs : les faire, ou écrire pourquoi non.

Le porteur peut aussi choisir de poursuivre malgré G0 ; cette dérogation doit alors être écrite au journal avec sa raison.

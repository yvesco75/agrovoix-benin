# Cahier des charges — AgroVoix Bénin (nom provisoire)

**Version 1.0 · 3 décembre 2026 · Porteur : [PRÉNOM NOM — À COMPLÉTER] · Statut : document de référence, à mettre à jour à chaque décision majeure**

## 0. Mode d'emploi pour l'exécutant (humain ou IA)

Ce document contient tout ce qu'il faut pour reprendre le projet sans contexte préalable. Le lire en entier avant d'agir. Règles non négociables :

1. **Pas de saut d'étape.** Chaque phase se termine par une porte de passage (§8) validée par le porteur.
2. **Ne rien inventer.** Aucune donnée, référence, statistique, nom de colonne ou résultat ne doit être supposé. Si une information manque, la signaler et la demander.
3. **Tout est reproductible** : code versionné, versions des données notées, graines aléatoires fixées, journal des décisions.
4. **Rigueur avant vitesse**, et honnêteté sur les limites (données imputées, petits échantillons, résultats nuls).
5. **Le porteur est l'auteur principal et le décisionnaire.** L'exécutant propose, justifie, exécute.
6. Les mentions **[À CONFIRMER]** doivent être levées avant d'exécuter l'étape concernée.
7. Le projet est mené par le porteur et un assistant IA. Si une aide humaine arrive, le plan sera ajusté (§3).

## 1. Résumé

AgroVoix Bénin vise à construire et à évaluer scientifiquement un service d'information sur les prix des marchés agricoles, accessible **par la voix en langue fon**, pour des commerçants et des producteurs du Bénin. Trois piliers liés : (1) analyse économétrique et prévision des prix à partir de données existantes ; (2) prototype vocal fondé sur des modèles ouverts de reconnaissance de la parole en fon ; (3) évaluation d'impact par essai randomisé sur le terrain. Le projet doit produire un mémoire, des articles, un dépôt ouvert et un service réel, signés du porteur et durables.

## 2. Contexte

### 2.1 Écosystème béninois

- Le gouvernement a lancé **JaimeMaLangue** (10 novembre 2025, ASIN et institut IIDiA) : collecte participative de voix pour une base vocale souveraine ; pilote en fongbé, puis yoruba et baatonu ; rémunération symbolique par Mobile Money pour les lots validés.
- **Bivariant** (startup béninoise, PDG Luc Alapini) publie la famille de modèles ouverts **Griot** pour 18 langues africaines.
- Écosystème jeune actif : IndabaX Bénin, École d'été sur l'IA (Bénin Excellence), Olympiades nationales d'IA (juin 2026), hackathons (dont un hackathon UNLEASH/UniPod orienté agriculture), meetups.
- Sur les prix : AgroPrix (transparence des prix agricoles, listé sur VC4A) ; Easy Market (hackathon UniPod, lien producteurs-transporteurs-acheteurs). Le statut réel de ces services est à vérifier [À CONFIRMER].

### 2.2 Modèles techniques disponibles (vérifiés le 3 décembre 2026)

- **Griot-ASR-W-0.8-ALL** : base Whisper partagée (0,8 milliard de paramètres) plus adaptateurs par langue ; fon au statut « Disponible » ; licence **Apache-2.0**. Scores publiés pour le fon sur le jeu de test des auteurs (3 081 échantillons) : CER 11,16 %, WER 18,62 %. Ces scores ne valent pas pour le vocabulaire de marché ni pour le bruit réel. Les auteurs précisent que des adaptateurs peuvent être remplacés sans préavis : **figer la révision utilisée**. L'exemple de code de la fiche utilise un identifiant de dépôt (bivariant/griot-asr) différent du nom du dépôt : vérifier à l'installation.
- **Griot-MT-1.3B-ALL** : traduction 18 langues ↔ français (36 directions), 1,4 milliard de paramètres, adaptateurs LoRA. Licence à vérifier [À CONFIRMER].
- Recherche académique sur le fon : FFR (traduction fon-français), FonMTL (reconnaissance d'entités et étiquetage grammatical), FFSTC (corpus parole-traduction fongbé-français, IMSP Dangbo), travaux sur la tokenisation. Le fon est tonal et compte de nombreux dialectes.
- La synthèse vocale (TTS) en fon n'est pas établie à ce jour [À VÉRIFIER avant de la promettre].

### 2.3 Données de prix

- **Real Time Food Prices (Banque mondiale), Bénin** : prix mensuels par produit et par marché, **51 marchés, de janvier 2007 à novembre 2026** (version du 17/11/2026). **Attention** : les valeurs manquantes sont estimées par machine learning à partir des autres marchés, produits et taux de change ; ce sont parfois des estimations et non des observations. Cela affecte l'économétrie (risque d'intégration de marchés artificielle) et la prévision (risque de fuite d'information). Vérifier dans le dictionnaire de données si observé et imputé sont distinguables.
- Sources complémentaires à explorer : FEWS NET Data Explorer (compte gratuit), PAM, ONASA et INStaD au Bénin [disponibilité À CONFIRMER], pluviométrie satellitaire, carburant, taux de change.

### 2.4 Ce que dit la littérature (à relire et citer à la source)

- Téléphonie mobile et prix : au Niger, l'extension de la couverture mobile a réduit la dispersion des prix à la consommation du mil de 10 à 16 % et celle des prix producteurs du niébé de 6 % (Aker ; Aker et Fafchamps).
- Systèmes d'information de marché par SMS : résultats mixtes. Pas d'effet mesurable sur les prix producteurs dans plusieurs essais randomisés (Colombie, Inde) ; effets positifs rapportés au Ghana (Esoko) ; essai à grande échelle en Ouganda.
- Évaluation externe de services mobiles agricoles au Ghana (e-Pact) : portée limitée, femmes et personnes pauvres souvent exclues ; recommandation de passer à des messages vocaux en langues locales.
- Au Bénin : étude de l'INRAB sur l'effet des TIC sur la formation du prix du riz local (approche contrefactuelle).

### 2.5 Lacune et contribution

Dans mes recherches, je n'ai pas trouvé d'évaluation rigoureuse d'un service **vocal en langue locale** pour les prix de marché au Bénin. Contribution visée : (a) un service concret ; (b) un benchmark de reconnaissance du fon sur vocabulaire de marché ; (c) une preuve causale de l'effet d'une information vocale en langue locale, notamment pour les femmes et les personnes peu alphabétisées. Cette revue est limitée : **une revue de littérature systématique est la première tâche du WP0**.

## 3. Porteur, équipe et gouvernance

- **Porteur** : [NOM], étudiant en Master 1 d'économétrie ; compétences : analyse de données, Python, machine learning, économétrie, économie ; membre d'IndabaX Bénin ; basé au Bénin [ville et université À CONFIRMER].
- **Équipe actuelle** : le porteur et un assistant IA. Aucune autre ressource humaine n'est supposée. Les tâches qui exigent des humains (terrain, locuteurs natifs, encadrement, éthique) sont listées au §14 et devront être trouvées.
- **Encadrement scientifique** [À CONFIRMER] : un directeur de mémoire est indispensable (validation éthique, légitimité académique, accès au terrain).
- **Principe** : tout est écrit pour qu'un renfort humain puisse reprendre un volet sans dépendre du reste.

## 4. Objectifs et questions de recherche

**Objectif général** : réduire les asymétries d'information de prix pour les acteurs des filières agricoles béninoises par un service vocal en fon, et en mesurer l'effet réel.

| N° | Question | Volet |
|---|---|---|
| QR1 | Les marchés béninois sont-ils intégrés ? À quelle vitesse les chocs de prix se transmettent-ils et où sont les frictions ? | WP1 |
| QR2 | Le machine learning améliore-t-il la prévision des prix à 1–3 mois par rapport aux modèles économétriques, et dans quelles conditions (chocs, produits, marchés) ? | WP2 |
| QR3 | La reconnaissance vocale en fon est-elle assez fiable sur le vocabulaire de marché (produits, lieux, nombres) en conditions réelles ? | WP3 |
| QR4 | Un service vocal d'information de prix en fon améliore-t-il les prix reçus, la connaissance des prix et les revenus, et pour qui ? | WP4 |

**Hypothèses de travail** (à tester, non à confirmer) : H1 intégration partielle avec des frictions croissantes avec la distance ; H2 le ML gagne sur certains produits mais est moins robuste pendant les chocs ; H3 la reconnaissance se dégrade sur les noms de marchés et les nombres ; H4 effets positifs mais modérés, plus forts chez les moins alphabétisés. Un résultat nul reste publiable et sera rapporté.

## 5. Périmètre

**Inclus** : prix de produits alimentaires de base au Bénin ; langue fon (français en secours) ; prototype vocal ; essai de terrain dans une zone du sud où le fon est parlé ; publication et diffusion ouvertes.

**Exclus (version 1)** : autres langues béninoises (extension future) ; application grand public à grande échelle ; synthèse vocale en fon entraînée par nous ; collecte de voix à grande échelle (déjà portée par JaimeMaLangue).

## 6. Livrables

1. Dépôt ouvert reproductible (code, notebooks, documentation, journal de décisions).
2. Rapport d'audit des données (RTFP et autres sources).
3. Article 1 : intégration des marchés (WP1) et prévision (WP2), en working paper.
4. Prototype vocal fonctionnel et benchmark de reconnaissance fon sur vocabulaire de marché (jeu d'évaluation publié si le consentement le permet).
5. Plan de pré-analyse enregistré, puis article 2 : évaluation d'impact (WP4).
6. Mémoire de Master (contenu issu de WP1 à WP3 au minimum).
7. Présentations (IndabaX, ateliers africains de NLP, conférences d'économie du développement : à identifier).

## 7. Volets de travail

### WP0 — Cadrage (semaines 0 à 4)

Confirmer l'encadrant et le sujet ; créer le dépôt et le journal des décisions ; revue de littérature systématique (prix, systèmes d'information de marché, ASR en langues africaines) avec fiches de lecture ; vérifier les licences (Griot-MT, données) ; cartographier les acteurs (ASIN/IIDiA, Bivariant, INRAB, IndabaX, services de prix existants) et les contacter pour éviter les doublons ; chiffrer le budget.

### WP1 — Données et économétrie des prix

1. **Audit** : télécharger BEN_2021_RTFP_v02_M depuis le Microdata Library de la Banque mondiale (compte et conditions d'utilisation) ; noter version et date ; lister variables, produits, marchés, couverture, trous, indicateurs d'imputation.
2. **Panel** produit × marché × mois ; coordonnées et distances entre marchés ; prix nominaux et réels.
3. **Descriptif** : séries, saisonnalité, dispersion entre marchés (coefficient de variation), chocs (2008, 2020, 2022).
4. **Stationnarité** : ADF, KPSS, tests de racine unitaire en panel.
5. **Intégration des marchés** : paires de marchés (Engle-Granger, Johansen, VECM), corrélation d'erreurs (Ravallion), modèles à seuil (TAR/TVECM) pour les coûts de transaction ; vitesse d'ajustement et distance.
6. **Robustesse** : sous-échantillons de valeurs observées (si identifiables), par produit et par période.

Livrable : Article 1, partie A.

### WP2 — Prévision : économétrie contre ML

- **Protocole** : validation à origine glissante, horizons 1, 3 et 6 mois ; aucune fuite d'information (attention aux valeurs imputées avec des informations postérieures) ; archiver la version des données.
- **Modèles** : naïf, naïf saisonnier, ETS, SARIMA, VAR/VECM, régression de panel avec retards, forêts aléatoires, gradient boosting (LightGBM/XGBoost) ; réseaux de neurones seulement si un gain réel le justifie.
- **Variables exogènes** : taux de change, carburant, pluviométrie, prix de marchés voisins (Nigeria, Togo, Ghana si disponibles).
- **Évaluation** : MAE, RMSE, MASE ; test de Diebold-Mariano ; analyse par produit, marché et période de choc ; SHAP pour l'interprétation.

Livrable : Article 1, partie B.

### WP3 — Prototype vocal et benchmark

**Pipeline** : message vocal (WhatsApp ou téléphone) → ASR Griot fon (révision figée) → extraction produit/marché/date par lexique contrôlé et appariement flou, avec question de confirmation en cas de doute → requête sur la base de prix → réponse. Réponse en texte et en audio **préenregistré par des locuteurs natifs** pour un vocabulaire fermé (produits, marchés, nombres, unités). Pas de synthèse vocale en fon tant qu'elle n'est pas validée.

**Canal** : à choisir selon coût, approbation et accessibilité (WhatsApp, Telegram, téléphone vocal) [À CONFIRMER] ; privilégier ce que les participants utilisent déjà.

**Benchmark** : au moins 30 locuteurs variés (sexe, âge, dialecte, bruit de marché) et au moins 100 requêtes types ; mesurer WER/CER, exactitude produit/marché, taux de réussite de la tâche, latence. Consentement pour toute voix enregistrée. Comparer à un témoin simple (menu vocal à touches) pour juger l'apport réel.

Livrables : prototype, jeu d'évaluation, rapport de benchmark.

### WP4 — Évaluation d'impact sur le terrain

**Design préféré** : essai randomisé par grappes (village, marché ou groupement). Bras : (T1) service vocal en fon ; (C) contrôle à liste d'attente (reçoit le service après la fin de l'étude) ; (T2, optionnel) SMS texte en français, pour isoler l'effet de la voix en langue locale (exige plus de grappes).

**Population** : commerçants et producteurs des produits ciblés, avec accès à un téléphone [zone et filière À CONFIRMER].

**Résultats principaux** : (1) prix de vente reçu ; (2) connaissance des prix (écart entre prix déclaré et prix réel du marché). **Secondaires** : nombre de marchés considérés, revenus, pertes, fréquence de vente, usage du service (journaux), satisfaction. **Hétérogénéité** pré-spécifiée : sexe, alphabétisation, distance au marché, expérience.

**Contamination** : le partage d'information entre voisins est probable ; randomiser au niveau de la grappe, prévoir une zone tampon, mesurer le partage.

**Puissance** : estimer la corrélation intra-grappe et la variance sur un pilote ; calculer l'effet minimal détectable et le nombre de grappes ; ne pas figer l'échantillon avant le pilote.

**Enregistrement** : plan de pré-analyse déposé (OSF ou registre de l'AEA) avant la collecte de la ligne de base.

**Estimation** : ANCOVA avec ligne de base ; erreurs-types robustes par grappe (bootstrap si peu de grappes) ; inférence par randomisation ; effet d'intention de traiter, puis effet de traitement local ; double ML ou forêts causales en exploratoire seulement.

**Calendrier** : pilote de 2 à 3 semaines (un village), puis ligne de base, intervention d'au moins une campagne agricole, ligne de fin. Aligner sur le calendrier agricole du sud du Bénin [À VALIDER avec un agronome].

**Collecte** : questionnaires sur tablette ou téléphone (par exemple KoboToolbox/ODK), enquêteurs formés parlant fon, contrôle qualité.

**Plan B** (si financement ou éthique bloquent) : étude quasi-expérimentale sur données existantes (extension de la couverture mobile ou autre variation exogène à identifier) ; ou essai pilote plus petit présenté comme exploratoire. Décision à la porte G3.

### WP5 — Valorisation

Working paper sur une archive ouverte, mémoire, preprint technique pour le benchmark, dépôts sous licence ouverte, présentations, billet de blog. Porteur en premier auteur ; contributeurs crédités (§15).

## 8. Planning indicatif (M0 = démarrage, ajustable)

| Phase | Période | Contenu | Porte de passage |
|---|---|---|---|
| P0 | M0–M1 | WP0 cadrage | G0 : encadrant, dépôt, revue de littérature validés |
| P1 | M1–M4 | WP1–WP2 | G1 : audit de données validé ; résultats préliminaires reproductibles |
| P2 | M3–M6 | WP3 | G2 : benchmark réalisé ; seuil de fiabilité décidé |
| P3 | M6–M7 | Pilote terrain | G3 : go/no-go de l'essai principal (éthique, budget, puissance) |
| P4 | M8–M14 | Essai principal | G4 : ligne de fin collectée |
| P5 | M14–M18 | Analyse, rédaction, diffusion | G5 : article 2 soumis |

Les portes sont des décisions du porteur, prises sur un compte rendu écrit de l'exécutant.

## 9. Définition de « terminé » par volet

- **WP1/WP2** : un script exécute toute la chaîne, de la donnée brute aux tableaux et figures, sur une machine propre.
- **WP3** : un tiers envoie un vocal et reçoit une réponse correcte ; benchmark documenté.
- **WP4** : plan de pré-analyse enregistré ; données anonymisées et documentées ; résultats rapportés même s'ils sont nuls.

## 10. Environnement technique

- Python 3.10 ou plus ; pandas, statsmodels, linearmodels, arch, scikit-learn, LightGBM, PyTorch/Transformers, librosa, matplotlib ou plotly ; Quarto ou Jupyter pour les rapports.
- Calcul : poste personnel, Google Colab ou Kaggle pour un GPU gratuit ; l'inférence ASR reste légère (0,8 milliard de paramètres).
- Dépôt Git structuré : `data/` (brut non versionné, traité), `notebooks/`, `src/`, `reports/`, `docs/` (journal de décisions, fiches de lecture), `tests/`, `environment.yml`.
- Données sensibles (voix, enquêtes) hors du dépôt public, chiffrées.

## 11. Qualité et traçabilité

- **Journal de décisions** : date, décision, raison, alternatives.
- **Registre des données** : source, URL, version, date de téléchargement, licence.
- **Registre des hypothèses et limites.**
- Résultats clés recalculés indépendamment avant toute publication.
- Ne citer que des sources lues ; toute référence de ce document doit être retrouvée et vérifiée avant citation.

## 12. Éthique, droit et protection des données

- Le **Code du numérique du Bénin** (loi 2017-20 du 20 avril 2018, révisée par la loi 2020-35 du 6 janvier 2021, Livre V) encadre les données personnelles ; l'autorité est l'**APDP**. Les voix, numéros de téléphone et données de revenu sont des données personnelles : déterminer avec l'APDP ou un juriste les obligations (déclaration, consentement, conservation) [À CONFIRMER].
- Consentement éclairé en fon (oral enregistré ou écrit), droit de retrait, minimisation, anonymisation, pseudonymisation des numéros.
- Validation éthique par un comité académique, via l'encadrant ; aucune collecte de terrain avant.
- Prévenir les dommages : des prix mal reconnus peuvent induire en erreur ; le service demande confirmation, affiche l'incertitude et précise que les prix sont indicatifs.
- Respecter les conditions d'utilisation des données (Banque mondiale) et les licences des modèles.
- Ne pas réutiliser les données de JaimeMaLangue sans accord ; envisager un partenariat avec l'ASIN et l'IIDiA.

## 13. Risques

| Risque | Effet | Parade |
|---|---|---|
| Valeurs imputées dans RTFP | Conclusions biaisées | Audit, sous-échantillons observés, sources complémentaires |
| ASR insuffisant sur le vocabulaire de marché | Service peu fiable | Lexique contrôlé, confirmation, réponses préenregistrées, mesure honnête |
| Adaptateurs Griot modifiés | Résultats non reproductibles | Figer la révision, archiver les poids |
| Pas de financement terrain | Pas d'essai | Plan B, subventions, partenaires |
| Peu de grappes, faible puissance | Résultats non concluants | Pilote d'abord, calcul de puissance, rapporter les intervalles |
| Contamination entre bras | Effet sous-estimé | Grappes éloignées, zone tampon, mesure du partage |
| Charge pour une seule personne | Abandon | Phases courtes, portes, priorisation, recherche de renforts |
| Doublon avec des services existants | Perte d'effort | Cartographie en WP0, partenariats |
| Litige sur la propriété | Blocage | Accords écrits (§15) |

## 14. Ressources

- **Humaines à trouver** : encadrant ; enquêteurs parlant fon ; locuteurs natifs pour les enregistrements ; un agronome ou connaisseur des marchés ; un statisticien pour relire puissance et inférence ; un juriste en protection des données (consultation).
- **Matérielles** : ordinateur, connexion, téléphones ou tablettes de collecte, crédit de communication, stockage sécurisé.
- **Budget** : à chiffrer en WP0 (enquêteurs, déplacements, incitations, canal de messagerie, matériel, éthique). Aucun montant n'est supposé ici. Pistes de financement à rechercher et vérifier : bourses universitaires, programmes d'innovation pour jeunes, partenaires institutionnels.

## 15. Propriété intellectuelle et signature

- Le porteur est auteur principal et responsable du projet. Toute contribution (IA ou humaine) est créditée comme convenu par écrit.
- Licences proposées : code sous licence ouverte (MIT ou Apache-2.0) ; textes et données dérivées sous Creative Commons avec attribution ; données personnelles jamais publiées.
- Respecter les licences des tiers (Griot-ASR : Apache-2.0).
- Accords écrits avant tout partenariat (Bivariant, ASIN/IIDiA, université).

## 16. Informations manquantes à compléter par le porteur

Nom complet et université ; encadrant ; date limite du mémoire et temps disponible par semaine ; budget disponible ; zone et filière visées ; langues parlées ; équipement ; contacts existants (IndabaX, enseignants) ; compte Banque mondiale créé pour accéder aux données.

## 17. Références (liens relevés le 3 décembre 2026, à relire avant citation)

- Griot-ASR : https://huggingface.co/bivariant/GRIOT-ASR-W-0.8-ALL
- Griot-MT : https://huggingface.co/bivariant/Griot-MT-1.3B-ALL
- Bivariant (présentation) : https://www.wearetech.africa/fr/fils/tech-stars/benin-luc-alapini-aide-les-entreprises-a-deployer-des-applications-d-ia
- JaimeMaLangue : https://www.gouv.bj/article/3345/
- Real Time Food Prices, Bénin : https://microdata.worldbank.org/catalog/8636
- Andrée (2021), Estimating Food Price Inflation from Partial Surveys, PRWP 9886 : https://openknowledge.worldbank.org/bitstreams/790dd8ef-432d-5841-9b82-b29eea57b69d/download
- FEWS NET Bénin : https://fews.net/west-africa/benin
- FFR : https://arxiv.org/pdf/2006.09217 ; FonMTL : https://arxiv.org/pdf/2308.14280 ; FFSTC : https://ar5iv.labs.arxiv.org/html/2403.05488 ; tokenisation du fon : https://arxiv.org/pdf/2103.08052
- Aker et Fafchamps, Mobile Phone Coverage and Producer Markets : https://openknowledge.worldbank.org/server/api/core/bitstreams/715a1778-b990-555c-b9e5-903f9ceee50b/content
- Évaluation randomisée de SMS de prix (Esoko, Ghana) : https://novafrica.org/wp-content/uploads/2018/06/esoko_network_communication.pdf
- Essai randomisé d'une plateforme mobile, Ouganda : https://escholarship.org/content/qt6fp1r637/qt6fp1r637.pdf
- Évaluation e-Pact, Ghana : https://core.ac.uk/download/334600268.pdf
- INRAB, TIC et prix du riz au Bénin : https://ageconsearch.umn.edu/record/161261/files/Gildas%20M.%20Adjovi%20_%20Patrice%20Y.%20Adegbola%20et%20al.pdf
- Loi 2017-20, Code du numérique : https://sgg.gouv.bj/doc/loi-2017-20/download
- AgroPrix (VC4A) : https://vc4a.com/ventures/country/benin/?lang=fr

## 18. Consigne de passation (à copier pour une autre IA)

Tu reprends le projet AgroVoix Bénin pour le compte du porteur. Lis ce cahier des charges en entier. Commence par la phase P0. Ne passe jamais à la phase suivante sans validation écrite du porteur. N'invente aucune donnée ni référence ; vérifie chaque source. Demande les informations marquées [À CONFIRMER] ou listées au §16. Note chaque choix dans le journal de décisions. Explique tes choix en français clair, pour un étudiant de Master 1 en économétrie. Priorités : rigueur, reproductibilité, honnêteté sur les limites.

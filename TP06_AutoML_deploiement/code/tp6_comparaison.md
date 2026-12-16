# TP 6 — Comparaison H2O AutoML et FLAML

| Critere              | Manuel (TP 3)          | H2O AutoML                  | FLAML                 |
|----------------------|------------------------|-----------------------------|-----------------------|
| F1 sur le jeu test   | 0.8669                 | 0.8592                      | 0.8359                |
| Modele retenu        | foret 500 arbres (prof. 16), `fraude` v1 | Stacked Ensemble (10 modeles) | LightGBM (lgbm)  |
| Latence mediane      | 52.6 ms                | 256.9 ms                    | 8.1 ms                |
| Latence p95          | 89.3 ms                | 344.6 ms                    | 10.2 ms               |
| Taille du modele     | 21.0 Mo (model.skops)  | 4.6 Mo (+ serveur H2O)      | 0.04 Mo (43 Ko)       |
| Dependances en prod  | Python                 | Python + Java + serveur H2O | Python                |
| Explicabilite        | Bonne                  | Faible                      | Bonne                 |

Latences : `mlflow models serve` + `src/client.py` (50 appels, une transaction). La latence du modele
manuel a ete mesuree a part, dans les memes conditions (sorties dans `reports/tp6_mesures_complementaires.txt`) ;
FLAML remesure a cette occasion : 8.5 ms / 9.7 ms, coherent avec la premiere mesure.
Trois series du 15/12 (etapes 5 a 7 rejouees) : H2O 58.6 / 47.6 / 60.6 ms (serveur H2O deja charge),
260.5 ms juste apres le redemarrage d'H2O ; FLAML 14.3 / 9.5 / 10.9 / 9.0 ms. Ordre de grandeur constant :
H2O 5 a 30 fois plus lent que FLAML selon l'etat du serveur Java.
F1 et tailles : metriques et artefacts MLflow (experiences `tp3-registre` et `tp6-automl-deploiement`).

## Commentaire

H2O AutoML retient un Stacked Ensemble, qui combine plusieurs modeles. Il obtient
un bon F1, mais son explicabilite est faible : pour justifier un blocage de carte,
il faut analyser plusieurs modeles plutot qu'une regle simple.

FLAML retient un unique LightGBM. Son F1 est un peu inferieur (0.836 contre 0.859,
et 0.867 pour la foret manuelle), mais il est environ 31 fois plus rapide que H2O en
mediane (8.1 ms contre 256.9 ms) et 6 fois plus rapide que la foret manuelle (52.6 ms),
il pese 43 Ko contre 4.6 Mo et 21 Mo, et ne depend que de Python. Pour une decision de paiement en temps reel, FLAML est donc
le meilleur choix operationnel.

Apres redemarrage du serveur H2O, le endpoint MLflow du port 8100 repond avec une
erreur 400 car le modele H2O etait stocke en memoire. Il faut redemarrer le serveur
MLflow pour recharger le modele. FLAML n'est pas affecte car son modele est charge
dans son propre processus Python.

## Réponses courtes aux questions

Stacked Ensemble : méta-modèle combinant les prédictions de plusieurs modèles. Explication client difficile : pas une règle unique, mais une combinaison de dix modèles.

max_models, seed et l’exclusion de Deep Learning garantissent la reproductibilité. Avec max_runtime_secs=60, le nombre de modèles dépendrait de la vitesse/charge de la machine, donc les résultats changeraient.

H2O est lent car MLflow appelle un serveur Java externe, qui exécute un ensemble de modèles. FLAML exécute un seul LightGBM dans le processus Python. Pour un paiement en temps réel : FLAML.

Object not found montre que H2O est un service avec état : le modèle vivait en mémoire. Détecter la panne : health check avec prédiction test + alerte sur taux d’erreurs 400/5xx.

Je déploierais FLAML : F1 proche, latence très faible, dépendances minimales, explicabilité meilleure et exploitation plus simple.

Pour reconstruire H2O : script, données versionnées, graine, réglages AutoML, versions exactes de H2O et Java, et environnement Python.

H2O Flow permet d’explorer interactivement le leaderboard, les métriques et les importances des modèles AutoML.


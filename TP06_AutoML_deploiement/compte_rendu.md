# TP 6 : Créer et déployer un modèle via une plateforme AutoML

Chaîne complète en local : H2O-3 3.46.0.12 (Java 17) et son interface H2O Flow, registre MLflow, point de terminaison `mlflow models serve`, client de mesure. Puis la même chaîne avec FLAML 2.7.0. Données : jeu v1 (`../tp5-data/transactions_v1.csv`), découpage habituel (25 % de test, `random_state=42`). Sorties dans `resultats/`, captures dans `captures/`.

## 1. Fichiers de code

| Fichier | Rôle |
|---|---|
| `code/h2o_automl.py` | AutoML H2O reproductible (10 modèles, graine 42, sans Deep Learning, tri par AUC), journalisé et enregistré dans MLflow (`fraude-h2o`) |
| `code/flaml_automl.py` | FLAML reproductible (25 essais, graine 42), modèle sous-jacent enregistré dans MLflow (`fraude-flaml`, format cloudpickle) |
| `code/client.py` | envoie une transaction suspecte (8 500 MAD, client récent, nuit) puis mesure 50 appels (médiane, p95) |
| `code/tp6_comparaison.md` | tableau comparatif complété et commenté |

## 2. Résultats

**Étape 2 : AutoML H2O.** Exécution du 30/10 : `StackedEnsemble_AllModels_1_AutoML_2_20261030_105253`, **F1 test = 0,8592**, enregistré comme `fraude-h2o` version 1.

**Étape 3 : H2O Flow** (recherche relancée le 15/12, mêmes réglages ; captures `h2o_flow_classement.png`, `h2o_flow_xgboost2.png`) :

| Rang | Modèle | AUC (validation croisée) |
|---|---|---|
| 1 | StackedEnsemble_AllModels_1 | 0,987324 |
| 2 | StackedEnsemble_BestOfFamily_1 | 0,987016 |
| 3 | XGBoost_2 | 0,986852 |
| 4 | GBM_1 | 0,985400 |
| 5 | XGBoost_1 | 0,985229 |
| … | GBM_2, GBM_3, GBM_4, GLM_1, DRF_1, XRT_1 | 0,983 → 0,977 |

12 modèles (10 de base + 2 ensembles). EVENT LOG : « 5-fold cross-validation will be used », « Build control seed: 42 ». Importance des variables de XGBoost_2 : montant 1,000 > freq_24h 0,397 > ancienneté 0,380 > nuit 0,232.

| Matrice de XGBoost_2 | Fraudes reconnues | Fausses alertes |
|---|---|---|
| TRAINING METRICS | 403 / 434 | 45 / 3 316 |
| CROSS VALIDATION METRICS | 372 / 434 | 90 / 3 316 |

**Étape 4 : promotion et déploiement.** `fraude-h2o` et `fraude-flaml` portent l'alias `@production` (capture `mlflow_registre_h2o_flaml.png`). Le point de terminaison H2O se connecte au serveur : « Checking whether there is an H2O instance running at http://localhost:54321. connected. »

**Étapes 5 et 6 : appels et latence** (`resultats/client_8100_8101.txt`)

```
port 8100 (H2O)  : reponse : 200 {'predictions': [{'predict': 1, 'p0': 1.0e-06, 'p1': 0.999999}]}
port 8101 (FLAML): reponse : 200 {'predictions': [1]}
```

| Série | H2O médiane / p95 | FLAML médiane / p95 |
|---|---|---|
| 30/10 | 256,9 / 344,6 ms | 8,1 / 10,2 ms |
| 15/12, série 1 | 58,6 / 282,9 ms | 14,3 / 37,6 ms |
| 15/12, série 2 | 47,6 / 282,9 ms | 9,5 / 10,7 ms |
| 15/12, série 3 | 60,6 / 272,7 ms | 10,9 / 18,4 ms |
| 15/12, après redémarrage d'H2O | 260,5 / 272,8 ms | 9,0 / 10,2 ms |

FLAML : `lgbm`, **F1 test = 0,8359**. Même décision qu'H2O, 5 à 30 fois plus vite selon l'état du serveur Java.

**Étape 7 : panne contrôlée** (`resultats/etape7_panne.txt`)

```
H2O redémarré, point de terminaison 8100 inchangé :
reponse : 400
H2OKeyNotFoundArgumentException:
Object 'StackedEnsemble_AllModels_1_AutoML_2_20261030_105253' not found in function: predict for argument: model
mlflow models serve relancé  -> reponse : 200 (le modèle est rechargé dans le nouveau serveur)
FLAML (8101) pendant ce temps -> reponse : 200 {'predictions': [1]} : non concerné
```

**Étape 8 : comparaison** (`code/tp6_comparaison.md`)

| Critère | Manuel (TP 3) | H2O AutoML | FLAML |
|---|---|---|---|
| F1 sur le jeu de test | 0,8669 | 0,8592 | 0,8359 |
| Modèle retenu | forêt 500 arbres, profondeur 16 | Stacked Ensemble (10 modèles) | LightGBM |
| Latence médiane | 52,6 ms | 47,6 à 260,5 ms | 8,1 à 14,3 ms |
| Taille du modèle | 21,0 Mo | 4,6 Mo + serveur H2O | 43 Ko |
| Dépendances en production | Python | Python + Java + serveur H2O | Python |
| Explicabilité | bonne (SHAP exact) | faible | bonne |

## 3. Remarques

- **F1 d'H2O : 0,8592** au lieu de 0,8464 dans l'énoncé. Sur le classement relancé, les modèles GBM, GLM, DRF et XRT ont exactement les AUC de l'énoncé. Seuls les XGBoost diffèrent légèrement (XGBoost_2 : 0,986852 contre 0,985935) : leur implémentation varie selon le système (macOS ici). Le Stacked Ensemble, qui les combine, hérite de cet écart.
- **Port MLflow 5001** (5000 pris par AirPlay sous macOS), via `MLFLOW_TRACKING_URI=http://127.0.0.1:5001`.
- **Latences** : la première série du 30/10 (256,9 ms) correspond à un serveur H2O « froid ». Le 15/12, le serveur venait d'exécuter une recherche AutoML et répondait en 50 à 60 ms. Juste après un redémarrage, on retrouve 260 ms. FLAML reste stable autour de 10 ms.

## 4. Réponses aux questions

**Q1. Stacked Ensemble.** C'est un **méta-modèle** : il apprend à combiner les prédictions de tous les modèles de base (ici 10 : XGBoost, GBM, GLM, forêts), à partir de leurs prédictions en validation croisée. Il gagne quelques millièmes d'AUC, mais une décision n'est plus une règle ou un jeu de coefficients : c'est une combinaison de dix modèles. Pour expliquer à la cliente pourquoi sa carte a été bloquée, il faudrait remonter dans chacun. H2O ne fournit d'ailleurs pas de contributions SHAP pour les Stacked Ensembles (TP 8). On ne peut pas donner simplement la raison et le contrefactuel exigés pour une décision automatisée (loi 09-08).

**Q2. `max_models`, `seed`, sans Deep Learning.** Un budget **en nombre de modèles** avec une **graine** fixe rend la recherche déterministe : relancée, elle produit les mêmes modèles et les mêmes scores. Nous avons retrouvé exactement les AUC de l'énoncé pour les familles hors XGBoost. Le Deep Learning d'H2O est exclu parce qu'il n'est pas reproductible par défaut (calcul parallèle). Avec `max_runtime_secs=60`, le nombre de modèles entraînés dépend de la vitesse et de la charge de la machine : « deux exécutions, deux scores ». On perd la reproductibilité et la possibilité de comparer les résultats entre postes ou dans le temps.

**Q3. Latence 5 à 50 fois plus élevée.** Pour H2O, chaque appel MLflow convertit les données, les **envoie au serveur Java** H2O (une autre application, par HTTP), qui exécute un ensemble de plus de dix modèles, puis rapatrie le résultat. FLAML exécute **un seul LightGBM dans le même processus Python**, sans aller-retour réseau. Pour autoriser un paiement en temps réel, on choisit **FLAML** : environ 10 ms, stable, sans dépendance à un serveur externe.

**Q4. « Object … not found ».** Le service H2O est **à état** : le modèle ne vit que dans la **mémoire du serveur H2O**, et le point de terminaison MLflow n'en est qu'un relais. Au redémarrage d'H2O, le modèle disparaît alors que le point de terminaison continue de répondre… par une erreur 400. Le service dépend donc d'un composant externe qui n'est pas surveillé. Pour détecter automatiquement la panne (TP 7) : un **contrôle périodique qui fait une vraie prédiction** de test, pas seulement un `ping`. C'est le flux Node-RED « Surveiller le modèle » : appel toutes les 10 s, nœud `catch`, alerte horodatée dans `reports/alertes.log`. On ajoute une alerte sur le taux de réponses 4xx/5xx, et une sonde de disponibilité qui appelle `/invocations` pour que l'orchestrateur relance le service.

**Q5. Quel modèle déployer ?** **FLAML**, bien que le réglage manuel ait le meilleur F1. L'écart (0,836 contre 0,867) est de l'ordre de 3 points. FLAML l'emporte sur les autres critères : **latence** (environ 10 ms contre 50 à 260 ms), **taille** (43 Ko contre 4,6 et 21 Mo), **dépendances** (Python seul, sans serveur Java), **robustesse** (service sans état, insensible aux redémarrages : étape 7), **explicabilité** (un seul arbre de boosting, compatible SHAP) et **reproductibilité** (budget en essais avec graine). H2O est écarté pour la production : lent, à état et difficile à expliquer.

**Q6. Reconstruire le modèle H2O dans deux ans.** Il faut conserver :
- le **script** `h2o_automl.py` versionné dans Git (commit) ;
- les **données versionnées** avec DVC (md5 `6203c871…`) et le découpage (`test_size=0.25`, `random_state=42`) ;
- les **réglages** (`max_models=10`, `seed=42`, `exclude_algos=['DeepLearning']`, `sort_metric='AUC'`) ;
- la **version exacte** d'H2O (3.46.0.12) et de Java (17), l'environnement Python (versions de scikit-learn, pandas, MLflow) ;
- le **système d'exploitation et l'architecture** : nous avons constaté que les XGBoost d'H2O ne donnent pas les mêmes scores sous macOS ;
- le **modèle binaire** dans le registre MLflow, lisible seulement par la même version d'H2O, l'export MOJO autonome étant refusé par la version open source.

## 5. Livrables

| Livrable | Où |
|---|---|
| Scripts `h2o_automl.py`, `flaml_automl.py`, `client.py` | `code/` |
| Captures H2O Flow : classement, fiche d'un modèle avec importance des variables | `captures/h2o_flow_classement.png`, `captures/h2o_flow_xgboost2.png` |
| Capture du registre MLflow (`fraude-h2o`, `fraude-flaml`, alias production) | `captures/mlflow_registre_h2o_flaml.png` |
| Sorties du client sur les deux ports, erreur de l'étape 7 | `resultats/client_8100_8101.txt`, `resultats/etape7_panne.txt` |
| Tableau `tp6_comparaison.md` complété et commenté | `code/tp6_comparaison.md` (+ `resultats/tp6_mesures_complementaires.txt`) |
| Compte rendu | ce document |

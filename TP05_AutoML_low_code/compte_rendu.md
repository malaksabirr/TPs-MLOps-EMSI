# TP 5 : Explorer les plateformes AutoML et low-code

Quatre façons d'obtenir un modèle de fraude sur le même jeu : réglage manuel (TP 3), FLAML (Python), Orange 3.40 et KNIME 5.12 (sans code). Sorties brutes dans `resultats/`.

## 1. Fichiers

| Fichier | Rôle |
|---|---|
| `code/reference.py` | référence : régression logistique |
| `code/automl.py` | recherche FLAML avec un budget en secondes, journalisée dans MLflow (`tp5-automl`) |
| `resultats/flaml.log` | journal d'audit de la recherche FLAML (une ligne JSON par essai) |
| `fraude-tp5.ows` | workflow Orange : File → Data Sampler → Test and Score (5 modèles), Preprocess, Confusion Matrix, ROC, Save Model, Predictions |
| `fraude-gb.pkcls` | modèle Gradient Boosting sauvegardé par Orange (285 Ko, 100 arbres) |
| `tp5-fraude.knwf` | export du workflow KNIME (14 nœuds : CSV Reader → Number to String → Table Partitioner → 3 couples Learner/Predictor → 3 Scorers, composant AutoML → Workflow Writer) |
| `comparatif.md` | tableau comparatif (étape 11) |

## 2. Résultats

**Étape 1 : référence.** `reference F1 = 0.7407` (régression logistique).

**Étape 2 : FLAML, trois budgets** (MLflow `tp5-automl`, deux séries identiques)

| Budget | Modèle retenu | F1 |
|---|---|---|
| 10 s | lgbm | 0,8736 |
| 60 s | lgbm | 0,8636 |
| 120 s | lgbm | 0,8636 |

Douze fois plus de calcul n'apporte rien ici, et le budget de 10 s fait même un peu mieux sur le jeu de test : le rendement du calcul est fortement décroissant. Un budget **en secondes** n'est pas reproductible : le nombre d'essais dépend de la vitesse de la machine.

**Étape 3 : audit de la recherche** (`resultats/etape3_flaml_audit.txt`)

```
modeles essayes : ['lgbm', 'rf', 'xgboost', 'extra_tree', 'xgb_limitdepth', 'sgd', 'lrl1']
meilleure config : {'n_estimators': 155, 'num_leaves': 4, 'learning_rate': 0.606, ...}
reports/flaml.log : 8 lignes (7 essais + la ligne du meilleur essai)
```

**Étapes 4 à 6 : Orange.** Données : `fraude` en *target / categorical*, `nuit` détectée *categorical*. Data Sampler 75 % stratifié et reproductible (3 750 | 1 250). Test on test data, classe cible 1. Scores recalculés avec le moteur d'Orange 3.40 et les réglages du workflow enregistré (`resultats/orange_test_and_score.txt`) :

| Modèle | AUC | CA | F1 | Préc. | Rappel |
|---|---|---|---|---|---|
| Logistic Regression | 0,979 | 0,952 | 0,781 | 0,811 | 0,754 |
| kNN (sans normalisation) | 0,825 | 0,904 | **0,478** | 0,625 | 0,387 |
| Tree | 0,845 | 0,950 | 0,756 | 0,857 | 0,676 |
| Random Forest (10 arbres) | 0,977 | 0,958 | 0,813 | 0,831 | 0,796 |
| Gradient Boosting | 0,989 | 0,965 | **0,837** | 0,883 | 0,796 |
| *Après amélioration :* kNN normalisé | 0,965 | 0,953 | **0,785** | 0,812 | 0,761 |
| *Après amélioration :* Random Forest 100 arbres | 0,984 | 0,963 | **0,833** | 0,858 | 0,810 |

Matrice de confusion du Gradient Boosting (1 250 lignes de test) :

|  | prédit 0 | prédit 1 | total |
|---|---|---|---|
| réel 0 | 1 093 | 15 | 1 108 |
| réel 1 | 29 | 113 | 142 |

113 fraudes détectées sur 142, 29 fraudes manquées, 15 fausses alertes. Modèle sauvegardé : `models/fraude-gb.pkcls`.

**Étapes 7 à 9 : KNIME.** Les sorties des trois Scorers enregistrées dans le workflow (exécution du 27/10/2026) :

| Modèle | Matrice (réel 1 détecté / manqué ; fausses alertes) | Précision | Rappel | F1 |
|---|---|---|---|---|
| Logistic Regression | 0 / 142 ; 0 | — | 0 | **0** |
| Random Forest | 5 / 137 ; 1 | 0,833 | 0,035 | **0,068** |
| Gradient Boosted Trees | 54 / 88 ; 12 | 0,818 | 0,380 | **0,519** |

Les points de contrôle sont respectés : total 1 250, 142 fraudes, 1 108 transactions normales. Les F1 sont en revanche anormaux (voir remarques). **Étape 10** : le composant AutoML s'est exécuté et a écrit son workflow de déploiement dans `models/knime-automl`. Le modèle retenu est **XGBoost**, précédé d'une normalisation et d'un traitement des valeurs manquantes. Son score n'est visible que dans la vue du composant.

## 3. Remarques

- **Jeu de données.** Orange a lu `data/transactions.csv`, qui était déjà la v2 du TP 4 (montants × 1,3). Tous les scores sont identiques sur les deux versions, sauf le kNN sans normalisation, qui dépend de l'échelle : 0,491 sur la v2, 0,478 sur la v1, comme dans l'énoncé. Le tableau ci-dessus donne les valeurs de la v1.
- **KNIME.** Le nœud de régression logistique affiche lui-même l'avertissement « The algorithm did not reach convergence after the specified number of epochs … Did you properly normalize the numerical features? ». Le solveur SAG, sans normalisation du montant (jusqu'à plusieurs milliers de MAD), n'a pas convergé, et le modèle répond toujours « 0 ». Le nœud Gradient Boosted Trees signale « Loading model settings failed: String for key "splitCriterion" not found » : ses réglages n'ont pas été rechargés correctement. **À refaire dans KNIME** : solveur *IRLS* (ou nœud *Normalizer* avant le Learner), puis reconfiguration des nœuds d'arbres avec les réglages de l'énoncé et réexécution (Shift+F7). Le mode batch de KNIME n'étant pas installé, cette réexécution ne peut se faire que dans l'interface.

## 4. Tableau comparatif (étape 11)

Voir `comparatif.md` : manuel 0,8669 · FLAML 60 s 0,8636 · Orange GB 0,837 · KNIME GBT 0,519 (réglages à corriger) · composant AutoML KNIME : XGBoost.

## 5. Réponses aux questions

**Q1. kNN : CA 0,904 mais F1 0,478.** Seules 11,4 % des transactions sont des fraudes : répondre toujours « pas de fraude » donne déjà 0,886 d'exactitude. La CA est dominée par la classe majoritaire et cache le fait que le kNN ne retrouve que 38,7 % des fraudes (rappel 0,387), soit six fraudes manquées sur dix. Le F1 combine précision et rappel sur la classe fraude : il révèle le problème. Le kNN décide par **distance**. Sans normalisation, le montant (des centaines à des milliers de MAD) écrase l'ancienneté (0 à 120), la fréquence (1 à 10) et la nuit (0 ou 1) : les voisins sont choisis presque uniquement sur le montant. Après standardisation (moyenne 0, écart-type 1), chaque variable pèse autant et le F1 passe à **0,785**.

**Q2. « Replicable training ».** Sans graine fixe, deux exécutions identiques donnent deux modèles et deux scores différents. On ne sait plus si un écart vient d'un changement de réglage ou du hasard. Une régression devient invisible, un résultat ne peut être ni audité ni reconstruit, et la comparaison des expérimentations perd son sens. Les réglages équivalents : dans KNIME, *Use static random seed* dans le Random Forest Learner et *fixed random seed* (42) dans le Table Partitioner ; dans scikit-learn, `random_state=42` ; dans FLAML, `seed=42`, avec un budget en nombre d'essais (`max_iter`) plutôt qu'en secondes (TP 6).

**Q3. 29 fraudes manquées ou 15 fausses alertes ?** Les **29 fraudes manquées** coûtent le plus cher à la banque : montant perdu ou remboursé, frais de litige, atteinte à la confiance. Une fausse alerte coûte une vérification et une gêne pour le client. Pour déplacer l'équilibre, on **abaisse le seuil de décision** (par exemple 0,3 au lieu de 0,5) : on détecte plus de fraudes au prix de plus de fausses alertes. On peut aussi pondérer les classes (`class_weight`) ou optimiser le seuil selon les coûts réels (widget *Calibrated Learner* dans Orange).

**Q4. Number to String.** Les Learners de classification de KNIME exigent une **cible nominale** (des catégories). Une colonne d'entiers est vue comme une quantité et n'apparaît pas dans la liste *Target column*. Dans Orange, le geste équivalent est de régler `fraude` en **categorical** et **target** dans le widget File. Si on l'oublie, Orange fait une **régression** : Test and Score affiche MSE et RMSE au lieu du F1. Dans KNIME, la cible n'est pas proposée et le nœud reste au rouge.

**Q5. Composant AutoML de KNIME et FLAML.** Le composant KNIME automatise la préparation des données (normalisation, valeurs manquantes), l'entraînement de plusieurs familles (régression logistique, arbre, forêt, GBT, XGBoost…), le réglage par validation croisée, le choix du meilleur selon la métrique et la **livraison d'un workflow de déploiement** (prétraitement + modèle). FLAML automatise le choix de la famille et des hyperparamètres dans un budget, puis renvoie le meilleur estimateur et sa configuration. Restent à notre charge, pour FLAML : préparation, découpage, choix de la métrique, journalisation (MLflow), export et mise en service ; pour KNIME : la cible, la métrique, les familles à exclure et la mise en service (KNIME Business Hub). Côté trace : FLAML laisse un journal ligne par ligne (`log_file_name` → `reports/flaml.log` : configuration, perte de validation, durée de chaque essai) plus nos exécutions MLflow. KNIME laisse la vue du composant (classement) et le workflow de déploiement écrit, mais pas de journal d'essais versionnable par défaut.

**Q6. Versionner les trois fichiers.** `fraude-tp5.ows` est un fichier **texte XML** de 16 Ko : il va dans **Git**, comme du code. `tp5-fraude.knwf` est une **archive binaire** : **DVC** (`dvc add`) ou Git LFS ; ou bien on commite le dossier du workflow (fichiers `workflow.knime` et `settings.xml`, en XML). `fraude-gb.pkcls` est un **modèle binaire** : **DVC** comme `model.pkl` au TP 4, et idéalement le registre MLflow. Il manque à Orange et à KNIME Analytics Platform une **mise en service** : une API REST, l'authentification, la surveillance, la gestion des versions déployées, la montée en charge. Orange s'arrête au fichier `.pkcls`, qu'il faut servir avec du code Python (FastAPI, TP 10) et la dépendance Orange. KNIME renvoie vers KNIME Business Hub, l'offre serveur payante.

**Q7. Le low-code est-il remis en cause ?** Non. L'écart (0,867 contre 0,837) est faible, et le low-code apporte autre chose : il est **rapide à prendre en main**, **visuel** (le processus se lit d'un coup d'œil), accessible à des profils non développeurs, et idéal pour explorer, comparer et prototyper. On le recommande aux **analystes et équipes métier**, pour la formation, les preuves de concept et les études ponctuelles. Pour un service critique en production (latence, CI/CD, versionnement fin, surveillance), on industrialise ensuite en code.

## 6. Livrables

| Livrable | Où |
|---|---|
| `src/automl.py`, trois exécutions MLflow, `reports/flaml.log` | `code/automl.py`, expérience `tp5-automl`, `resultats/flaml.log` |
| Orange : `.ows`, `.pkcls` | `fraude-tp5.ows`, `fraude-gb.pkcls` |
| Orange : scores avant et après amélioration, matrice de confusion | `resultats/orange_test_and_score.txt` (captures d'écran à faire dans l'interface) |
| KNIME : `tp5-fraude.knwf` | `tp5-fraude.knwf` |
| KNIME : trois Scorers, composant AutoML | section 2 (matrices extraites du workflow) ; captures à refaire après correction |
| Tableau comparatif | `comparatif.md` |
| Compte rendu | ce document |

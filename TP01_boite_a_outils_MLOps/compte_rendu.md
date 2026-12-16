# TP 1 : Découvrir la boîte à outils MLOps

Jeu de données du module : `data/transactions.csv`, 5 000 transactions, 568 fraudes (graine 7). Les exécutions sont dans l'expérience MLflow `tp1-decouverte` (base `mlflow.db`, artefacts dans `mlartifacts/`).

## 1. Fichiers de code

| Fichier | Rôle |
|---|---|
| `code/donnees.py` | génère le jeu synthétique (5 000 lignes, graine fixe : même jeu pour toute la promotion) |
| `code/train.py` | entraîne une forêt aléatoire (`n_estimators`, `max_depth` en arguments) et journalise dans MLflow (`autolog` + métrique `f1_test`) |
| `code/run_tp1.sh` | rejoue tout le TP en une commande : données puis les cinq entraînements |
| `code/transactions.csv.dvc` | pointeur DVC du jeu de données (étape 7) |

## 2. Résultats

**Installation.** MLflow 3.16, DVC 3.67, scikit-learn 1.9.1 dans l'environnement `.venv`. Serveur de suivi : `mlflow server --backend-store-uri sqlite:///mlflow.db`.

**Étapes 3 et 4 : cinq exécutions comparées** (capture `captures/mlflow_comparaison_5_executions.png`) :

| Exécution | n_estimators | max_depth | F1 test | Durée |
|---|---|---|---|---|
| rf-100-4 | 100 | 4 | 0,6634 | 8,6 s |
| rf-200-8 | 200 | 8 | 0,8549 | 8,8 s |
| rf-300-12 | 300 | 12 | 0,8636 | 8,6 s |
| rf-500-16 | 500 | 16 | **0,8669** | 10,2 s |
| rf-600-24 | 600 | 24 | 0,8636 | 11,1 s |

Le gain s'écrase après 300 arbres : de 300/12 à 600/24, le F1 ne bouge que de 0,003 alors que la durée augmente de 29 %. Les scores d'apprentissage valent 1,0 dès la profondeur 12 : le modèle apprend parfaitement ses données, seul le score de test compte.

**Étape 5 : registre.** La meilleure exécution (rf-500-16, run `c05f5af0…`) est enregistrée sous `fraude-tp1`, version 1, avec l'alias `@production` (capture `captures/mlflow_models_fraude-tp1_production.png`).

**Étape 6 : rechargement par alias.**

```
m = mlflow.pyfunc.load_model('models:/fraude-tp1@production')
prediction : [1]        # 1 = transaction suspecte (8 500 MAD, client récent, de nuit)
```

**Étape 7 : pointeur DVC** (commité dans le premier commit `9ecad9b`) :

```
outs:
- md5: 6203c87193e8cda3ca48b453c49dbca0
  size: 80901
  hash: md5
  path: transactions.csv
```
97 octets pour un fichier de 80 901 octets.

**Étape 8 : automatisation.** `./run_tp1.sh` a rejoué les cinq entraînements d'affilée (seconde série de l'expérience, de 11:56:43 à 11:57:51, mêmes F1 qu'à la main).

## 3. Remarques

- **Port du serveur.** Le TP a été fait sur le port 5000. Sur macOS, ce port est désormais occupé par le récepteur AirPlay : le serveur MLflow du projet tourne depuis sur le port 5001 (scripts des TP suivants).
- **rf-600-24 : 0,8636** au lieu de 0,8631 dans l'énoncé (4e décimale, différence de version de scikit-learn).
- **Signature du modèle.** Avec MLflow 3.16, le code de l'étape 6 tel quel (`'montant': 8500`, un entier) est refusé : « Incompatible input types for column montant. Can not safely convert int64 to float64 ». Le modèle enregistré porte un schéma d'entrée (`montant: double`). Avec `'montant': 8500.0`, la prédiction vaut bien `[1]`.

## 4. Réponses aux questions

**Q1. Paramètre et métrique.** Un **paramètre** est un réglage fixé *avant* l'entraînement, enregistré une fois par exécution : `n_estimators = 300`, `max_depth = 12`. Une **métrique** est un résultat *mesuré* pendant ou après l'entraînement, qui sert à comparer les exécutions et peut être enregistrée plusieurs fois (par époque, par exemple) : `f1_test = 0,8636`. Le paramètre décrit ce qu'on a essayé, la métrique ce qu'on a obtenu.

**Q2. F1 proches, durées différentes.** On promeut la plus **rapide et la plus simple**. Exemple mesuré : rf-300-12 et rf-600-24 ont le même F1 (0,8636), mais la seconde dure 11,1 s contre 8,6 s et contient deux fois plus d'arbres. Un écart de F1 de quelques millièmes n'est pas significatif sur 142 fraudes de test, alors qu'un modèle plus gros coûte à chaque prédiction : latence, mémoire, taille du fichier, coût d'entraînement. À qualité égale, on choisit le modèle le moins coûteux à servir et à réentraîner.

**Q3. Alias plutôt que numéro de version.** Le service d'inférence charge `models:/fraude-tp1@production` sans connaître ni le chemin du fichier ni le numéro de version. Pour promouvoir un nouveau modèle ou revenir en arrière, il suffit de **déplacer l'alias** dans le registre : le code du service ne change pas et n'a pas à être redéployé. Le choix de la version à servir devient une décision de gestion, tracée dans le registre, et non une modification de code.

**Q4. Contenu du fichier `.dvc`.** Il contient l'**empreinte md5** du fichier (`6203c871…`), sa **taille** (80 901 octets), le type d'empreinte (`md5`) et le **chemin** (`transactions.csv`). Il ne contient aucune donnée : c'est un pointeur de 97 octets. Git ne doit pas suivre le CSV lui-même : chaque version d'un fichier volumineux resterait à vie dans l'historique, et chaque clone téléchargerait toutes les versions. Les différences ligne à ligne d'un fichier de données n'ont pas de sens, et les données peuvent être confidentielles. Git versionne le pointeur, DVC stocke le contenu dans son cache et sur un stockage distant.

**Q5. Informations à journaliser en plus.** (1) La **version exacte des données** : l'empreinte md5 du fichier ou la version DVC. Ici, le même code donne d'autres résultats sur la v2 du TP 4. (2) Le **commit Git du code** qui a produit l'exécution. Il serait aussi utile de journaliser les graines aléatoires (`random_state=42` du découpage) et les versions des bibliothèques (scikit-learn 1.9.1, Python), qui changent les scores à la 4e décimale.

## 5. Livrables

| Livrable | Où |
|---|---|
| Dépôt `tp-mlops` avec Git initialisé et premier commit | commit `9ecad9b` (« TP1-TP2 ») |
| Capture de la comparaison des cinq exécutions | `captures/mlflow_comparaison_5_executions.png` |
| Capture de l'onglet Models (version et alias) | `captures/mlflow_models_fraude-tp1_production.png` |
| Script `run_tp1.sh` fonctionnel | `code/run_tp1.sh` |
| Sorties brutes | `resultats/resultats_tp1.txt` |
| Compte rendu (cinq questions) | ce document |

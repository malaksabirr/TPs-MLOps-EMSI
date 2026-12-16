# TP 4 : Versionner données et expérimentations avec DVC

Dépôt `tp-mlops`, DVC 3.67.1. Stockage distant : un dossier local, `/Users/mac/dvcstore`. Les sorties brutes de chaque étape sont dans `resultats/`. Les étapes 1, 4, 6, 7 et 8 ont été rejouées le 15/12/2026 dans un **clone de démonstration** du dépôt, pour ne pas modifier l'espace de travail.

## 1. Fichiers de code

| Fichier | Rôle |
|---|---|
| `code/dvc.yaml` | pipeline en trois étapes (`preparer` → `entrainer` → `evaluer`) : commandes, dépendances, paramètres, sorties, métriques |
| `code/params.yaml` | paramètres suivis par DVC (`preparation.*`, `entrainement.*`, `validation.seuil_f1`) |
| `code/dvc.lock` | empreintes de chaque dépendance et de chaque sortie au dernier `dvc repro` |
| `code/transactions.csv.dvc` | pointeur du jeu de données (v2) |
| `code/config` | configuration DVC (`.dvc/config`) : stockage distant `local` par défaut |
| `code/src/preparer.py`, `entrainer.py`, `evaluer.py` | les trois scripts du TP 2 repris tels quels |

## 2. Résultats

**Étape 1 : le gros fichier dans Git** (`resultats/etape1_gros_fichier.txt`)

| Moment | Taille |
|---|---|
| `data/gros.csv` (2 millions de lignes) | 31 Mo |
| `.git` avant le commit | 20 Mo |
| `.git` après le commit | 34 Mo |
| `.git` après `git reset --hard HEAD~1` et suppression | **34 Mo** : la taille ne redescend pas |

**Étapes 2 et 3 : deux versions des données, étiquetées v1 et v2**

| Version | Tag | md5 | Taille |
|---|---|---|---|
| v1 | `v1` (commit `4171c5a`) | `6203c87193e8cda3ca48b453c49dbca0` | 80 901 octets |
| v2 (montants × 1,3) | `v2` (commit `8c02fa4`) | `06a6b2728dcfb78f575b97597a72cc9a` | 81 373 octets |

Le pointeur `.dvc` fait 97 octets. Le tag `v3` (commit `4d5eb9c`) marque le pipeline complet.

**Étape 4 : retour arrière complet** (`git checkout` + `dvc checkout`, toujours par paire)

```
v1   : montant,anciennete,freq_24h,nuit,fraude   ->  493.42,4,3,0,0
main : montant,anciennete,freq_24h,nuit,fraude   ->  641.45,4,3,0,0
493.42 x 1.3 = 641.45 : le couple code + données est cohérent.
```

**Étape 5 : `dvc dag`** affiche `data/transactions.csv.dvc → preparer → entrainer → evaluer` (`resultats/etape5_dvc_dag.txt`).

**Étape 6 : cache et déclenchement ciblé** (`resultats/etape6_cache.txt`)

```
dvc repro            -> Stage 'preparer' / 'entrainer' / 'evaluer' didn't change, skipping
max_depth 12 -> 6
dvc repro            -> Stage 'preparer' didn't change, skipping
                        Running stage 'entrainer' ; Running stage 'evaluer'
dvc metrics show     -> f1 0.8306 · precision 0.9035 · recall 0.7687
```

**Étape 7 : trois expérimentations sans commit** (`dvc exp show --only-changed`)

| Expérimentation | n_estimators | max_depth | F1 | Précision | Rappel |
|---|---|---|---|---|---|
| main (référence) | 300 | 12 | 0,8636 | 0,8769 | 0,8507 |
| balmy-hulk | 300 | 8 | 0,8594 | 0,9016 | 0,8209 |
| pudgy-magi | 300 | 16 | 0,8626 | 0,8828 | 0,8433 |
| licht-coat | 600 | 20 | 0,8593 | 0,8760 | 0,8433 |

`dvc metrics diff HEAD` : F1 −0,0043 pour la dernière expérimentation. `git log` est resté sur le même commit : l'historique reste propre.

**Étape 8 : travail en équipe** (`resultats/etape8_clone_pull_md5.txt`)

```
git clone tp-mlops collegue ; ls data/         -> transactions.csv.dvc (le CSV n'est pas là)
dvc pull                                       -> A data/transactions.csv ... 5 files fetched and 4 files added
md5 chez nous      : 06a6b2728dcfb78f575b97597a72cc9a
md5 chez le collègue : 06a6b2728dcfb78f575b97597a72cc9a   (= empreinte du pointeur commité)
```

## 3. Remarques

- **Stockage distant** dans `/Users/mac/dvcstore` plutôt que `/tmp/dvcstore` : sous macOS, `/tmp` est vidé au redémarrage.
- **Première ligne du jeu** : 493,42 → 641,45 chez nous, contre 339,34 → 441,14 dans l'énoncé. Le rapport × 1,3 est le même, ligne par ligne, et l'empreinte de la v1 est celle de l'énoncé.
- `data/prepare` et `models/model.pkl` sont aussi sous DVC (commit `29ca061`) : seuls `dvc.lock`, les pointeurs et `reports/metrics.json` (`cache: false`) sont suivis par Git.
- Conséquence de la v2 pour la suite : le jeu courant du projet est la v2, montants × 1,3. Les résultats globaux ne changent pas (le F1 d'une forêt ne dépend pas de l'échelle). En revanche, un dossier fixe comme celui de Mme Benali (1 800 MAD) passe de 0,8899 à 0,6738 : voir TP 8.

## 4. Réponses aux questions

**Q1. Pourquoi `.git` ne redescend pas.** Un commit enregistre le contenu du fichier comme un objet de l'historique. `git reset --hard HEAD~1` ne fait que déplacer l'étiquette de la branche : l'objet de 31 Mo reste dans `.git`, et il reste joignable par le reflog. Mesure : 20 Mo → 34 Mo → **34 Mo** après annulation. S'il avait été poussé, chaque collègue le téléchargerait à chaque clone, pour toujours. Seule une réécriture de l'historique, lourde et dangereuse sur un dépôt partagé, l'en retirerait.

**Q2. Contenu du `.dvc` et emplacement des données.** Le fichier `.dvc` contient l'empreinte md5, la taille, le type d'empreinte et le chemin : 97 octets, aucune donnée. Les données réelles sont dans le **cache DVC** local (`.dvc/cache/files/md5/06/a6b272…`, rangé par empreinte) et sur le **stockage distant** (`/Users/mac/dvcstore/files/md5/…`) après `dvc push`. Le répertoire de travail n'en contient qu'une copie ou un lien.

**Q3. `git checkout v1` sans `dvc checkout`.** Le code et le pointeur reviennent à la v1, mais le fichier `data/transactions.csv` reste celui de la v2 (`dvc status` le signale « modified »). Le collègue fait alors tourner le code de la v1 sur les données de la v2 sans s'en apercevoir. Il obtient des métriques qui ne correspondent à aucune version réelle et tire de fausses conclusions. Le risque est aussi de commiter par erreur un pointeur incohérent.

**Q4. Pourquoi la préparation n'est pas rejouée.** DVC compare les empreintes des dépendances et des paramètres **déclarés pour chaque étape**. `preparer` dépend de `src/preparer.py`, `data/transactions.csv` et `preparation.test_size` / `random_state` : rien n'a changé, l'étape est sautée et ses sorties viennent du cache. `entrainer` déclare `entrainement.max_depth` : elle est rejouée. `evaluer` dépend de `models/model.pkl`, qui a changé : elle est rejouée à son tour.

**Q5. DVC et MLflow.** Ils se recouvrent un peu : tous deux savent suivre des paramètres et des métriques (`dvc exp show`, exécutions MLflow). Leurs rôles sont pourtant différents. **DVC** versionne les **données et le pipeline** avec Git : il garantit qu'on peut reconstruire exactement un résultat à partir d'un commit, avec le cache, le déclenchement ciblé et le stockage distant. **MLflow** est le **journal et le registre** : interface de comparaison, artefacts, registre de modèles avec alias, mise en service. On utilise les deux : DVC répond à « avec quelles données et quel code ce modèle a-t-il été produit ? », MLflow à « comment se comparent les essais, et quelle version est en production ? ».

## 5. Livrables

| Livrable | Où |
|---|---|
| Dépôt avec `dvc.yaml`, `params.yaml`, `dvc.lock` et les fichiers `.dvc` | dépôt `tp-mlops`, tags `v1`, `v2`, `v3` ; copies dans `code/` |
| Sortie des deux `dvc repro` consécutifs (exécution puis cache) | `resultats/etape6_cache.txt` |
| Tableau `dvc exp show` des trois expérimentations | `resultats/etape7_experimentations.txt` |
| Preuve du clone + `dvc pull` avec empreintes md5 identiques | `resultats/etape8_clone_pull_md5.txt` |
| Compte rendu | ce document |

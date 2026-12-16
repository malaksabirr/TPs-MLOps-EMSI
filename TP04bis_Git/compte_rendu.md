# TP 4 bis : Prendre en main Git (et ses équivalents DVC)

Dépôt `~/tp-git/atelier-git`, Git 2.x et DVC 3.67.1. Le « serveur » est un dépôt nu (`~/tp-git/serveur.git`), le collègue travaille dans `~/tp-git/collegue`. Les sorties de chaque étape sont dans `resultats/`.

## 1. Fichiers

| Fichier | Rôle |
|---|---|
| `code/donnees.py` | génère `data/transactions.csv` (5 000 lignes, 568 fraudes) |
| `code/train.py` | forêt de 100 arbres, profondeur `MAX_DEPTH`, affiche le F1 |
| `code/.gitignore` | exclut `data/*.csv`, `*.pkl`, `.venv/`, `__pycache__/`, `mlruns/`, `mlflow.db` |
| `historique.txt` | sortie de `git log --oneline --graph --all --decorate` |
| `atelier.bundle` | le dépôt complet en un fichier (relu avec `git clone atelier.bundle verif` : 12 commits) |

## 2. Nos valeurs

| Étape | Commit | F1 |
|---|---|---|
| 2 · `docs: ajout du README` | `3a61e60` | |
| 3 · `feat: generation des donnees et entrainement` | `1d00b70` | profondeur 6 : **0,8306** |
| 4 · `exp: profondeur 10 (F1 0.8626)` — tag `v1` | `abfccff` | profondeur 10 : **0,8626** |
| 5 · `Revert "exp: profondeur 10 …"` | `8ea34d2` | retour à 6 |
| 7 · `exp: profondeur 14 (F1 0.8593)` (branche, fast-forward) | `90266fd` | profondeur 14 : **0,8593** |
| 8 · `exp: profondeur 8` (essai-a) / `exp: profondeur 12` (main) | `d72da4f` / `3fec24c` | |
| 8 · `Merge branch 'essai-a'` (conflit résolu : profondeur 12) | `2e3750e` | |
| 9 · `docs: auteurs` (par le collègue) | `2443a7a` | |
| 10 · initialisation DVC, pointeur, stockage | `1ec86eb`, `2253319`, `25ea9f3` | |

```
*   2e3750e Merge branch 'essai-a'
|\
| * d72da4f (essai-a) exp: profondeur 8
* | 3fec24c exp: profondeur 12
|/
* 90266fd exp: profondeur 14 (F1 0.8593)
* 8ea34d2 Revert "exp: profondeur 10 (F1 0.8626)"
* abfccff (tag: v1) exp: profondeur 10 (F1 0.8626)
```

Étape 10 : pointeur `md5: 6203c87193e8cda3ca48b453c49dbca0`, `size: 80901`. Après `git pull` puis `dvc pull`, le collègue obtient `6203c87193e8cda3ca48b453c49dbca0 data/transactions.csv` : même empreinte.

## 3. Remarques

- Commandes adaptées à macOS : `sed -i ''` au lieu de `sed -i`, et `md5 -r` au lieu de `md5sum`.
- TP réalisé en monôme, sur un seul poste : le dossier `atelier-git` joue le rôle de « Salma », le dossier `collegue` celui du collègue. Les étapes 1 à 3 ont été faites le 29/10/2026, les étapes 4 à 10 le 15/12/2026.
- Étape 10 : `dvc add` n'a pas créé de `data/.gitignore`, puisque la règle `data/*.csv` de la racine ignorait déjà le fichier. Seul le pointeur `data/transactions.csv.dvc` a été ajouté.

## 4. Réponses aux questions

**Q1. Les quatre zones de Git.** Le **répertoire de travail** (les fichiers), l'**index** ou zone de préparation, le **dépôt local** (`.git`, les commits) et le **dépôt distant** (`serveur.git`, `origin`).

| Commande | De → vers |
|---|---|
| `git add` | répertoire de travail → index |
| `git commit` | index → dépôt local |
| `git push` | dépôt local → dépôt distant |
| `git pull` | dépôt distant → dépôt local (`fetch`), puis → répertoire de travail (fusion) |

**Q2. `.gitignore`.** `data/` disparaît de `git status` parce que la règle `data/*.csv` (ligne 1 de `.gitignore`, confirmé par `git check-ignore -v`) exclut le seul fichier qu'il contient. Il ne faut jamais commiter `data/transactions.csv` pour deux raisons. (1) Un fichier de données volumineux reste à vie dans l'historique, et chaque clone le télécharge (TP 4 : `.git` de 20 à 34 Mo). (2) Les données se régénèrent (`donnees.py`) ou se versionnent avec un outil fait pour elles, DVC, et elles peuvent être confidentielles (données clients).

**Q3. `git diff` vide après `git add`.** Le changement n'est pas perdu : il est passé du répertoire de travail à l'**index**. `git diff` compare le travail à l'index, donc il est vide. `git diff --staged` (ou `--cached`) compare l'index au dernier commit et montre le changement (`train.py | 2 +-`).

**Q4. `git restore` et `git revert`.** `git restore train.py` réécrit le **fichier du répertoire de travail** avec la version du dernier commit (avec `--staged`, il retire le fichier de l'index). Il **peut faire perdre du travail** : une modification jamais commitée est effacée sans confirmation. `git revert HEAD` ne touche pas l'historique existant : il **crée un nouveau commit** inverse (`8ea34d2`). C'est lui qu'il faut utiliser sur un commit déjà poussé, car les collègues qui ont ce commit ne sont pas perturbés.

**Q5. « HEAD detached at v1 ».** HEAD pointe directement sur un commit (celui du tag `v1`, `abfccff`) et non sur une branche. On peut consulter ce commit, mais un nouveau commit ne serait rattaché à aucune branche : il deviendrait orphelin et pourrait être supprimé par le ménage de Git. Pour en sortir : `git switch main`. Pour y travailler sans rien perdre, il faut d'abord créer une branche à cet endroit : `git switch -c correctif-v1`.

**Q6. Fast-forward ou commit de fusion.** À l'étape 7, `main` n'avait pas bougé depuis la création de la branche : `8ea34d2` était l'ancêtre direct de `90266fd`. Git s'est contenté d'avancer l'étiquette (`Updating 8ea34d2..90266fd Fast-forward`), et le graphe reste une ligne droite. À l'étape 8, les deux histoires ont **divergé** depuis `90266fd` : `3fec24c` sur `main`, `d72da4f` sur `essai-a`. Il faut un commit qui réunit les deux : `2e3750e`, avec **deux parents**, visible dans `git log --graph` par la bifurcation `|\` puis `|/`.

**Q7. « ! [rejected] … (fetch first) ».** Le dépôt distant contient des commits qu'on n'a pas en local : un collègue a poussé avant nous. Accepter notre push effacerait son travail, donc Git refuse. La bonne procédure : `git pull` (récupérer et fusionner), résoudre un éventuel conflit, vérifier, puis `git push`. `git push --force` remplace la branche distante par la nôtre : les commits du collègue **disparaissent du serveur**, et chacun se retrouve avec un historique incompatible.

**Q8. Pas de `data/` après `git clone`.** `data/transactions.csv` est ignoré par Git (`.gitignore`), il n'a donc jamais été envoyé sur le serveur. Deux commandes le redonnent : `git pull`, qui apporte le pointeur `data/transactions.csv.dvc`, puis `dvc pull`, qui télécharge le contenu depuis le stockage DVC. L'empreinte MD5 identique (`6203c871…` chez les deux) prouve que le fichier est **identique octet pour octet** à celui qui a été versionné : la reproduction est exacte.

**Q9. Qui enregistre la version des données ?** C'est **Git**, sous la forme du **pointeur `.dvc`** (empreinte md5 + taille + chemin) commité dans l'historique. `dvc add` (ou `dvc commit`) ne fait que calculer l'empreinte, ranger le contenu dans le cache et mettre à jour le pointeur. C'est `git commit` du pointeur qui date la version et la relie au code. L'historique des données se lit avec `git log -- data/transactions.csv.dvc`.

**Q10. Tableau de correspondance Git ↔ DVC**

| Git | DVC |
|---|---|
| `git init` | `dvc init` (exige un dépôt Git) |
| `git config` | `dvc config`, `dvc remote modify` (fichier `.dvc/config`, commité) |
| `git status` | `dvc status` |
| `git add` | `dvc add` |
| `git commit` | délégué à Git (`git commit` du pointeur ; `dvc commit` ne fait que mettre à jour pointeur et cache) |
| `git log` | délégué à Git (`git log -- fichier.dvc`) |
| `git diff` | `dvc diff` (fichiers entiers, jamais des lignes) |
| `git restore` | `dvc checkout <fichier>` |
| `git switch v1` | délégué à Git, puis `dvc checkout` |
| `git revert` | délégué à Git, puis `dvc checkout` |
| `git tag` | délégué à Git (DVC utilise les tags Git) |
| `git switch -c` / `git merge` | `dvc exp run` / `dvc exp apply` (et `dvc exp branch`) |
| `git remote add` | `dvc remote add` |
| `git push` | `dvc push` |
| `git clone` | délégué à Git, puis `dvc pull` |
| `git fetch` | `dvc fetch` |
| `git pull` | `dvc pull` (= `dvc fetch` + `dvc checkout`) |
| `git rm` / `git mv` | `dvc remove` / `dvc move` |

## 5. Livrables

| Livrable | Où |
|---|---|
| Compte rendu avec nos propres sorties (empreintes, F1) | ce document et `resultats/etape*.txt` |
| `historique.txt` | `historique.txt` et `resultats/historique.txt` |
| `atelier.bundle` (dépôt complet) | `atelier.bundle` |
| Tableau de correspondance Git ↔ DVC | question 10 |

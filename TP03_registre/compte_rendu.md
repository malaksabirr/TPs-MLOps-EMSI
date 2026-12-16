# TP 3 : Suivre les expériences et gérer les versions de modèles

> L'énoncé du TP 3 n'a pas été fourni (fichier `enonces/TP03.txt` vide) : ce document rassemble le code et les résultats réellement obtenus. Les réponses aux questions seront ajoutées dès que l'énoncé sera disponible.

## 1. Fichiers de code

| Fichier | Rôle |
|---|---|
| `code/train_complet.py` | entraînement instrumenté à la main : paramètres, 4 métriques (F1, précision, rappel, AUC ROC), étiquettes (auteur, commit Git, version des données), matrice de confusion, importances et modèle (format skops) journalisés dans l'expérience `tp3-registre` |

## 2. Résultats

| Exécution | F1 | Précision | Rappel | AUC ROC |
|---|---|---|---|---|
| rf-200-8 | 0,8549 | 0,9008 | 0,8134 | 0,9885 |
| rf-300-12 | 0,8636 | 0,8769 | 0,8507 | 0,9884 |
| rf-500-16 | **0,8669** | 0,8837 | 0,8507 | 0,9872 |

Étiquettes de chaque exécution : `commit = 9ecad9b`, `jeu_de_donnees = transactions v1`.

Registre `fraude` (capture `captures/mlflow_models_fraude_alias.png`) :

| Version | Exécution | Alias |
|---|---|---|
| 1 | rf-500-16 | `@production` |
| 2 | rf-300-12 | `@staging` |
| 3 | rf-200-8 | — |

Importances (MDI) de la dernière exécution : montant 0,479 · ancienneté 0,237 · freq_24h 0,192 · nuit 0,093.

## 3. Ce qu'il faut retenir

- Le meilleur F1 (rf-500-16) n'a pas la meilleure AUC (rf-200-8 : 0,9885) : le choix dépend de la métrique retenue.
- Deux alias permettent de tester une version (`staging`) pendant qu'une autre sert (`production`) ; promouvoir revient à déplacer l'alias.
- L'étiquette `commit` relie chaque exécution au code exact qui l'a produite. L'étiquette `auteur` est restée à sa valeur par défaut (`votre-nom`) : à renseigner.

## 4. Réponses aux questions

À compléter avec l'énoncé du TP 3.

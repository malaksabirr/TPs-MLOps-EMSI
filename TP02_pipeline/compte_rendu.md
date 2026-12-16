# TP 2 : Construire un pipeline d'entraînement automatisé

> L'énoncé du TP 2 n'a pas été fourni (fichier `enonces/TP02.txt` vide) : ce document rassemble le code et les résultats réellement obtenus. Les réponses aux questions seront ajoutées dès que l'énoncé sera disponible.

## 1. Fichiers de code

| Fichier | Rôle |
|---|---|
| `code/params.yaml` | paramètres centralisés : découpage (`test_size` 0,25, `random_state` 42), forêt (300 arbres, profondeur 12), seuil de validation `seuil_f1` 0,82 |
| `code/src/preparer.py` | découpe `data/transactions.csv` en `data/prepare/train.csv` (3 750 lignes) et `test.csv` (1 250 lignes) |
| `code/src/entrainer.py` | entraîne la forêt et écrit `models/model.pkl` |
| `code/src/evaluer.py` | calcule F1, précision, rappel (`reports/metrics.json`) et la matrice de confusion (`reports/confusion.png`) |
| `code/pipeline.py` | enchaîne les trois étapes dans une exécution MLflow parente (exécutions imbriquées), journalise paramètres et métriques, puis enregistre le modèle seulement si F1 ≥ seuil |

## 2. Résultats

Expérience MLflow `tp2-pipeline` :

| Exécution | Date | État | Détail |
|---|---|---|---|
| pipeline (×2) | 02/10/2026 | FAILED | l'étape `evaluer` a échoué : la chaîne s'arrête (`check=True`) |
| pipeline | 16/10/2026 | FINISHED | F1 0,8636 · précision 0,8769 · rappel 0,8507 ≥ seuil 0,82 |

Le modèle accepté est enregistré dans le registre : `fraude-tp2`, version 1 (run `55d0690f…`). Matrice de confusion : `resultats/confusion.png`.

## 3. Ce qu'il faut retenir

- Les paramètres sortent du code (`params.yaml`) : changer un réglage ne demande plus de modifier un script.
- Chaque étape lit les sorties de la précédente : c'est ce découpage que DVC exploite au TP 4 (`dvc.yaml`) pour ne rejouer que les étapes impactées.
- Le seuil de validation transforme une métrique en **règle de qualité** : un modèle sous le seuil n'est pas enregistré (même logique que la tâche `valider` de Prefect au TP 7).

## 4. Réponses aux questions

À compléter avec l'énoncé du TP 2.

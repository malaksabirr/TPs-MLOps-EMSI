# TP 5 — Tableau comparatif des approches

Même jeu de 5 000 transactions, 25 % réservés au test (1 250 lignes dont 142 fraudes). F1 de la classe 1 (fraude).

| Approche                 | F1 cl. 1 | Temps humain | Temps machine | Coût  | Explicabilité | Export |
|--------------------------|----------|--------------|---------------|-------|---------------|--------|
| Manuel (TP 3)            | 0.8669   | ~2 h         | 5 min         | 0 MAD | totale (code, importances, SHAP) | MLflow |
| FLAML 60 s               | 0.8636   | 5 min        | 1 min         | 0 MAD | bonne (un seul LightGBM, journal des essais) | MLflow |
| Orange, Grad. Boosting   | 0.837    | ~30 min      | < 5 s         | 0 MAD | moyenne (importances, pas de règle simple) | .pkcls (285 Ko) |
| KNIME, meilleur modèle   | 0.519 (GBT, voir remarque) | ~45 min | < 10 s | 0 MAD | moyenne | workflow .knwf |
| KNIME, composant AutoML  | XGBoost retenu (score non conservé) | ~20 min | plusieurs minutes | 0 MAD | faible (prétraitement + XGBoost) | workflow de déploiement (models/knime-automl) |

FLAML : 10 s → 0.8736, 60 s → 0.8636, 120 s → 0.8636 (expérience MLflow `tp5-automl`, exécutions des 23/10).
Référence (régression logistique) : 0.7407.

Remarque KNIME : les trois Scorers enregistrés dans le workflow donnent des F1 anormalement bas
(régression logistique 0, forêt 0.068, Gradient Boosted Trees 0.519). Le nœud de régression logistique
signale lui-même « The algorithm did not reach convergence … Did you properly normalize the numerical
features? » (solveur SAG sans normalisation du montant). Ces chiffres sont à refaire après correction
des réglages (solveur IRLS ou nœud Normalizer, réglages par défaut des nœuds d'arbres) ; le protocole
reste celui d'Orange (même ordre de grandeur attendu : 0,75 à 0,85).

## Dans quel contexte recommander chaque approche ?

- **Manuel** : quand il faut maîtriser et justifier chaque choix (production réglementée, audit) ; meilleur F1 ici, mais le plus coûteux en temps humain.
- **FLAML** : pour obtenir en quelques minutes un modèle compétitif, léger et traçable (MLflow, journal d'essais) dans une chaîne Python existante.
- **Orange** : pour explorer, enseigner et comparer vite plusieurs algorithmes sans coder ; idéal pour un analyste métier ou un prototype.
- **KNIME (nœuds)** : pour construire un processus de données complet et réutilisable à la souris, en entreprise, avec des étapes explicites (préparation, apprentissage, évaluation).
- **Composant AutoML de KNIME** : pour une recherche automatique livrée directement sous forme de workflow de déploiement ; sa mise en service suppose KNIME Business Hub.

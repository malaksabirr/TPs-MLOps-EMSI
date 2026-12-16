# TP 8 : Appliquer des techniques XAI

Fil rouge : le paiement bloqué de **Mme Benali** (1 800 MAD, de nuit, 30 mois d'ancienneté, 4 opérations sur 24 h). Modèle expliqué : la forêt du TP 3 (300 arbres, profondeur 12, F1 0,8636). Bibliothèques : shap 0.54.1, lime, interpret 0.7.8, fairlearn 0.15.0, scikit-learn 1.9.1. Sorties brutes dans `resultats/` (un fichier par script), graphiques dans `graphiques/`.

## 1. Fichiers de code

| Fichier | Étape | Rôle |
|---|---|---|
| `code/xai_commun.py` | — | charge le modèle, les données, le découpage habituel et le dossier de Mme Benali |
| `code/xai_importance.py` | 1 | probabilité de Mme Benali, importances MDI et par permutation |
| `code/xai_pdp.py` | 2 | courbes PDP et ICE (montant, ancienneté) |
| `code/xai_local.py` | 3 | SHAP local (waterfall) et propriété d'efficacité |
| `code/xai_global.py` | 4 | SHAP global (beeswarm) et dépendance du montant |
| `code/xai_lime.py` | 5 | LIME : règles, cinq graines, deux tailles de voisinage |
| `code/contrefactuel.py` | 6 | contrefactuels : de jour, montant maximal, ancienneté minimale |
| `code/fuite.py` | 7 | colonne `statut_enquete` (fuite de données) démasquée par la permutation |
| `code/lisibles.py` | 8 | régression logistique (brute / log du montant), arbres de profondeur 2 à illimitée |
| `code/ebm_monotonie.py` | 9 | EBM, boosting avec et sans contrainte de monotonie, arbre de substitution |
| `code/equite.py` | 10 | équité par groupe A/B (Fairlearn) |
| `code/MODEL_CARD.md`, `code/journaliser.py` | 11 | fiche modèle et journalisation des explications dans MLflow (`tp8-explicabilite`) |
| `code/h2o_xai.py` | 13 | contributions SHAP du meilleur XGBoost de la recherche H2O |
| `code/flow_xai.py` | 14 | garde-fou d'explicabilité dans Prefect (`controle-explicabilite`) |

## 2. Résultats (partie A)

**Étape 1 : importance globale.** P(fraude) Mme Benali = **0,8899**.

| Variable | MDI (forêt) | Permutation | Écart-type |
|---|---|---|---|
| montant | 0,480 | 0,591 | 0,032 |
| freq_24h | 0,191 | 0,265 | 0,022 |
| anciennete | 0,236 | 0,263 | 0,029 |
| nuit | 0,093 | 0,193 | 0,016 |

**Étape 2 : PDP/ICE.** Montant : PDP de 0,004 à 0,447 ; ancienneté : de 0,033 à 0,239 (`graphiques/pdp_ice.png`). Le risque monte avec le montant, baisse avec l'ancienneté, et les courbes ICE montrent de fortes différences entre clients.

**Étape 3 : SHAP local** (`graphiques/shap_benali.png`)

```
moyenne du modele : 0.1153
nuit        +0.3677
montant     +0.3555
anciennete  +0.0798
freq_24h    -0.0284
somme             : 0.8899   = prediction 0.8899 (propriété d'efficacité vérifiée)
```

**Étape 4 : SHAP global** (400 transactions) : montant 0,1155 > anciennete 0,0578 > nuit 0,0572 > freq_24h 0,0555 (`graphiques/shap_global.png`, `graphiques/shap_montant.png` : le seuil se situe vers 1 000 MAD).

**Étape 5 : LIME.** Règles : `montant > 1007.36`, `nuit > 0.00`, `29.00 < anciennete <= 60.00`, `3.00 < freq_24h <= 4.00`.

| Graine | 500 voisins : montant / nuit / ancienneté / freq | 2 000 voisins : montant / nuit / ancienneté / freq |
|---|---|---|
| 0 | +0,459 / +0,244 / −0,007 / −0,035 | +0,483 / +0,182 / +0,026 / +0,001 |
| 1 | +0,499 / +0,245 / +0,060 / −0,018 | +0,429 / +0,236 / +0,032 / −0,037 |
| 2 | +0,406 / +0,208 / +0,002 / −0,021 | +0,440 / +0,180 / +0,025 / +0,012 |
| 3 | +0,384 / +0,192 / +0,015 / −0,028 | +0,455 / +0,205 / +0,020 / −0,016 |
| 4 | +0,479 / +0,189 / −0,005 / −0,035 | +0,455 / +0,228 / +0,034 / −0,003 |

**Étape 6 : contrefactuels**

```
situation reelle       : P = 0.89
meme paiement de jour  : P = 0.098
montant <= 530 MAD     : P = 0.415
anciennete >= 92 mois  : P = 0.397
```

**Étape 7 : fuite de données.** F1 avec `statut_enquete` = **0,9323** ; permutation : statut_enquete **0,754** ≫ montant 0,285 > nuit 0,056 > anciennete 0,046 > freq_24h 0,045.

**Étape 8 : modèles lisibles**

| Modèle | F1 |
|---|---|
| Logistique, montant brut | 0,7407 |
| Logistique, log(montant) | **0,8593** |
| Arbre profondeur 2 / 3 / 4 / 6 / illimitée | 0,2293 / 0,5737 / 0,6063 / 0,7510 / 0,7556 (4, 8, 16, 50, 206 feuilles) |
| Forêt (référence) | 0,8636 |

Coefficients standardisés : log_montant +4,93, freq_24h +2,75, nuit +2,23, anciennete −2,58. Une transaction de plus en 24 h multiplie la cote par 4,76, un mois d'ancienneté de plus la multiplie par 0,928.

Arbre de profondeur 3, réécrit en règles :
1. SI montant > 1 505,7 ET nuit = 1 ALORS fraude (quelle que soit l'ancienneté).
2. SI montant > 1 505,7 ET de jour ET ancienneté ≤ 69,5 mois ALORS fraude.
3. Sinon (montant ≤ 1 505,7, ou de jour avec ancienneté > 69,5 mois) : pas de fraude.

Chemin de Mme Benali : montant 1 800 > 1 505,7 → nuit = 1 → ancienneté 30 ≤ 64 → **feuille 13**, P = 0,983.

**Étape 9 : EBM, monotonie, substitut**

```
EBM F1 = 0.8538 ; Mme Benali : montant 5.68, anciennete 1.74, freq_24h 0.04, nuit 4.36 + constante -7.71 -> P = 0.984
boosting sans contrainte F1 = 0.8390 ; avec contrainte F1 = 0.8527
substitut prof. 3 : accord 92.1 %, accord sur les fraudes de la foret 56.9 %
substitut prof. 5 : accord 95.4 %, accord sur les fraudes de la foret 74.6 %
```

Vérification de l'EBM : −7,71 + 5,68 + 1,74 + 0,04 + 4,36 = 4,11, et 1 / (1 + e^−4,11) = 0,984. Le substitut de profondeur 3 est d'accord avec la forêt sur 92 % des transactions. Mais près de 90 % des transactions sont normales : il suffit d'imiter les « pas de fraude » pour atteindre un fort accord global. Sur les seules fraudes signalées par la forêt, l'accord tombe à 57 %. Le substitut explique bien les cas faciles et mal les cas qui comptent.

**Étape 10 : équité (groupe A/B fictif)**

| Groupe | Taux d'alerte | Fausses alertes | Rappel | Taux réel de fraude |
|---|---|---|---|---|
| A | 0,0783 | **0,0108** | 0,8462 | 0,0807 |
| B | 0,1506 | **0,0213** | 0,8551 | 0,1551 |

Écart : taux d'alerte 0,0723 ; fausses alertes 0,0105 ; rappel 0,0089. Les clients honnêtes du groupe B subissent deux fois plus de fausses alertes.

**Étape 11 : fiche modèle et journalisation.** `MODEL_CARD.md` est complétée, rubrique « Limites connues » comprise. Exécution MLflow `xai-foret-v1` dans l'expérience `tp8-explicabilite` : dossier `explications/` (5 images), `MODEL_CARD.md`, métriques `f1` et `ecart_fausses_alertes`, étiquette `revue` (capture `captures/mlflow_tp8_artefacts.png`).

## 3. Résultats (partie B)

**Étape 12 : Orange, add-on Explain.** *À faire dans l'interface d'Orange.* L'installation de l'add-on dans Orange demande les droits d'administrateur sur ce poste (Options > Add-ons). Workflow à construire et à enregistrer dans `workflows/explication-tp8.ows`.

**Étape 13 : H2O** (`resultats/h2o_xai.txt`, `graphiques/h2o_shap.png`)

```
modele explique : XGBoost_2_AutoML_1_20261215_162121
importance : montant 1.000 > freq_24h 0.397 > anciennete 0.380 > nuit 0.232
Mme Benali (log-cote) : montant +3.692, anciennete +1.189, freq_24h -0.357, nuit +3.518, BiasTerm -2.490
P(fraude) = 0.996
Vérification : -2,490 + 3,692 + 1,189 - 0,357 + 3,518 = 5,552 et 1 / (1 + e^-5,552) = 0,996
```

**Étape 14 : garde-fou Prefect** (`resultats/flow_xai.txt`)

```
Bon modèle : importances : montant 0.586, freq_24h 0.283, anciennete 0.264, nuit 0.194
             explications plausibles : montant en tete (44%) -> Flow run 'indigo-caribou' Completed()
Modèle avec fuite : importances : statut_enquete 0.754, montant 0.285, ...
             ValueError: variables non autorisees : ['statut_enquete'] -> Flow run 'elastic-mantis' Failed()
```

La tâche est ajoutée au flux `reentrainement` du TP 7, entre la validation et la notification (`resultats/flow_mlops_avec_controle_xai.txt`).

**Étape 15 : synthèse « même dossier, cinq outils »**

| Outil | P(fraude) Mme Benali | Deux causes principales | Forme | Exacte ou approchée | Code |
|---|---|---|---|---|---|
| Forêt + SHAP (Python) | 0,890 | nuit +0,37 ; montant +0,36 | probabilité | exacte (TreeSHAP) | Python |
| Forêt + LIME (Python) | 0,890 | montant +0,45 ; nuit +0,21 (moyennes sur 5 graines) | règles + poids d'un modèle local | approchée, instable | Python |
| EBM (InterpretML) | 0,984 | montant +5,68 ; nuit +4,36 | log-cote | exacte (modèle additif) | Python |
| Orange, Explain | à relever (étape 12) | — | probabilité | approchée (SHAP échantillonné) | sans code |
| H2O XGBoost | 0,996 | montant +3,69 ; nuit +3,52 | log-cote | exacte (TreeSHAP) | Python |

## 4. Remarques

- **Version des données.** Le jeu courant du projet est la **v2 du TP 4** (montants × 1,3). Sur cette version, la forêt `models/model.pkl` donne à Mme Benali **0,6738** au lieu de 0,8899. Toutes les mesures globales restent identiques (importances, PDP, F1, équité, fuite), parce que la forêt ne dépend pas de l'échelle. Mais 1 800 MAD « vaut » moins sur l'échelle v2 : nuit +0,30, montant +0,17, contrefactuel montant ≤ 690 MAD. Pour retrouver les points de contrôle du cours, `xai_commun.py` utilise la **v1** et la forêt 300/12 entraînée sur la v1 (`fraude-api/models/model.pkl`, celle du TP 9). Tous les chiffres ci-dessus sont alors ceux de l'énoncé. Leçon : une explication locale dépend de la version des données, à journaliser avec chaque décision.
- **H2O** : P = 0,996 et montant +3,69, contre 0,975 et +3,02 dans l'énoncé. Les familles GBM, GLM, DRF et XRT donnent exactement les AUC du cours, seuls les XGBoost diffèrent : leur implémentation varie selon le système (macOS). Le diagnostic est le même : montant et nuit.
- **EBM** : contributions 5,68 et 4,36 au lieu de 5,69 et 4,37 (arrondis de version), P = 0,984 identique.

## 5. Réponses aux questions

**Q1. Phrase et contrefactuel pour Mme Benali.** Phrase : « Votre paiement de 1 800 MAD a été suspendu pour vérification principalement parce qu'il a été effectué de nuit et que son montant est élevé ; votre ancienneté de 30 mois a peu joué. » Contrefactuel proposé : « Le même paiement effectué en journée n'aurait pas été bloqué. » Le risque passe de 89 % à 9,8 %. On peut aussi dire qu'un montant inférieur à 530 MAD serait passé, la nuit (41,5 %). On ne propose pas « ayez 92 mois d'ancienneté » : la cliente ne peut pas agir dessus (il lui faudrait attendre plus de cinq ans). Un contrefactuel doit être **actionnable**, plausible et minimal.

**Q2. MDI, permutation et SHAP.** Ils s'accordent sur l'essentiel : **le montant en tête**, nettement. Ils divergent ensuite : MDI donne ancienneté > freq_24h > nuit ; la permutation donne freq_24h ≈ ancienneté > nuit ; SHAP donne ancienneté ≈ nuit ≈ freq_24h. Pour `nuit` (MDI 0,093, permutation 0,193) : le MDI mesure la baisse d'impureté apportée par les coupures **dans les arbres pendant l'apprentissage**. Une variable binaire n'offre qu'une seule coupure possible, alors que les variables continues en offrent beaucoup : le MDI sous-estime les variables binaires. La permutation mesure la **perte de F1 sur le jeu de test** quand on mélange la variable : la nuit est en réalité très utile aux prédictions.

**Q3. Stabilité de LIME.** **Stables** : le montant (+0,38 à +0,50) et la nuit (+0,18 à +0,25), toujours positifs et en tête. **Instables** : l'ancienneté change de signe avec 500 voisins (−0,007 / +0,060), la fréquence avec 2 000 voisins (−0,037 / +0,012). Règle : avant de communiquer une explication à un client, la répéter (plusieurs graines, plusieurs tailles de voisinage). Ne communiquer que les contributions **stables en signe**, cohérentes avec une méthode exacte comme TreeSHAP, et se limiter aux deux causes principales.

**Q4. La fuite de l'étape 7.** C'est l'**importance par permutation** qui l'a révélée : `statut_enquete` vaut 0,754, plus de deux fois le montant (0,285), alors que c'est une information connue **après** l'enquête, donc indisponible au moment de la décision. Un F1 de **0,93** contre 0,86 pour le même modèle sans cette colonne (+7 points d'un coup) aurait dû alerter : sur un problème bruité, un saut aussi brutal vient presque toujours d'une variable qui contient la réponse.

**Q5. Logistique ou forêt pour bloquer des paiements ?** La **régression logistique avec log(montant)**. L'écart de F1 (0,8593 contre 0,8636, soit 0,004) n'est pas significatif sur 142 fraudes de test. En échange, la décision s'explique exactement par des coefficients lisibles et stables (une transaction de plus en 24 h multiplie la cote par 4,76), auditables, monotones, sans méthode approchée. Pour une décision qui bloque un client et doit être justifiée (loi 09-08, article 11), la transparence vaut plus que quelques millièmes de F1. L'EBM (0,8538) ou le boosting monotone (0,8527) sont d'autres choix défendables.

**Q6. Deux fois plus de fausses alertes pour le groupe B.** Le modèle ne voit pas le groupe, mais le groupe B est surreprésenté chez les **clients récents** (75 % de B quand l'ancienneté est inférieure à 24 mois). Or l'**ancienneté** est une variable du modèle, qui augmente le risque quand elle est faible. Elle agit comme une **variable proxy** du groupe. Le taux réel de fraude est aussi plus élevé dans B (15,5 % contre 8,1 %) : le modèle y lance plus d'alertes, et donc plus de fausses alertes chez les clients honnêtes (2,13 % contre 1,08 %). Métrique d'équité : l'**égalité des taux de fausses alertes** (FPR, une composante des *equalized odds*), parce que le préjudice est de bloquer un client honnête. On surveille aussi le rappel (0,846 contre 0,855, équitable). La parité des taux d'alerte n'est pas adaptée ici, puisque les taux réels de fraude diffèrent.

**Q7. Comparer honnêtement des outils différents.**
- Ramener tout sur **la même échelle** : convertir les log-cotes en probabilité (sigmoïde de la somme), et additionner les colonnes qu'un outil a éclatées (nuit=0 + nuit=1 dans Orange, 0,18 + 0,17 = 0,35).
- Comparer le **classement et le signe** des contributions plutôt que leurs valeurs brutes.
- Vérifier qu'on explique **le même modèle sur les mêmes données** (Orange : forêt de 100 arbres et autre découpage ; H2O : XGBoost).
- Utiliser le même fond de référence, et préciser si l'explication est exacte (TreeSHAP, EBM) ou approchée (LIME, SHAP échantillonné).

Ici, tous les outils désignent les deux mêmes causes : montant et nuit.

**Q8. Si la colonne s'appelait `montant_verifie`.** Le garde-fou 1 compare les noms à une liste blanche. Un nom d'apparence légitime risque d'y être ajouté sans réflexion, et la fuite passerait. Le **garde-fou 2** la détecterait encore, parce qu'il ne regarde que les chiffres : part de la variable en tête = 0,754 / (0,754 + 0,285 + 0,056 + 0,046 + 0,045) = 0,754 / 1,186 = **63,6 % > 60 %** → modèle refusé. Pour le bon modèle, la part du montant n'est que de 44 %.

**Q9. Reconstituer la décision dans six mois.**
- La **version du modèle** (registre MLflow, empreinte du fichier `aa22fcc6…`).
- La **version des données** d'entraînement (pointeur DVC, md5 `6203c871…`) : nous avons vu que la v2 change la probabilité.
- Le **code** au commit Git correspondant (`xai_commun.py`, les scripts d'explication) et les versions des bibliothèques.
- Les **valeurs saisies** du dossier (1 800 MAD, nuit, 30 mois, 4 opérations), conservées par la banque.
- La **référence de la prédiction** dans le journal de l'API (identifiant, version du modèle, probabilité, durée : TP 10 et 11).
- L'**explication SHAP** de la décision et les graphiques journalisés dans MLflow (`tp8-explicabilite`), avec la **fiche modèle** de la même version.

## 6. Livrables

| Livrable | Où |
|---|---|
| Scripts `src/` et images de `reports/` | `code/`, `graphiques/` |
| Phrase et contrefactuel pour Mme Benali | question 1 |
| Tableau de stabilité de LIME, tableau d'équité | section 2, étapes 5 et 10 |
| Fiche modèle complétée, journalisée dans MLflow | `code/MODEL_CARD.md`, `captures/mlflow_tp8_artefacts.png` |
| Partie B : sortie H2O, deux exécutions Prefect (réussie et refusée) | `resultats/h2o_xai.txt`, `resultats/flow_xai.txt` |
| Partie B : workflow Orange `.ows` et captures | **à faire** (étape 12) |
| Tableau « même dossier, cinq outils » et réponses | section 3 (étape 15) et section 5 |

# Travaux pratiques MLOps – EMSI

**Auteure :** Malak Sabir
**Module :** MLOps – EMSI Rabat, 5e année IASD

Ce dépôt rassemble mes comptes rendus des travaux pratiques du module MLOps (TP 1 à TP 11, plus le TP 4 bis en complément).
Tous les TP suivent le même fil rouge : un modèle de **détection de fraude bancaire**, entraîné sur un jeu de 5 000 transactions. Le modèle est ensuite suivi, versionné, automatisé, expliqué, conteneurisé, exposé par une API puis intégré dans des applications web et mobile.

## Liste des TP

| TP | Sujet | Outils principaux | Dossier |
|----|-------|-------------------|---------|
| 01 | Découvrir la boîte à outils MLOps | scikit-learn, MLflow, DVC | [TP01_boite_a_outils_MLOps](TP01_boite_a_outils_MLOps/) |
| 02 | Construire un pipeline d'entraînement automatisé | Python, paramètres YAML | [TP02_pipeline](TP02_pipeline/) |
| 03 | Suivre les expériences et gérer les versions de modèles | MLflow (suivi, registre, alias) | [TP03_registre](TP03_registre/) |
| 04 | Versionner données et expérimentations avec DVC | DVC (pipeline, cache, expériences) | [TP04_DVC](TP04_DVC/) |
| 04 bis | Prendre en main Git (et ses équivalents DVC) – *complément* | Git (branches, fusion, conflits, tags, dépôt distant) | [TP04bis_Git](TP04bis_Git/) |
| 05 | Explorer les plateformes AutoML et low-code | FLAML, Orange, KNIME | [TP05_AutoML_low_code](TP05_AutoML_low_code/) |
| 06 | Créer et déployer un modèle via une plateforme AutoML | H2O-3 / H2O Flow, FLAML, MLflow | [TP06_AutoML_deploiement](TP06_AutoML_deploiement/) |
| 07 | Automatiser les workflows MLOps | Prefect, Node-RED | [TP07_workflows](TP07_workflows/) |
| 08 | Appliquer des techniques XAI | SHAP, LIME, InterpretML (EBM), Fairlearn | [TP08_XAI](TP08_XAI/) |
| 09 | Conteneuriser un modèle avec Docker et le déployer sur Kubernetes | Docker, Kubernetes (kind) | [TP09_Docker_Kubernetes](TP09_Docker_Kubernetes/) |
| 10 | Construire, déployer et sécuriser l'API REST du modèle | Flask, FastAPI, pytest, HTTPS, Docker | [TP10_API_REST](TP10_API_REST/) |
| 11 | Applications web et mobile pour le modèle | Flask, Django, React Native (Expo) | [TP11_applications_web_mobile](TP11_applications_web_mobile/) |

## Organisation de chaque dossier

Chaque dossier est autonome et contient :

- le **compte rendu en PDF** et sa version Markdown (`compte_rendu.md`), lisible directement sur GitHub ;
- le **code** du TP (`code/`, ou le dossier du projet demandé par l'énoncé : `fraude-api/`, `tp10-api/`, `tp11-projet/`) ;
- les **résultats** et sorties brutes des commandes (`resultats/` ou `preuves/`) ;
- les **captures d'écran** (`captures/`) et les graphiques (`graphiques/`) lorsque le TP en demande.

Pour consulter un TP, le plus simple est de commencer par son compte rendu PDF.

## Notes importantes

- **Données DVC :** Le jeu de données `transactions.csv` n'est pas directement inclus dans ce dépôt. Il est versionné avec DVC (`.dvc`) et stocké dans un espace de stockage externe. Sa récupération nécessite l'accès au remote DVC correspondant.

- **Clés d'API des TP10 et TP11 :** Les valeurs visibles (`admin`, `k3y-ex3mple-2026`, `cle-app-mobile-tp11`, etc.) sont des clés fictives utilisées exclusivement à des fins pédagogiques pour les démonstrations en environnement local. Elles illustrent les problématiques de sécurité abordées dans les travaux pratiques. Les véritables clés et variables sensibles sont conservées dans des fichiers `.env` non versionnés.

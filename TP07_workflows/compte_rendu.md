# TP 7 : Automatiser les workflows MLOps

Le pipeline DVC du TP 4 devient un workflow **Prefect** 3.9.0 : planifié, surveillé dans une interface web et protégé par une règle de qualité. **Node-RED** 5.0.9 y branche, sans code, un bouton de réentraînement et une surveillance du modèle FLAML en service. Sorties dans `resultats/`, captures dans `captures/`.

## 1. Fichiers

| Fichier | Rôle |
|---|---|
| `code/flow_mlops.py` | workflow `reentrainement-fraude` : `rejouer_pipeline` (`dvc repro`, 2 réessais) → `lire_metriques` → `valider` (F1 ≥ 0,82, sinon échec) → `notifier` |
| `code/flows.json` | export Node-RED (`nodered/flows.json` dans le dépôt) : onglets « Réentraîner d'un clic » et « Surveiller le modèle » |
| `code/tp7_synthese.md` | synthèse comparative Prefect / Node-RED / chaîne CI |
| `resultats/alertes.log` | incidents écrits par Node-RED pendant la panne du service |

## 2. Résultats

**Étapes 1 et 2 : workflow exécuté** (`resultats/etape2_flow_reussi.txt`)

```
Task run 'rejouer_pipeline' - Stage 'preparer' / 'entrainer' / 'evaluer' didn't change, skipping
Task run 'valider'  - F1 0.8636 >= 0.82 : modele accepte
Task run 'notifier' - NOTIFICATION equipe : nouveau modele F1=0.8636
Flow run 'deft-narwhal' - Finished in state Completed()
```

**Étape 3 : arrêt sur la règle de qualité** (`resultats/etape3_regle_qualite.txt`)

```
max_depth: 2
Task run 'valider' - Finished in state Failed('... ValueError: F1 0.2013 < seuil 0.82 : modele refuse')
Flow run 'cinnamon-mushroom' - Finished in state Failed(...)
max_depth: 12 (remis)
Stage 'entrainer' is cached - skipping run, checking out outputs
Task run 'valider' - F1 0.8636 >= 0.82 : modele accepte   -> Completed()
```

La base de Prefect conserve aussi les exécutions du 30/10 et du 12/11 : `cocky-cuscus` réussie, `vigilant-fossa` échouée à F1 0,2013, `accomplished-poodle` réussie.

**Étapes 4 et 5 : planification.** Work pool `pool-tp` (type process), déploiement `reentrainement-fraude/hebdomadaire` (id `ab80b183-11eb-4f70-b71a-3ecb2624967e`), cron `0 6 * * 1`, affiché « At 06:00 AM, only on Monday » (capture `prefect_deployments.png`). Exécutions du déploiement le 12/11 (lancées hors terminal, exécutées par le worker) : `sparkling-yak` et `smooth-avocet`, toutes deux Completed.

**Étape 7 : flux 1, réentraîner d'un clic** (capture `nodered_flux1_apres_clic.png`, `resultats/worker_flux1.txt`)

```
Barre Debug : "Exécution purring-cow créée, état : Scheduled"
Worker      : Task run 'valider'  - F1 0.8636 >= 0.82 : modele accepte
              Task run 'notifier' - NOTIFICATION equipe : nouveau modele F1=0.8636
              Flow run 'purring-cow' - Finished in state Completed()
```

**Étape 8 : flux 2, surveiller le modèle en service** (captures `nodered_flux2_service_en_marche.png` et `nodered_flux2_service_arrete.png`)

```
Service en marche, toutes les 10 s : "Transaction suspecte : 8500 MAD la nuit"
Service arrêté (Ctrl+C sur le port 8101) - reports/alertes.log :
2026-12-15T16:33:16.447Z ALERTE service du modele indisponible : RequestError: connect ECONNREFUSED 127.0.0.1:8101
2026-12-15T16:33:26.445Z ALERTE service du modele indisponible : RequestError: connect ECONNREFUSED 127.0.0.1:8101
...
Service relancé : plus aucune nouvelle ligne (5 alertes au total).
```

**Étape 9 : versionnement.** `nodered/flows.json` : 16 objets (2 onglets, 14 nœuds), dont l'URL de Prefect `…/api/deployments/ab80b183…/create_flow_run` et les règles du switch `== 1` et `== 0` (type number).

## 3. Remarques

- **Nœud « Résumé » corrigé.** Il était réglé en type « chaîne » au lieu de **J: expression** : la barre Debug affichait le texte de la formule au lieu du résumé. Après correction : « Exécution purring-cow créée, état : Scheduled ».
- **Captures Prefect** : les exécutions des 30/10 et 12/11 étaient hors de la fenêtre « 7 derniers jours » de l'interface. L'étape 3 a été rejouée le 15/12 pour avoir sur la même capture une exécution réussie et une exécution échouée.
- **TP 8, étape 14** : le flux `reentrainement` contient maintenant aussi le contrôle d'explicabilité, entre la validation et la notification.

## 4. Synthèse comparative

Voir `code/tp7_synthese.md`. En résumé : **Prefect** exécute et surveille des traitements récurrents écrits en Python ; **Node-RED** branche ces traitements sur des événements (un bouton, une minuterie, une erreur) sans code ; une **chaîne CI** valide le code à chaque modification. Les trois sont complémentaires.

## 5. Réponses aux questions

**Q1. Orchestrateur, low-code, intégration continue.** L'**orchestrateur** (Prefect) exécute un traitement de données ou de ML découpé en tâches, selon un calendrier ou à la demande. Il gère les dépendances, les réessais, les états et les journaux de chaque exécution. L'**outil d'automatisation low-code** (Node-RED) relie des événements à des actions, à la souris : un bouton qui appelle l'API de Prefect, une minuterie qui interroge le modèle, une erreur qui écrit une alerte. La **chaîne d'intégration continue** se déclenche sur une modification du **code** (push, pull request) pour le tester et le construire. Elle valide le code, pas les données ni le modèle en service.

**Q2. Échec un lundi à 6 h.** L'interface Prefect montre l'exécution en **rouge (Failed)**, la tâche fautive et ses journaux, et une **automation Prefect** sur l'état Failed peut prévenir l'équipe (courriel, Slack). L'équipe doit trouver : quelle tâche a échoué, le message d'erreur (par exemple `F1 0.2013 < seuil 0.82 : modele refuse` ou une erreur de `dvc repro`), les données et paramètres utilisés (`dvc.lock`, `params.yaml`), et la confirmation qu'aucun modèle n'a été promu. **Node-RED** peut interroger périodiquement l'API de Prefect (exécutions à l'état Failed) ou recevoir un webhook. Il diffuse alors l'alerte (courriel, messagerie) et journalise l'incident, comme le flux 2 avec `alertes.log`.

**Q3. Deux réessais sur le pipeline, aucun sur la validation.** Le pipeline peut échouer pour une cause **passagère** : accès au stockage DVC, réseau, verrou de fichier, manque de ressources. Un nouvel essai peut alors réussir. La validation est **déterministe** : avec les mêmes métriques, elle donnera toujours le même verdict. La réessayer ferait perdre du temps et retarderait le signalement d'un vrai problème de qualité, qui doit échouer **tout de suite**.

**Q4. Un bouton accessible à tous.** Risques :
- lancements répétés qui saturent la machine ;
- exécutions simultanées qui se marchent dessus (même espace de travail DVC, même `model.pkl`) ;
- réentraînement sur des données non vérifiées ;
- promotion d'un modèle sans revue ;
- aucune trace de qui a cliqué.

L'éditeur Node-RED n'est d'ailleurs pas protégé : `adminAuth` est commenté dans `settings.js`, et l'API Prefect n'exige aucune clé. Protections :
- authentification de l'éditeur et des points d'entrée HTTP (`adminAuth`, `httpNodeAuth`), et une clé pour l'API Prefect ;
- **limite de concurrence à 1** sur le déploiement ou le work pool ;
- délai minimal entre deux lancements et bouton désactivé pendant une exécution ;
- journalisation de l'utilisateur ;
- maintien de la règle de qualité, avec une validation humaine avant toute promotion en production ;
- accès réseau restreint (localhost, VPN).

**Q5. L'incident de la règle « otherwise ».** Quand le service est tombé, le nœud `http request` a quand même transmis un message, contenant le texte de l'erreur. Le switch l'a envoyé dans la branche « otherwise », qui affichait « Transaction normale » : une **panne était présentée comme un cas normal**. Leçon : une surveillance doit **tester explicitement les valeurs attendues** (`== 1`, `== 0`) et traiter tout le reste comme une anomalie, avec un `catch` pour les erreurs. Il faut **toujours tester le cas de panne** : nous avons arrêté le service et vérifié les alertes `ECONNREFUSED` dans `alertes.log`. Une surveillance qui se tait en cas de panne est pire que pas de surveillance.

**Q6. Interface graphique ou fichier versionné.** Avantages de l'interface : rapide, visuelle, accessible à des profils non développeurs, débogage immédiat dans la barre Debug. Risques : modifications sans revue ni historique, écarts entre plusieurs instances, oubli d'exporter après un changement, valeurs d'environnement en dur (identifiant du déploiement, URLs), « Deploy » direct en production. L'export JSON ne règle pas tout :
- le fichier est versionnable, mais ses différences sont difficiles à relire (identifiants, coordonnées x/y des nœuds) ;
- les secrets sont à part (`flows_cred.json`) ;
- les modules installés et `settings.js` ne sont pas inclus ;
- il faut penser à exporter.

Il faut le compléter par le mode « Projects » de Node-RED (Git intégré), une revue des changements et des variables d'environnement pour les URLs.

**Q7. Un autre déclencheur.** L'**arrivée d'une nouvelle version des données** ou une **dérive des données** en production. Exemple vécu au TP 4 : les montants multipliés par 1,3 (v2) changent la probabilité de Mme Benali de 0,8899 à 0,6738 sans que le F1 global bouge. On le détecte :
- par un changement du pointeur DVC ou l'arrivée d'un fichier (nœud *watch* de Node-RED, événement du stockage) ;
- par un flux de surveillance périodique qui compare la distribution des entrées récentes à celle de l'entraînement (test de Kolmogorov-Smirnov ou indice PSI sur le montant) et lance le déploiement par l'API Prefect au-delà d'un seuil ;
- par la baisse du F1 mesuré sur les transactions confirmées par les enquêteurs.

## 6. Livrables

| Livrable | Où |
|---|---|
| `flow_mlops.py` et `nodered/flows.json` commités dans Git | `code/flow_mlops.py`, `code/flows.json` |
| Capture Prefect : une exécution réussie et une exécution échouée | `captures/prefect_executions.png` |
| Capture de l'onglet Deployments (planification) | `captures/prefect_deployments.png` |
| Captures Node-RED : flux 1 après un clic, flux 2 avant et pendant la panne | `captures/nodered_flux1_apres_clic.png`, `nodered_flux2_service_en_marche.png`, `nodered_flux2_service_arrete.png` |
| `reports/alertes.log` produit pendant la panne | `resultats/alertes.log` |
| Synthèse `reports/tp7_synthese.md` | `code/tp7_synthese.md` |
| Compte rendu | ce document |

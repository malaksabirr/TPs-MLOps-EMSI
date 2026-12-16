# TP 7 — Synthèse : Prefect, Node-RED et chaîne d'intégration continue

| Critère | Prefect (orchestrateur) | Node-RED (automatisation low-code) | Chaîne CI (GitHub Actions, GitLab CI) |
|---|---|---|---|
| Ce qui déclenche l'exécution | une planification (cron `0 6 * * 1`), un clic dans l'interface (Quick run), un appel à l'API | un événement : bouton (inject), minuterie (toutes les 10 s), requête HTTP, erreur d'un nœud (catch) | une modification du code : push, pull request, tag |
| Qui peut la modifier | un développeur, dans le code Python (`flow_mlops.py`), puis redéploiement | toute personne ayant accès à l'éditeur web, à la souris, puis Deploy | un développeur, dans le fichier YAML de la chaîne, revu comme du code |
| Ce qui se passe en cas d'échec | réessais automatiques (2 sur le pipeline), état Failed en rouge, tâche fautive et journaux visibles, aucun modèle promu | le nœud `catch` reçoit l'erreur : alerte dans la barre Debug et ligne horodatée dans `reports/alertes.log` | la chaîne s'arrête, le commit est marqué en échec, la fusion est bloquée |
| Comment on la versionne | le fichier `flow_mlops.py` dans Git (code) | export JSON `nodered/flows.json` commité dans Git | le fichier YAML dans le dépôt (`.github/workflows/…`) |
| Type de tâche adaptée | traitements récurrents écrits en Python : réentraînement, validation, contrôle d'explicabilité | brancher ces traitements sur des événements sans code : bouton métier, surveillance du modèle en service | valider le code à chaque modification : tests, analyse, construction de l'image Docker |

**Conclusion.** Prefect exécute et surveille des traitements récurrents écrits en Python ; Node-RED branche ces traitements sur des événements (un bouton, une minuterie, une erreur) sans code ; une chaîne CI valide le code à chaque modification. Les trois sont complémentaires : la CI garantit que le code est bon, Prefect garantit que le traitement tourne et respecte la règle de qualité, Node-RED relie le tout aux utilisateurs et à la surveillance.

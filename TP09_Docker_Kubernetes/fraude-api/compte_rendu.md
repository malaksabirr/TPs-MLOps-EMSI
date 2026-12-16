# TP 9 : Conteneuriser un modèle avec Docker et le déployer sur Kubernetes

Les sorties brutes sont dans `preuves/`. Transaction de test : `montant=1800, anciennete=30, freq_24h=4, nuit=1`.

## Contexte et difficultés rencontrées

- **Modèle.** Le `models/model.pkl` du projet donnait 0.6738 sur la transaction de test. J'ai utilisé la forêt du TP3, retrouvée dans `mlartifacts` (modèle `m-495299b9f0e24c958e8a3314a025ebcd`), qui donne **0.8899**. Deux modèles des artefacts donnent 0.8899 (`m-495299b9f0e24c958e8a3314a025ebcd` et `m-768b1981873b4356b4a6d98d1987e9e5`) : ils ont la même empreinte SHA-1, `aa22fcc6783cd4574dfaadc75f87b2c8ea9712d2`, qui est aussi celle de `fraude-api/models/model.pkl`. Le `models/model.pkl` d'origine du projet est un fichier différent (SHA-1 `64459f276ee85c57cccfe07d629418d8f4b74b7e`), qui donne 0.6738.
- **Réseau lent.** Le premier build a duré environ 24 minutes, avec des timeouts de pip. J'ai ajouté au Dockerfile `ENV PIP_DEFAULT_TIMEOUT=300 PIP_RETRIES=10` et un cache pip (`RUN --mount=type=cache,target=/root/.cache/pip`).
- **Taille de l'image.** `fraude-api:1.0` fait 691 Mo, dont 177 Mo pour l'image de départ `python:3.12-slim`.

## Question 1 : image et conteneur

Une **image** est un modèle figé, en lecture seule : système minimal, Python, bibliothèques, code et modèle. Un **conteneur** est une exécution de cette image : un processus isolé, avec son propre nom d'hôte et une couche modifiable qui disparaît avec lui. Une même image peut lancer plusieurs conteneurs. Dans Kubernetes, mes deux pods venaient de la même image.

Après une modification de `main.py`, l'image et les conteneurs déjà lancés ne changent pas, car le code a été copié au moment du build. Il faut :

1. reconstruire l'image avec une nouvelle étiquette (`docker build -t fraude-api:1.1 .`) ;
2. remplacer le conteneur : arrêter l'ancien et lancer le nouveau. Avec Kubernetes : `kind load docker-image`, puis `kubectl set image`.

## Question 2 : pourquoi `==` dans requirements.txt

`==` fixe la version exacte. Un build fait aujourd'hui ou dans six mois installe les mêmes versions de ces bibliothèques. Leurs dépendances indirectes, elles, ne sont pas fixées par ce fichier.

Le modèle a été entraîné et enregistré avec scikit-learn **1.9.1**. Un fichier pickle dépend de la structure interne de la bibliothèque. Sans version, pip installerait la dernière disponible, avec trois risques :

- un avertissement `InconsistentVersionWarning` ;
- une erreur au chargement, et donc une API qui ne démarre pas ;
- des prédictions différentes sans erreur visible, ce qui est le cas le plus dangereux.

## Question 3 : durées de reconstruction (étape 9)

Dans les deux cas, j'ai modifié seulement `api/main.py`, puis reconstruit l'image.

| Ordre du Dockerfile | Durée | Installation pip |
|---|---|---|
| Bon ordre : `requirements.txt`, pip, puis le code | **1,3 s** | `CACHED`, 0,0 s |
| Mauvais ordre : `COPY . .` avant pip | **59,7 s** | réexécutée, 36,3 s |

Le mauvais ordre est environ **46 fois plus lent**. Chaque instruction qui modifie les fichiers crée une couche. Docker réutilise une couche si l'instruction et les fichiers copiés n'ont pas changé. Dès qu'une couche change, toutes les suivantes sont refaites.

- **Bon ordre :** `requirements.txt` n'a pas changé, donc la couche pip vient du cache. Seules les copies du code et du modèle sont refaites.
- **Mauvais ordre :** `COPY . .` contient `main.py`. Sa modification invalide cette couche, donc aussi l'installation pip qui suit.

L'écart est ici *sous-estimé* : le cache pip monté dans le `RUN` évite de retélécharger les paquets. Sans lui, chaque changement de code aurait relancé les téléchargements, qui expliquent les 24 minutes du premier build.

Pour la mesure du mauvais ordre, j'ai exclu du contexte le `.tar` de 150 Mo et `preuves/`.

## Question 4 : RUN, CMD, `--host 0.0.0.0` et EXPOSE

- **`RUN`** s'exécute pendant la construction, et son résultat est enregistré dans l'image (ici, `pip install`).
- **`CMD`** s'exécute au démarrage de chaque conteneur (ici, `uvicorn`).
- **`--host 0.0.0.0`** fait écouter uvicorn sur toutes les interfaces réseau du conteneur. Par défaut, il écoute sur `127.0.0.1`, c'est-à-dire seulement à l'intérieur du conteneur. Ni `-p` ni le Service Kubernetes ne pourraient alors le joindre.
- **`EXPOSE` ne suffit pas.** Il documente le port, sans l'ouvrir sur la machine. Il faut le publier avec `docker run -p 8000:8000`. Dans Kubernetes, c'est le Service (`port: 80` vers `targetPort: 8000`) qui donne accès aux pods.

## Question 5 : Deployment, Service et étiquette

- **Le Deployment** décrit l'état voulu (image, 2 replicas) et le maintient. Il recrée les pods perdus et gère les mises à jour et les retours en arrière.
- **Le Service** donne une adresse stable (`http://fraude-api`) et répartit les requêtes entre les pods prêts, dont les noms et les adresses IP changent.
- **L'étiquette `app: fraude-api`** fait le lien. Le Deployment s'en sert pour reconnaître ses pods, et le Service pour trouver ceux auxquels envoyer les requêtes.

Si le `selector` du Service dit `app: fraude`, aucun pod ne correspond. Le Service existe, mais sa liste d'endpoints est vide et les requêtes vers `http://fraude-api` échouent. Les pods restent pourtant `1/1 Running`. `kubectl get endpoints fraude-api` permet de repérer l'erreur. Je n'ai pas provoqué ce cas : c'est le comportement attendu.

## Question 6 : 0/1 avant 1/1, et la readinessProbe

`0/1` signifie que le conteneur est lancé mais pas encore prêt. Il doit importer les bibliothèques, charger le modèle et démarrer uvicorn. La `readinessProbe` interroge `/health` : tant qu'elle n'a pas de réponse correcte, le pod reste à `0/1` et le Service ne lui envoie rien. Il passe ensuite à `1/1`.

**Version 2.1 en panne (étape 19).** Le code cherchait `models/modele.pkl`, qui n'existe pas :

```
fraude-api-5646748c6d-8pnh5   1/1   Running   0
fraude-api-5646748c6d-xxs5f   1/1   Running   0
fraude-api-5d84bf5589-bfh27   0/1   Error     2 (30s ago)

FileNotFoundError: [Errno 2] No such file or directory: 'models/modele.pkl'
```

Le nouveau pod n'est jamais devenu prêt, donc Kubernetes a gardé les deux anciens. Pendant les 50 s de test, le client a reçu **505 réponses, toutes en v2.0, avec 0 erreur**. `kubectl rollout undo` a ramené le Deployment à la version 2.0.

**Sans `readinessProbe`**, un pod est considéré comme prêt dès que son conteneur démarre. Le pod 2.1 aurait été compté comme disponible pendant les quelques secondes avant son plantage. Kubernetes aurait alors pu supprimer les anciens pods et les remplacer par des pods en panne. Les clients auraient reçu des erreurs, jusqu'à une interruption complète possible.

## Question 7 : erreurs pendant la mise à jour et rôle de preStop

Pendant la mise à jour de 1.0 vers 2.0 (étape 18), le client a compté **0 erreur** sur 387 réponses. Les deux versions ont répondu en même temps pendant environ **12 s**, de 11:56:49 à 11:57:01 (`preuves/etape18_client.txt`, un bilan toutes les 2 s). Le déploiement complet a pris environ 22 s, de `kubectl set image` (11:56:37) à la fin de `rollout status` (11:56:59), car il comprend aussi le démarrage du premier pod 2.0, avant sa première réponse (`preuves/etape18_rollout.txt`) :

```
11:56:47 {'v1.0': 20} pods: 2 erreurs: 0
11:56:49 {'v1.0': 19, 'v2.0': 1} pods: 3 erreurs: 0
...
11:57:01 {'v2.0': 13, 'v1.0': 5} pods: 3 erreurs: 0
11:57:03 {'v2.0': 22} pods: 2 erreurs: 0
```

Les lignes `pods: 3` s'expliquent par la mise à jour progressive : pendant la transition, un nouveau pod démarre avant qu'un ancien soit retiré. Trois pods différents peuvent donc répondre dans le même intervalle de 2 s.

Quand un pod est supprimé, Kubernetes le retire du Service et l'arrête **en parallèle**. Le retrait met un court instant à se propager. `preStop: sleep 5` retarde l'arrêt d'uvicorn de 5 secondes : le pod répond encore aux requêtes qui lui arrivent pendant ce délai. Sans `preStop`, certaines requêtes pourraient atteindre un pod déjà arrêté et échouer.

## Question 8 : avantages et mesures obtenues

| Avantage | Mesure obtenue |
|---|---|
| **Cohérence** | Même probabilité partout : **0.8899** sur la machine, dans Docker et dans Kubernetes. Capture prise après les étapes 18 et 19 : le cluster exécutait la version 2.0 ; la probabilité reste 0,8899. |
| **Portabilité** | `docker save` produit `fraude-api-1.0.tar` (**150 Mo**). Après `docker load`, l'IMAGE ID est le même qu'avant : **`cc6f424e2e3b`**. |
| **Évolutivité** | Passage de 2 à 4 replicas avec une seule commande : les 4 pods étaient prêts en **12 s** environ et ont tous répondu, avec 0 erreur. |

**Détail des étapes 15 à 17.** Les nombres de réponses ci-dessous (53/47, 32/21/19/17, 89 contre 100) viennent d'un essai séparé, enregistré dans `preuves/etapes15_17.txt`. Les noms de pods y sont donc différents de ceux de la capture d'auto-réparation.

- **Répartition sur 2 pods :** 53 et 47 réponses.
- **Auto-réparation (capture finale, avec 4 replicas) :** juste après la suppression du pod `drsm4`, celui-ci est en `Terminating` et son remplaçant `r4cjm` est déjà en `ContainerCreating` (AGE 0 s). 15 s plus tard, les 4 pods sont à `1/1`, dont `r4cjm` (AGE 15 s).
- **Répartition sur 4 pods :** 32, 21, 19 et 17 réponses.

Le nombre total de réponses n'a pas augmenté avec 4 pods (89 en 10 s, contre 100 avec 2 pods). Mon client envoie ses requêtes une par une, avec une pause de 0,05 s : il ne sature pas l'API. Ce test montre la répartition de la charge, pas un gain de débit. Il faudrait des clients en parallèle pour mesurer ce gain.

# TP 10 : Construire, déployer et sécuriser l'API REST du modèle

Les sorties brutes sont dans `preuves/` (un fichier par étape) et les mesures dans `bilan-tp10.md`. Transaction de test (Mme Benali) : `montant=1800, anciennete=30, freq_24h=4, nuit=1`. Elle donne **0,8899** dans toutes les versions de l'API : Flask, FastAPI, brouillon, version sécurisée en HTTPS et conteneur sécurisé.

## Environnement et écarts avec l'énoncé

- **Modèle.** J'ai copié `fraude-api/models/model.pkl` du TP 9 (SHA-1 `aa22fcc6…`), qui donne 0,8899. Le `models/model.pkl` du projet donne 0,6738.
- **Port de Flask : 5050 au lieu de 5000.** Sur macOS, le port 5000 est occupé par le récepteur AirPlay (processus `ControlCenter`).
- **« 422 Unprocessable Entity » au lieu de « 422 Unprocessable Content ».** Ma version locale de FastAPI (0.141.1) est plus ancienne que celle de l'énoncé, et seul le libellé change : le code 422 et le JSON sont identiques.
- **Dockerfiles.** Comme au TP 9, mon réseau est lent. J'ai ajouté aux deux Dockerfiles `ENV PIP_DEFAULT_TIMEOUT=300 PIP_RETRIES=10` et un cache pip (`RUN --mount=type=cache,...`). Le reste est conforme à l'énoncé. Chaque image a été construite en 32 s environ.
- **Clé d'API.** La clé générée fait 43 caractères. Elle est masquée (`<CLE>`) dans tous les fichiers de `preuves/`.
- **Étape 13.** J'ai attendu une minute avant l'attaque, pour que les 6 appels de l'étape 12 ne soient plus comptés. Le résultat est donc exactement 60 × 200.
- **Étape 14.** Lancée juste après l'étape 13, l'attaque sur la version sécurisée a d'abord reçu **429** : la limite de débit était atteinte, ce qui montre que la limite passe avant la validation. Rejouée une minute plus tard, elle a reçu 422.

## Question 1 : Flask 500 ou FastAPI 422 ?

**FastAPI aide le développeur de l'application cliente.** Pour `montant=abc` :

- **Flask** répond `500 INTERNAL SERVER ERROR` avec une page HTML générique. Le code 500 signifie « le serveur a planté » : le client ne sait ni que l'erreur vient de lui, ni quel champ corriger. Le détail (`ValueError: could not convert string to float: 'abc'`) n'apparaît que dans le terminal du serveur.
- **FastAPI** répond `422` en JSON, avant même d'appeler le modèle : `"type":"float_parsing","loc":["body","montant"],"msg":"Input should be a valid number..."`. Le 4xx dit que la requête est en faute, et `loc` désigne le champ à corriger. Le JSON peut aussi être traité automatiquement par le programme client.

## Question 2 : 404, 405 et 422 (étape 4)

| Code | Appel | Signification |
|---|---|---|
| **404 Not Found** | `POST /predict` | L'adresse n'existe pas : l'ancienne route a été remplacée par `/v1/predict`. |
| **405 Method Not Allowed** | `GET /v1/predict` | L'adresse existe, mais pas pour cette méthode : la route n'accepte que `POST`. |
| **422 Unprocessable Entity** | `POST /v1/predict` avec `montant=-5` ou `pays=MA` | La route et la méthode sont bonnes, mais le contenu ne respecte pas le schéma `Transaction` : `greater_than` (montant ≤ 0) ou `extra_forbidden` (champ inconnu). |

Les trois sont des erreurs du client (4xx). Elles se distinguent par le niveau où la requête est refusée : l'adresse (404), la méthode (405) ou les données (422).

## Question 3 : chargement unique et tests (étape 6)

| Version | Débit | Médiane | p95 |
|---|---|---|---|
| Modèle chargé une seule fois (`main.py`) | 32 req/s | **29,4 ms** | 39,9 ms |
| Modèle rechargé à chaque appel (`main_lent.py`) | 14 req/s | **67,4 ms** | 96,6 ms |

Le rapport des médianes est de **2,3** (67,4 / 29,4). Relire et désérialiser un fichier de 8 Mo à chaque requête coûte environ 38 ms de plus. Les deux versions renvoient pourtant la même probabilité, 0,8899.

**Les 5 tests passent aussi avec `main_lent.py`.** Je l'ai vérifié en lançant les mêmes tests sur `api.main_lent` : `5 passed` (`preuves/q3_tests_sur_main_lent.txt`). Ces tests sont **fonctionnels** : ils vérifient le code HTTP et la valeur renvoyée, jamais la durée. Or la version lente renvoie exactement les mêmes réponses, juste plus lentement.

**Tests qui auraient détecté le problème :**

- un **test de performance** avec un seuil, par exemple 100 appels dont la médiane doit rester sous 40 ms, ou `tests/charge.py` lancé dans l'intégration continue ;
- un **test unitaire** qui remplace `joblib.load` par un espion (`unittest.mock.patch`) et vérifie qu'il n'est pas appelé pendant `predict`.

## Question 4 : plusieurs processus et limite de débit (étapes 7 et 13)

| Serveur | Débit | Médiane | p95 |
|---|---|---|---|
| 1 processus, 20 clients | **33 req/s** | 565,3 ms | 914,4 ms |
| 2 processus (`--workers 2`), 20 clients | **66 req/s** | 317,8 ms | 443,4 ms |

Le débit double. Avec un seul processus, le calcul de la forêt (code Python et numpy) avance à la file. Avec deux processus, deux requêtes sont calculées en même temps, sur deux cœurs.

**Avec `--workers 2`, la limite de 60 requêtes par minute n'est plus respectée exactement.** Le dictionnaire `appels` de `limiter_debit` est en mémoire, et chaque processus a le sien. Une même clé peut donc obtenir jusqu'à 60 réponses par processus, soit **120 par minute** avec 2 processus. Je l'ai mesuré (`preuves/q4_limite_2workers.txt`) :

- avec une nouvelle connexion par requête, les requêtes se répartissent entre les deux processus : **120 × 200** et 30 × 429 sur 150 ;
- avec `inonder.py`, qui réutilise une seule connexion (`requests.Session`), toutes les requêtes arrivent au même processus : 60 × 200. La limite **semble** respectée, mais seulement par hasard.

La limite réelle dépend donc du nombre de processus et de la répartition des connexions. Elle est aussi remise à zéro à chaque redémarrage. Pour une limite exacte, le compteur doit être partagé : une passerelle d'API, ou un stockage commun comme Redis.

## Question 5 : clé longue en HTTP ? (étape 9)

**Non.** En HTTP, l'espion a lu en clair l'en-tête `X-API-Key: admin` et le dossier `{"montant": 1800, ...}`. Une clé de 43 caractères aléatoires aurait été lue de la même façon, au premier appel. Sa longueur protège contre la devinette (étape 10), pas contre l'écoute. Une fois volée, la clé donne le même accès qu'au client légitime.

En HTTPS, l'espion n'a vu que des octets chiffrés (`16 03 01 ...` pour la poignée de main TLS, puis `17 03 03 ...` pour les données), et le client a reçu sa réponse normalement.

**Il faut toujours combiner :** une **clé forte** (aléatoire, longue, vérifiée à temps constant) **et HTTPS**. On y ajoute la conservation de la clé hors du code et des journaux (pratiques 3 et 8), sinon elle fuit par un autre chemin.

## Question 6 : protéger contre les millions d'essais de clé (étape 10)

`limiter_debit` dépend de `verifier_cle` : une requête avec une mauvaise clé est refusée en 401 **avant** d'être comptée. Le journal le confirme : 14 × 401, et aucun 429 pendant l'attaque.

Protections possibles :

1. **Limiter aussi les échecs, par adresse IP.** On compte les 401 par IP (par exemple 10 par minute). Au-delà, l'IP reçoit 429 ou est bloquée pendant un temps croissant. Ce compteur s'applique **avant** la vérification de la clé.
2. **Une limite globale à l'entrée du service.** Une passerelle d'API, Nginx (`limit_req`) ou un pare-feu applicatif limite le nombre de requêtes par IP, avant même l'application.
3. **Une alerte sur le journal.** Une rafale de 401 déclenche une alerte, et l'IP peut être bannie automatiquement (fail2ban).

Même sans ces protections, une clé de 43 caractères tirée par `secrets.token_urlsafe(32)` compte 2^256 valeurs possibles. Un million d'essais n'a aucune chance de la trouver. Les protections ci-dessus évitent surtout la saturation du service et signalent l'attaque.

## Question 7 : `.env` dans `.gitignore` et dans `.dockerignore`

Ce sont deux chemins de fuite indépendants :

- **`.gitignore`** empêche que la clé parte dans le dépôt Git. Une fois commitée, elle reste dans l'historique, même après suppression, et chaque clone la contient.
- **`.dockerignore`** empêche que `.env` entre dans le contexte de construction, et donc qu'un `COPY . .` le copie dans l'image. Toute personne qui récupère l'image pourrait alors le lire. À l'étape 11, l'image mauvaise donnait sa clé à `docker history` et à `printenv` ; l'image sécurisée ne contient ni clé ni `.env` (`ls -a /app` : `api`, `models`, `requirements.txt`).

Chacun ne protège que son propre canal, d'où les deux fichiers.

**En production**, la clé vient d'un **coffre à secrets** : HashiCorp Vault, AWS Secrets Manager, Azure Key Vault, ou un Secret Kubernetes. Elle est injectée au lancement comme variable d'environnement, ce que j'ai simulé avec `--env-file .env`. Elle n'est jamais écrite dans le code ni dans l'image, et on peut la changer sans reconstruire l'image.

## Question 8 : pourquoi une probabilité pour `nuit = 7` est pire qu'une erreur 500

Une **erreur 500** est visible : le client sait que la requête a échoué, l'erreur apparaît dans les journaux et la supervision, et quelqu'un la corrige.

Pour `nuit = 7`, le brouillon a renvoyé `200 {"fraude":true,"probabilite":0.8899}`. La réponse a l'air **valide**, alors que le modèle n'a jamais vu une telle valeur : `nuit` ne vaut que 0 ou 1. Le résultat est sans valeur, mais il est **accepté et utilisé** en silence : une opération bloquée à tort, ou une fraude acceptée. Personne ne s'en aperçoit.

Le même problème touche le montant négatif (`200`, probabilité 0,0011, donc fraude jugée improbable). Un attaquant peut aussi s'en servir pour explorer le modèle avec des valeurs absurdes et trouver celles qui font passer une fraude.

C'est le cas le plus dangereux : **une erreur silencieuse**. La validation (`Field(ge=0, le=1)`) transforme ce cas en un 422 explicite.

## Question 9 : code de l'API ou déploiement ?

| Pratique | Assurée par | Dans ce TP |
|---|---|---|
| 1 HTTPS | **Déploiement** | options `--ssl-certfile` d'uvicorn ; en production, un proxy (Nginx, passerelle) avec un certificat reconnu |
| 2 Clé d'API | **Code** | `APIKeyHeader`, `secrets.compare_digest` |
| 3 Secrets | **Les deux** | le code lit `os.environ["API_KEY"]` ; le déploiement fournit la clé (`--env-file`, coffre) et l'exclut de Git et de l'image |
| 4 Validation | **Code** | schéma `Transaction` : types, `Field(...)`, `extra="forbid"` |
| 5 Limite de débit | **Code ici**, déploiement en production | `limiter_debit` en mémoire ; en production, une passerelle ou Redis (question 4) |
| 6 Erreurs discrètes | **Code et configuration** | `debug=False`, et la validation qui renvoie 422 au lieu d'un plantage ; ne jamais lancer en mode debug |
| 7 Sans privilèges | **Déploiement** | `USER app` dans le Dockerfile |
| 8 Journal | **Code** pour le contenu, **déploiement** pour l'exploitation | le code n'écrit ni clé ni donnée client ; la collecte, la conservation et les alertes sur 401, 422 et 429 relèvent de l'exploitation |

Les pratiques 2, 4, 6 et le contenu du journal (8) sont dans le code. Les pratiques 1 et 7 viennent du déploiement. Les secrets (3) et la limite de débit (5) demandent les deux.

# TP 11 : Applications web et mobile pour le modèle (Flask, Django, React Native)

Les sorties brutes sont dans `preuves/` (un fichier par étape), les captures dans `captures/` et les tableaux dans `bilan-tp11.md`. Transaction de test (Mme Benali) : `montant=1800, anciennete=30, freq_24h=4, nuit=1`. Elle donne **0,8899** partout : site Flask (v1 et v2), site Django, application mobile, API lancée avec uvicorn puis dans le conteneur.

## Environnement et écarts avec l'énoncé

- **Parcours mobile : React Native (Expo)**, dans le navigateur (port 8081). Le dossier `app_fraude/` n'est que le modèle de départ Flutter : il n'est pas commité.
- **Node.js 26.14 au lieu de Node 20.** Avec Node 20.20, `npm run web` plantait (`fs.promises.glob is not a function`) : la version d'Expo installée exige Node ≥ 22.13. Après `nvm use 26`, la commande affiche `Waiting on http://localhost:8081`.
- **Port de Flask : 5001 au lieu de 5000.** Sur macOS, le port 5000 est occupé par AirPlay (`ControlCenter`).
- **Captures.** Les écrans ont été pilotés et photographiés avec un navigateur Chromium automatisé (Playwright), à la taille d'un iPhone 13 (390 × 844) pour l'application.
- **Adresse du client dans le journal du conteneur.** Sur ce poste, Docker Desktop fait apparaître les appels comme venant de `151.101.128.223` et non de `172.17.0.1`. Le reste du journal est conforme.
- **Test 8 (mode avion) non joué** : je n'avais ni téléphone avec Expo Go ni APK.

## Question 1 : pourquoi le modèle ne proteste-t-il pas pour un montant de -5 ?

Dans la version 1 du site Flask, `montant = -5` donne « Transaction normale : probabilite 0.0011 » (`flask_v1_moins5.png`). **Un modèle ne vérifie rien** : il reçoit quatre nombres et applique ses calculs, que les valeurs aient un sens ou non. Il n'a jamais vu de montant négatif pendant l'entraînement et extrapole sans prévenir. Le verdict a l'air sérieux, mais il est faux.

Les données sont maintenant vérifiées à **trois endroits**, avec les mêmes bornes (montant > 0 et ≤ 1 000 000, ancienneté 0-600, freq_24h 0-500, nuit 0 ou 1) :

| Où | Comment | Résultat pour -5 |
|---|---|---|
| Site Flask v2 | dictionnaire `BORNES` avant `predict_proba` | « Valeur hors bornes : montant » |
| Site Django | `forms.py` (`min_value=0.01`) | « Assurez-vous que cette valeur est supérieure ou égale à 0.01. », aucun appel à l'API |
| API | schéma pydantic `Transaction` (`gt=0`, `extra="forbid"`) | 422, affiché par l'application : « Donnees saisies invalides. » |

L'API reste le dernier rempart, puisque n'importe quel client peut l'appeler.

## Question 2 : Flask charge `model.pkl`, Django appelle l'API

| | Flask (modèle dans le site) | Django (appelle l'API) |
|---|---|---|
| Livraison d'une nouvelle version du modèle | copier le nouveau `model.pkl` dans **chaque** site qui l'embarque et redémarrer chacun | changer le modèle **une seule fois** dans l'API ; Django, l'application mobile et les autres clients en profitent sans modification |
| Risque d'incohérence | deux sites peuvent servir deux versions différentes | une seule version, visible dans `version_modele` |
| Dépendances du site | scikit-learn, pandas, joblib, modèle de plusieurs Mo | seulement `requests` |
| Panne | aucune dépendance réseau | si l'API tombe, Django affiche « Service de prediction indisponible » |

Avec l'API, le modèle est un service unique et versionné, et la livraison se fait à un seul endroit. Le contrat (champs envoyés et renvoyés) doit simplement rester le même.

## Question 3 : les fichiers de Django ; ce que la base garde et pas le journal

- **`models.py`** décrit la table `Verification` (date, montant, ancienneté, freq_24h, nuit, probabilité, fraude, id_requete). Les migrations en tirent la table SQL.
- **`forms.py`** décrit le formulaire `TransactionForm` et ses bornes. Django valide la saisie avant tout appel.
- **`views.py`** contient la vue `verifier` : elle valide le formulaire, appelle l'API avec la clé, enregistre le résultat et choisit le message à afficher.
- **`urls.py`** associe les adresses aux vues : `/` pour la page de contrôle, `/admin/` pour l'administration.
- **`admin.py`** inscrit `Verification` dans l'administration, pour consulter l'historique.

**La base du site garde les données du client** (montant, ancienneté, fréquence, nuit) avec le verdict et la date. **Le journal de l'API ne garde que** `id`, `version`, `proba` et `duree_ms`, sans aucune donnée personnelle ni clé (pratique 8 du TP 10). Les rôles sont différents. La banque a besoin de l'historique de ses dossiers, et cet historique est protégé par la connexion à l'administration. Le journal technique est lu par l'exploitation et peut être copié vers d'autres outils : il ne doit donc pas contenir de données client. Les deux sont reliés par la référence : `44f937ae` est à la fois dans l'administration et dans `docker logs` (`etape16_django_admin.png`).

## Question 4 : CORS pour le navigateur, pas pour Django ni pour le téléphone

CORS est une règle **du navigateur**. Une page servie par `http://localhost:8081` qui appelle `http://localhost:8000` fait un appel vers une autre origine, parce que le port est différent. Le navigateur envoie d'abord une pré-vérification `OPTIONS /v1/predict`, et il ne transmet la vraie requête que si l'API répond avec l'en-tête `Access-Control-Allow-Origin` pour cette origine. On le voit dans le journal : `OPTIONS ... 200` juste avant la prédiction `5e757be6` de l'application, et rien avant celle de Django (`44f937ae`). Au test 6, quand le conteneur ne déclare aucune origine, on obtient `OPTIONS ... 400` et la console affiche « blocked by CORS policy ».

**Django** appelle l'API depuis son serveur Python avec `requests`, et une **application installée sur un téléphone** fait aussi un appel réseau natif. Aucun navigateur n'intervient, donc il n'y a ni origine ni contrôle CORS.

**Pour une nouvelle page sur le port 8090**, on l'ajoute dans l'API, jamais dans l'application : `ORIGINES_WEB=http://localhost:8081,http://localhost:8082,http://localhost:8090` dans `api/.env`, puis on redémarre l'API (ou on relance le conteneur avec `--env-file .env`) et on vérifie avec `python verifier_cors.py`.

## Question 5 : `localhost`, `10.0.2.2` et `kIsWeb`

- Dans l'émulateur Android, **`localhost` désigne l'émulateur lui-même**, pas le poste. L'API qui tourne sur le Mac n'y est pas.
- **`10.0.2.2`** est une adresse spéciale qui n'existe **que dans l'émulateur** : c'est le poste vu depuis l'émulateur. Dans Chrome, l'application tourne directement sur le poste. `10.0.2.2` n'y mène nulle part : l'appel attend jusqu'au délai et affiche « Le service ne repond pas ».
- **`kIsWeb`** (Flutter) vaut `true` quand l'application tourne dans un navigateur. `config.dart` choisit donc l'adresse tout seul : `kIsWeb ? 'http://localhost:8000' : 'http://10.0.2.2:8000'`. Dans le parcours React Native, l'adresse se règle dans `src/config.js`.
- **Pour un vrai téléphone**, on met l'adresse IP du poste sur le même wifi : ici `http://192.168.0.100:8000` (étape 3). L'API doit écouter sur `0.0.0.0` et le pare-feu doit laisser passer le port 8000.

## Question 6 : tester la couche service avant l'écran ; le cas 5 sans délai

La couche service (`src/service.js`) concentre tout le dialogue avec l'API : adresse, clé, délai et traduction des codes en messages. En la testant seule avec `node essai.mjs` (étape 12), on vérifie **les cinq situations en quelques secondes et sans interface** : Benali, -5, mauvaise clé, API arrêtée et API muette. Si un message est faux, on sait que l'erreur vient de la couche service et pas de l'affichage. L'écran n'a plus ensuite qu'à afficher `resultat` ou `erreur`.

**Sans délai d'attente au cas 5**, le serveur muet accepte la connexion mais ne répond jamais : `fetch` attendrait sans fin, ou jusqu'au délai très long du système. Le bouton resterait grisé avec l'indicateur qui tourne, et l'utilisateur ne pourrait rien faire d'autre que fermer l'application. Avec `AbortController` et 8 000 ms, l'appel est interrompu et le message « Le service ne repond pas, reessayez. » s'affiche après **8,1 s** (test 5).

## Question 7 : les quatre états de l'écran

1. **Saisie** : le formulaire est prêt et le bouton « Verifier » est actif (`etape14_benali_etat1_saisie.png`).
2. **Chargement** : l'appel est en cours, le bouton est grisé et un indicateur tourne (`etape14_benali_etat2_chargement.png`).
3. **Résultat** : « Fraude probable », probabilité 0.8899, modèle 1.0.0 et référence (`etape14_benali.png`).
4. **Erreur** : message clair, par exemple « Donnees saisies invalides. », et l'application reste utilisable (`etape14_montant_moins5.png`).

**Le bouton est désactivé pendant l'appel** (`disabled={enCours}`) pour empêcher les envois multiples. Un utilisateur impatient qui clique plusieurs fois provoquerait plusieurs prédictions, donc plusieurs lignes dans le journal et des appels qui comptent dans la limite de débit (429). Les réponses pourraient aussi arriver dans le désordre et afficher un résultat qui ne correspond pas à la dernière saisie. Le bouton grisé montre aussi à l'utilisateur que sa demande est en cours.

## Question 8 : de uvicorn au conteneur sans modifier les applications

C'est **le contrat** qui l'a rendu possible : même adresse (`http://localhost:8000`, grâce à `-p 8000:8000`), même route `POST /v1/predict`, même en-tête `X-API-Key`, mêmes champs envoyés et renvoyés. La configuration aussi est restée la même, car le conteneur reçoit **le même `.env`** au lancement (`--env-file .env`) : même clé et mêmes origines autorisées (le journal affiche les mêmes `['http://localhost:8081', 'http://localhost:8082']`). Les applications ne voient que l'interface HTTP, pas la façon dont l'API est déployée. Résultat : l'application (`5e757be6`) et Django (`44f937ae`) ont continué à obtenir 0,8899 sans aucune modification.

## Question 9 : la clé `cle-app-mobile-tp11`

Dans Django, la clé est lue dans `.env` **sur le serveur** : l'utilisateur ne voit que la page HTML et la clé ne quitte jamais le serveur. Dans l'application mobile, elle est écrite dans `src/config.js`, donc **livrée à l'utilisateur**. On la retrouve dans le JavaScript téléchargé par le navigateur, dans l'APK décompilé ou dans l'onglet réseau (en-tête `X-API-Key`).

Elle ne reste secrète que **si l'application ne sort pas d'un cercle de confiance** : application interne installée sur les seuls téléphones des agents de la banque, sur un réseau privé, et clé propre à cette application qu'on peut révoquer seule.

**Pour une application grand public**, aucune clé partagée ne doit être embarquée :
- l'utilisateur s'authentifie (identifiant + mot de passe, OAuth 2 / OpenID Connect) et l'application reçoit un **jeton personnel à durée courte**, renouvelable et révocable ;
- ou l'application appelle un **serveur intermédiaire** (comme Django ici) qui détient seul la clé de l'API ;
- on ajoute une limite de débit **par utilisateur**, la surveillance du journal (401, 429) et la rotation des clés.

## Question 10 : HTTP en clair refusé par Android

Pour le TP, on a autorisé le HTTP en clair (`android:usesCleartextTraffic="true"`). Avant de publier :

- **Côté API** : la servir en **HTTPS** avec un certificat reconnu (Let's Encrypt, ou celui du fournisseur cloud), par exemple derrière un reverse proxy ou un load balancer, sous un vrai nom de domaine (`https://api.banque.ma`). Le TP 10 (pratique 1) a montré qu'en HTTP la clé et le dossier circulent en clair. Il faut aussi mettre dans `ORIGINES_WEB` les vraies adresses HTTPS des pages web, et non plus `localhost`.
- **Côté application** : **retirer `usesCleartextTraffic="true"`** du manifeste, ou ne l'autoriser que pour le développement avec une `network_security_config` limitée à l'émulateur. Il faut aussi remplacer l'adresse de `config.js` ou `config.dart` par l'URL `https://...` de production (jamais `localhost`, `10.0.2.2` ni une IP privée), garder la permission `INTERNET`, et ne plus embarquer de clé partagée (question 9).

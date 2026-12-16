# TP 11 - Bilan
Parcours mobile : React Native (Expo, Node 26.14)     Appareil : navigateur (Chromium, taille iPhone 13, port 8081)

Captures dans `captures/`, sorties brutes dans `preuves/`.

## Contrat (etape 3)
`POST /v1/predict`, en-tete `X-API-Key`. Adresse : `http://localhost:8000` (poste : `http://192.168.0.100:8000`).

| Champ envoye | Type    | Bornes              |   | Champ renvoye  | Type    |
|--------------|---------|---------------------|---|----------------|---------|
| montant      | number  | > 0 et <= 1 000 000 |   | fraude         | boolean |
| anciennete   | integer | 0 a 600 (mois)      |   | probabilite    | number  |
| freq_24h     | integer | 0 a 500             |   | version_modele | string  |
| nuit         | integer | 0 ou 1              |   | id_requete     | string  |

Codes : 200 prediction ; 401 cle absente ou fausse ; 422 donnees invalides ; 429 trop de demandes.

## Flask et Django (etapes 4 a 9)
| Test                      | Flask v1                            | Flask v2                       | Django                                                     |
|---------------------------|-------------------------------------|--------------------------------|------------------------------------------------------------|
| Mme Benali                | Fraude probable : probabilite 0.8899 | Fraude probable : probabilite 0.8899 | Fraude probable : probabilite 0,8899 - modele 1.0.0, reference 44f937ae |
| montant = -5              | Transaction normale : probabilite 0.0011 (verdict absurde) | Valeur hors bornes : montant | Assurez-vous que cette valeur est superieure ou egale a 0.01. |
| API arretee               | (sans objet)                        | (sans objet)                   | Service de prediction indisponible, reessayez plus tard.   |

Captures : `flask_v1_benali.png`, `flask_v1_moins5.png`, `flask_v2_benali.png`, `flask_v2_moins5.png`,
`etape16_django.png`, `test7_django_moins5.png`, `test4_conteneur_arrete_django.png`, `etape16_django_admin.png`.

## Ecran mobile : les quatre etats (etapes 13 et 14)
| Etat          | Capture                                         |
|---------------|-------------------------------------------------|
| 1 saisie      | `etape14_benali_etat1_saisie.png`               |
| 2 chargement  | `etape14_benali_etat2_chargement.png` (bouton grise, indicateur) |
| 3 resultat    | `etape14_benali.png` (Fraude probable, 0.8899, modele 1.0.0 - ref. 4a0e8544) |
| 4 erreur      | `etape14_montant_moins5.png` (Donnees saisies invalides.) |

## Plan de tests (etape 17)
API dans le conteneur `fraude-tp11` (image `fraude-api:tp11`).

| # | Test                  | Message attendu                         | Obtenu | Capture |
|---|-----------------------|-----------------------------------------|--------|---------|
| 1 | Mme Benali            | verdict, 0.8899, version, reference     | Fraude probable, Probabilite 0.8899, modele 1.0.0 - ref. a747d374 | `test1_benali.png` |
| 2 | montant = -5          | Donnees saisies invalides.              | Donnees saisies invalides. (422) | `test2_moins5.png` |
| 3 | mauvaise cle          | Application non autorisee.              | Application non autorisee. (401) | `test3_mauvaise_cle.png` |
| 4 | conteneur arrete      | Pas de connexion / Service indisponible | application : Pas de connexion au service. ; Django : Service de prediction indisponible, reessayez plus tard. | `test4_conteneur_arrete_application.png`, `test4_conteneur_arrete_django.png` |
| 5 | API muette            | Le service ne repond pas, reessayez.    | Le service ne repond pas, reessayez. apres 8,1 s, bouton grise pendant l'attente | `test5_api_muette.png`, `test5_api_muette_etat2_chargement.png` |
| 6 | sans CORS (web)       | Pas de connexion au service.            | Pas de connexion au service. ; console : « blocked by CORS policy ... No 'Access-Control-Allow-Origin' header » ; journal : « origines web autorisees (CORS) : AUCUNE » puis OPTIONS /v1/predict 400 | `test6_sans_cors.png` |
| 7 | Django, montant -5    | refuse, aucune ligne dans le journal    | Assurez-vous que cette valeur est superieure ou egale a 0.01. ; journal de l'API : 5 lignes avant, 5 apres ; 0 enregistrement en base | `test7_django_moins5.png` |
| 8 | mode avion (tel.)     | Pas de connexion au service.            | non joue : pas de telephone ni d'Expo Go sur le poste | - |

Aucun test n'a donne d'ecran blanc, de trace technique ou de bouton bloque.

## Trace (etape 16)
Reference application : 5e757be6  Reference Django : 44f937ae  Lignes du journal (`docker logs fraude-tp11`) :

    INFO:     151.101.128.223:23240 - "OPTIONS /v1/predict HTTP/1.1" 200 OK
    2026-12-15 11:43:28,351 INFO prediction id=5e757be6 version=1.0.0 proba=0.8899 duree_ms=32.1
    INFO:     151.101.128.223:23240 - "POST /v1/predict HTTP/1.1" 200 OK
    2026-12-15 11:43:31,004 INFO prediction id=44f937ae version=1.0.0 proba=0.8899 duree_ms=29.7
    INFO:     151.101.128.223:16800 - "POST /v1/predict HTTP/1.1" 200 OK

La ligne OPTIONS (pre-verification CORS) precede seulement l'appel de l'application web ; Django appelle
l'API de serveur a serveur. La reference 44f937ae se retrouve aussi dans l'administration Django.
Le journal ne contient ni cle ni donnee client.

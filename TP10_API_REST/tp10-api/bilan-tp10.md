# TP 10 - Bilan

Mesures relevees le 5 decembre 2026 sur un Mac Intel (12 coeurs logiques). Les sorties brutes sont dans `preuves/`.

## Mesures (etapes 6 et 7)
| Mesure                          | req/s | mediane  | p95      |
|---------------------------------|-------|----------|----------|
| Modele charge une seule fois    | 32    | 29,4 ms  | 39,9 ms  |
| Modele recharge a chaque appel  | 14    | 67,4 ms  | 96,6 ms  |
| 1 processus, 20 clients         | 33    | 565,3 ms | 914,4 ms |
| 2 processus, 20 clients         | 66    | 317,8 ms | 443,4 ms |

- Recharger le modele a chaque appel multiplie la mediane par 2,3 (67,4 / 29,4 ms) et divise le debit par 2,3 (32 -> 14 req/s).
- Passer de 1 a 2 processus double le debit (33 -> 66 req/s) et divise la mediane par 1,8 (565,3 -> 317,8 ms).

## Securite (etapes 9 a 16)
| Pratique             | Attaque            | Brouillon                                                    | Version securisee                                                  |
|----------------------|--------------------|--------------------------------------------------------------|--------------------------------------------------------------------|
| 1 HTTPS              | espion             | cle `X-API-Key: admin` et dossier lus en clair (287 octets)  | octets chiffres (TLS) ; le client obtient quand meme 0,8899        |
| 2 Cle d'API          | dictionnaire       | cle trouvee en 11 essais : `admin`                           | 14 essais, 14 refus 401                                            |
| 3 Secrets            | docker history     | `admin` dans le code ; image mauvaise : `ENV API_KEY=k3y-ex3mple-2026` (history et printenv) + avertissement Docker | aucune cle dans le code ni dans l'image (history vide, printenv vide) |
| 4 Validation         | entrees piegees    | 3 x 200 (montant negatif, nuit = 7, champ en plus), 3 x 500  | 6 x 422, avant d'appeler le modele                                 |
| 5 Limite de debit    | 100 requetes       | 100 x 200 en 2,8 s                                           | 60 x 200 puis 40 x 429 en 1,8 s                                    |
| 6 Erreurs discretes  | montant = abc      | 500 avec 5 123 caracteres de trace (chemin, ligne 22, bibliotheques) ; apres debug=False : 21 caracteres | 422 en JSON (151 caracteres), le champ fautif est indique          |
| 7 Sans privileges    | touch dans models/ | `root` : modele_pirate.pkl cree                               | `app` : Permission denied                                          |
| 8 Journal            | lecture des logs   | 111 lignes `cle=admin donnees={...}`                         | id, version, proba, duree ; 0 cle, 0 donnee client ; 14 x 401, 7 x 422, 42 x 429 visibles |

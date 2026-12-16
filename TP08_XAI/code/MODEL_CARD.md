# Fiche modele - detection-fraude (foret du TP 3)
## Usage prevu
Signaler une transaction pour verification humaine. Le client recoit une raison et un contrefactuel.
## Usages exclus
Blocage definitif sans revue humaine (loi 09-08, art. 11). Octroi de credit.
## Donnees
transactions.csv, 5 000 lignes, 11,4 % de fraudes, version DVC du TP 4 (v1, md5 6203c871...).
## Performances (test, 1 250 transactions)
F1 0.8636 - precision 0.8769 - rappel 0.8507.
## Explicabilite
SHAP (TreeExplainer) par decision ; graphiques globaux journalises dans MLflow.
Variables les plus influentes : montant, puis anciennete, nuit, freq_24h.
## Equite (groupe A/B fictif du TP)
Fausses alertes : A 1,08 % ; B 2,13 %. Variable proxy identifiee : anciennete.
## Alternatives interpretables mesurees
Logistique + log(montant) : F1 0.8593. EBM : F1 0.8538.
## Limites connues
- Donnees synthetiques (5 000 lignes, 4 variables) : le modele n'a jamais vu de vraies transactions.
- Le modele depend de l'echelle des montants : sur le jeu v2 du TP 4 (montants x 1,3), le meme
  dossier de Mme Benali passe de 0,8899 a 0,6738. Toute derive des montants (inflation, devise)
  impose un reentrainement et une surveillance de la distribution des entrees.
- Rappel de 0,85 : environ 15 % des fraudes du jeu de test ne sont pas signalees.
- L'anciennete agit comme variable proxy : les clients recents (groupe B) subissent deux fois plus
  de fausses alertes (2,13 % contre 1,08 %).
- Les explications LIME ne sont stables que pour le montant et la nuit ; l'anciennete et freq_24h
  changent de signe selon la graine : seules les deux premieres causes sont communiquees au client.
- La foret n'est pas monotone : localement, le risque peut remonter quand l'anciennete augmente.
- Seuil de decision fixe a 0,5, non optimise selon le cout reel d'une fraude manquee.
## Revue
Auteur : Malak Sabir - revue prevue dans 6 mois.

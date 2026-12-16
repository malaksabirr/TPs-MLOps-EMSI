import joblib, pandas as pd
from sklearn.model_selection import train_test_split
# Jeu v1 (celui du cours) : le jeu courant du projet est la v2 du TP 4 (montants x 1,3).
# La foret 300 arbres / profondeur 12 entrainee sur la v1 est celle copiee au TP 9.
MODELE, DONNEES = 'fraude-api/models/model.pkl', '../tp5-data/transactions_v1.csv'
m = joblib.load(MODELE)                                 # foret du TP 2/3 (300 arbres, profondeur 12)
df = pd.read_csv(DONNEES)
X, y = df.drop(columns='fraude'), df['fraude']
Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=0.25, random_state=42)     # meme decoupage
CAS = pd.DataFrame([{'montant': 1800.0, 'anciennete': 30, 'freq_24h': 4, 'nuit': 1}])  # Mme Benali

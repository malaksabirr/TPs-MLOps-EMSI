# 1. Image de depart : Python 3.12, version legere
FROM python:3.12-slim
# 2. Dossier de travail dans l'image
WORKDIR /app
# Reseau lent : timeout plus long et plus d'essais pour pip
ENV PIP_DEFAULT_TIMEOUT=300 PIP_RETRIES=10
# 3. Les bibliotheques d'abord (elles changent rarement)
COPY requirements.txt .
RUN --mount=type=cache,target=/root/.cache/pip pip install -r requirements.txt
# 4. Puis le code et le modele (ils changent souvent)
COPY api/ ./api/
COPY models/ ./models/
# 5. Le port du service et la commande de demarrage
EXPOSE 8000
CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000"]

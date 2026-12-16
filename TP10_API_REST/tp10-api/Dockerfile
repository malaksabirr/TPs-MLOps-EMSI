FROM python:3.12-slim
WORKDIR /app
# Reseau lent (comme au TP 9) : timeout plus long, plus d'essais, cache pip
ENV PIP_DEFAULT_TIMEOUT=300 PIP_RETRIES=10
COPY requirements.txt .
RUN --mount=type=cache,target=/root/.cache/pip pip install -r requirements.txt
COPY api/ ./api/
COPY models/ ./models/
# PRATIQUE 7 : un utilisateur sans privileges, jamais root
RUN useradd --create-home app
USER app
EXPOSE 8000
# PRATIQUE 3 : aucune cle dans l'image, elle est fournie au lancement
CMD ["uvicorn", "api.main_securisee:app", "--host", "0.0.0.0", "--port", "8000"]

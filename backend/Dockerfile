# ============================================================
# Image de production de l'API Connect4 Arena.
#
# Base « slim » : image Debian allégée, sans les outils de
# compilation superflus. Suffisant ici, l'application étant en
# Python pur, sans dépendance nécessitant une compilation native.
# ============================================================
FROM python:3.12-slim

# - PYTHONDONTWRITEBYTECODE : pas de fichiers .pyc, image plus propre.
# - PYTHONUNBUFFERED : logs émis immédiatement, sans mise en tampon,
#   ce qui rend le suivi en temps réel lisible dans Render.
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# Les dépendances sont copiées et installées avant le code : tant que
# requirements.txt ne change pas, cette couche est réutilisée depuis le
# cache, ce qui accélère nettement les reconstructions.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copie du code applicatif.
COPY app ./app

# Démarrage en forme JSON (exec) : les signaux d'arrêt sont transmis
# directement à uvicorn, ce qui rend l'arrêt du conteneur rapide et
# fiable. Le port imposé par Render via $PORT est lu par l'application
# elle-même (voir le bloc __main__ de app/main.py), avec 8000 par
# défaut en local.
CMD ["python", "-m", "app.main"]
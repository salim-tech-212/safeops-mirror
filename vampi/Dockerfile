# Stage 1 : installation des dépendances
FROM python:3.15-slim AS builder

WORKDIR /build

COPY requirements.txt .

RUN pip install --no-cache-dir --prefix=/install -r requirements.txt


# Stage 2 : image finale
FROM python:3.15-slim AS runtime

# Variables Python et sécurité
# NB: `vulnerable` et `tokentimetolive` sont des flags de configuration VAmPI,
# pas des secrets — d'où l'ignore DL3064.
# hadolint ignore=DL3064
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    FLASK_DEBUG=0 \
    vulnerable=1 \
    tokentimetolive=60

WORKDIR /app

# Création d'un utilisateur non-root
RUN groupadd --system --gid 10001 app \
    && useradd --system --uid 10001 --gid app app \
    && mkdir -p /app/database \
    && chown app:app /app/database

# Récupération des dépendances installées dans le builder
COPY --from=builder /install /usr/local

# Copie des fichiers de l'application
COPY . .

# Permissions : application en lecture, base SQLite accessible en écriture
RUN chown -R root:root /app \
    && chown app:app /app/database

USER 10001:10001

EXPOSE 5000

# Vérification de disponibilité de l'API
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:5000/', timeout=3)"]

CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "2", "wsgi:application"]

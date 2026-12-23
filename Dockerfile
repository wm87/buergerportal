# syntax=docker/dockerfile:1

# ── Frontend ─────────────────────────────────────────────────────────────────
FROM node:26.15.1-alpine AS frontend-basis
WORKDIR /app
COPY package.json package-lock.json ./
RUN --mount=type=cache,target=/root/.npm npm ci --no-audit --no-fund
COPY tsconfig.json ./
COPY frontend ./frontend

# Dev-Server; der Quelltext wird zur Laufzeit eingebunden.
FROM frontend-basis AS frontend-dev
RUN chown node:node node_modules
USER node
CMD ["npm", "run", "dev"]

FROM frontend-basis AS frontend-build
RUN npm run build

# ── Python ───────────────────────────────────────────────────────────────────
FROM python:3.15.3-slim AS python-basis
ENV PATH="/opt/venv/bin:$PATH" \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1
WORKDIR /app

FROM python-basis AS abhaengigkeiten
COPY --from=ghcr.io/astral-sh/uv:0.14.0 /uv /usr/local/bin/uv
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PROJECT_ENVIRONMENT=/opt/venv \
    UV_PYTHON_DOWNLOADS=never
COPY pyproject.toml uv.lock ./
RUN --mount=type=cache,target=/root/.cache/uv uv sync --frozen --no-dev

# Entwicklung und Tests; der Quelltext wird zur Laufzeit eingebunden.
FROM abhaengigkeiten AS development
RUN --mount=type=cache,target=/root/.cache/uv uv sync --frozen
ENV DJANGO_SETTINGS_MODULE=config.settings.development
CMD ["python", "manage.py", "runserver", "0.0.0.0:8000"]

# ── Produktion ───────────────────────────────────────────────────────────────
FROM python-basis AS production
ENV DJANGO_SETTINGS_MODULE=config.settings.production
RUN useradd --system --uid 10001 --no-create-home --shell /usr/sbin/nologin app \
    && install -d -o app -g app /app/media
COPY --from=abhaengigkeiten /opt/venv /opt/venv
COPY manage.py gunicorn.conf.py ./
COPY config ./config
COPY core ./core
COPY accounts ./accounts
COPY portal ./portal
COPY templates ./templates
COPY static ./static
COPY --from=frontend-build /app/static/dist ./static/dist
# Platzhalter: collectstatic lädt die Einstellungen, verwendet diese Werte aber nicht.
RUN SECRET_KEY="$(head -c 64 /dev/urandom | base64 -w0)" ALLOWED_HOSTS=build DB_PASSWORD=build \
    MAIL_HOST=build MAIL_ABSENDER=build \
    python manage.py collectstatic --noinput
USER app
EXPOSE 8000
HEALTHCHECK --interval=15s --timeout=5s --start-period=20s --retries=5 \
    CMD ["python", "-c", "import urllib.request as u; u.urlopen('http://127.0.0.1:8000/health/ready', timeout=4)"]
CMD ["gunicorn", "config.wsgi:application"]

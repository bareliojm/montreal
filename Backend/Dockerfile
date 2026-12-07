FROM node:22-bookworm-slim AS frontend
WORKDIR /build
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/public/ ./public/
COPY frontend/src/ ./src/
RUN npm run build

FROM python:3.12-slim-bookworm
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY requirements-production.txt requirements-excel.txt requirements-reportes.txt ./
RUN apt-get update \
    && apt-get install -y --no-install-recommends gcc pkg-config libmariadb-dev libmariadb-dev-compat \
    && pip install --no-cache-dir -r requirements-production.txt \
    && rm -rf /var/lib/apt/lists/*
COPY manage.py ./
COPY Backend/ ./Backend/
COPY bibliotecaapp/ ./bibliotecaapp/
COPY --from=frontend /build/build ./frontend/build/
RUN python manage.py collectstatic --noinput
ENV DJANGO_SETTINGS_MODULE=Backend.settings_production
CMD ["sh", "-c", "exec gunicorn --bind 0.0.0.0:${PORT:-8000} --access-logfile - --workers 2 --threads 2 Backend.wsgi:application"]

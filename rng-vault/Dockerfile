ARG FLAG=FLAG{53eded_v4ult_k3y5_4r3_n0t_53cr375}
ARG STARTED_AT_GMT="2026-04-12 18:30:00 GMT"
ARG ADMIN_PASSWORD="mV7qL2nX9sF4wK8pR1dH6cT3yB5uJ0aN"

FROM python:3.12-slim AS generated-state

ARG FLAG
ARG STARTED_AT_GMT
ARG ADMIN_PASSWORD

WORKDIR /build

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV FLAG=${FLAG}
ENV STARTED_AT_GMT=${STARTED_AT_GMT}
ENV ADMIN_PASSWORD=${ADMIN_PASSWORD}
ENV SOURCE_ARCHIVE_NAME=src.zip
ENV DB_PATH=/build/generated/data/vault.db
ENV SECRET_KEY_PATH=/build/generated/data/.build-vault-key

COPY src/requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt

COPY src /build/src
COPY build_release.py /build/build_release.py

RUN python /build/build_release.py \
    && python /build/src/cli.py seed-demo-state

FROM python:3.12-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV DB_PATH=/app/data/vault.db
ENV SOURCE_ARCHIVE_NAME=src.zip
ENV SECRET_KEY_PATH=/app/data/.vault-key

COPY src/requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt \
    && apt-get update \
    && apt-get install -y --no-install-recommends nginx \
    && rm -rf /var/lib/apt/lists/* \
    && adduser --system --group appuser \
    && mkdir -p /app/data /app/public /app/nginx

COPY src /app/src
COPY nginx.conf /app/nginx/nginx.conf
COPY --from=generated-state /build/generated/data/vault.db /app/data/vault.db
COPY --from=generated-state /build/generated/data/.build-vault-key /app/data/.vault-key
COPY --from=generated-state /build/generated/public/src.zip /app/public/src.zip

RUN chmod 755 /app/src/static \
    && chmod 644 /app/src/static/robots.txt \
    && chown -R appuser:appuser /app

WORKDIR /app/src

EXPOSE 80

CMD ["python", "/app/src/cli.py", "serve"]
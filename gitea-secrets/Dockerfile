FROM alpine:3.21 AS repo-backup-builder

RUN apk add --no-cache git zip && rm -rf /var/cache/apk/*

COPY build-repo-backup.sh /usr/local/bin/build-repo-backup.sh
COPY repo/ /src/repo/
COPY flag.txt /src/flag.txt

RUN chmod +x /usr/local/bin/build-repo-backup.sh \
    && /usr/local/bin/build-repo-backup.sh

FROM gitea/gitea:1.26.0

USER root

RUN apk add --no-cache curl && rm -rf /var/cache/apk/*

COPY entrypoint.sh /custom-entrypoint.sh
COPY seed-repo.sh /opt/setup/seed-repo.sh
COPY repo/ /opt/setup/repo/
COPY --from=repo-backup-builder /out/repo-backup.zip /opt/setup/repo-backup.zip
COPY flag.txt /opt/setup/flag.txt

RUN chmod +x /custom-entrypoint.sh /opt/setup/seed-repo.sh \
    && mkdir -p /data \
    && chown -R git:git /data /opt/setup

ENV GITEA__database__DB_TYPE=sqlite3 \
    GITEA__database__PATH=/data/gitea/gitea.db \
    GITEA__git__GC_ENABLED=false \
    GITEA__git__GC_INTERVAL=0h \
    GITEA__indexer__ISSUE_INDEXER_TYPE=db \
    GITEA__indexer__REPO_INDEXER_ENABLED=false \
    GITEA__security__INSTALL_LOCK=true \
    GITEA__server__START_SSH_SERVER=false \
    GITEA__server__DISABLE_SSH=true \
    GITEA__service__DISABLE_REGISTRATION=true

EXPOSE 3000

ENTRYPOINT ["/custom-entrypoint.sh"]
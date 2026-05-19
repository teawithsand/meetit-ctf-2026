#!/bin/sh
set -eu

log() {
    printf '[gitea-secrets entrypoint] %s\n' "$*" >&2
}

repo_api_url() {
    printf 'http://127.0.0.1:3000/api/v1/repos/%s/%s' "$ADMIN_USER" "$REPO_NAME"
}

cleanup_incomplete_repo_state() {
    repo_api_status="$(curl -sS -o /tmp/gitea-delete-repo.json -w '%{http_code}' \
        -u "${ADMIN_USER}:${ADMIN_PASSWORD}" \
        -X DELETE \
        "$(repo_api_url)" || true)"

    case "$repo_api_status" in
        204)
            log "deleted existing repository $REPO_NAME via API"
            ;;
        404)
            log "repository $REPO_NAME was not present in the API state"
            ;;
        000)
            log "repository deletion request did not reach the API; continuing with filesystem cleanup"
            ;;
        *)
            log "repository deletion failed with status $repo_api_status"
            cat /tmp/gitea-delete-repo.json >&2
            exit 1
            ;;
    esac

    if [ -d "$REPO_PATH" ]; then
        log "removing stale repository path $REPO_PATH"
        rm -rf "$REPO_PATH"
    fi
}

ADMIN_USER=maintainer
ADMIN_EMAIL=maintainer@tinyblog.local
ADMIN_PASSWORD=Vq3mL8sT2wN7kR4yP9cD6hF1jX5bZ0uA
REPO_NAME=tiny-blog
REPO_DESCRIPTION="Tiny Blog source repository"
REPO_PATH=/data/git/repositories/${ADMIN_USER}/${REPO_NAME}.git
REPO_API_URL=http://127.0.0.1:3000/api/v1/user/repos
REPO_HTTP_URL=http://127.0.0.1:3000/${ADMIN_USER}/${REPO_NAME}.git
REPO_PUSH_URL=http://${ADMIN_USER}:${ADMIN_PASSWORD}@127.0.0.1:3000/${ADMIN_USER}/${REPO_NAME}.git
SETUP_DIR=/opt/setup
SEED_FLAG_PATH=${SETUP_DIR}/flag.txt
SEED_REPO_DIR=${SETUP_DIR}/repo
SEED_SCRIPT_PATH=${SETUP_DIR}/seed-repo.sh
SETUP_MARKER=/data/.gitea-secrets-seeded
SETUP_VERSION_FILE=/data/.gitea-secrets-seed-version
SETUP_VERSION=3
CONFIG_PATH=/data/gitea/conf/app.ini
BRANCH_NAME=main
SHOULD_SEED=false
SHOULD_RESET_REPO=false

log "starting container setup"

mkdir -p /data
chown -R git:git /data "$SETUP_DIR"

if [ -f "$SETUP_MARKER" ]; then
    current_setup_version=""
    if [ -f "$SETUP_VERSION_FILE" ]; then
        current_setup_version="$(cat "$SETUP_VERSION_FILE")"
    fi
    if [ "$current_setup_version" = "$SETUP_VERSION" ]; then
        log "seeding marker and matching setup version found; preserving existing data"
    else
        SHOULD_SEED=true
        SHOULD_RESET_REPO=true
        log "setup version mismatch (found '${current_setup_version:-missing}', need '$SETUP_VERSION'); scheduling repository reseed"
    fi
elif find /data -mindepth 1 -print -quit | grep -q .; then
    SHOULD_SEED=true
    SHOULD_RESET_REPO=true
    log "data directory is populated without a seeding marker; scheduling repository repair"
else
    SHOULD_SEED=true
    log "data directory is empty; automatic seeding enabled"
fi

/usr/bin/entrypoint "$@" &
GITEA_PID=$!
log "gitea entrypoint started with pid $GITEA_PID"

cleanup() {
    log "received shutdown signal; stopping gitea pid $GITEA_PID"
    if kill -0 "$GITEA_PID" >/dev/null 2>&1; then
        kill "$GITEA_PID" >/dev/null 2>&1 || true
    fi
}

trap cleanup INT TERM

log "waiting for gitea HTTP endpoint"
until curl -fsS http://127.0.0.1:3000/ >/dev/null; do
    sleep 2
done
log "gitea HTTP endpoint is reachable"

if [ "$SHOULD_SEED" = true ]; then
    log "starting repository seeding"
    if ! su-exec git gitea admin user list --config "$CONFIG_PATH" | grep -Eq "(^|[[:space:]])${ADMIN_USER}([[:space:]]|$)"; then
        log "creating admin user $ADMIN_USER"
        su-exec git gitea admin user create \
            --username "$ADMIN_USER" \
            --password "$ADMIN_PASSWORD" \
            --email "$ADMIN_EMAIL" \
            --admin \
            --must-change-password=false \
            --config "$CONFIG_PATH"
    else
        log "admin user $ADMIN_USER already exists"
    fi

    if [ "$SHOULD_RESET_REPO" = true ]; then
        log "ensuring repository state is clean before seeding"
        cleanup_incomplete_repo_state
    fi

    if [ ! -d "$REPO_PATH" ]; then
        log "creating repository $REPO_NAME via API"
        repo_status="$(curl -sS -o /tmp/gitea-create-repo.json -w '%{http_code}' \
            -u "${ADMIN_USER}:${ADMIN_PASSWORD}" \
            -H 'Content-Type: application/json' \
            -d "{\"name\":\"${REPO_NAME}\",\"description\":\"${REPO_DESCRIPTION}\",\"private\":false,\"default_branch\":\"${BRANCH_NAME}\"}" \
            "$REPO_API_URL")"
        if [ "$repo_status" != "201" ]; then
            log "repository creation failed with status $repo_status"
            cat /tmp/gitea-create-repo.json >&2
            exit 1
        fi
        log "repository $REPO_NAME created"
    else
        log "repository path $REPO_PATH already exists"
    fi

    log "configuring repository maintenance settings"
    su-exec git git -C "$REPO_PATH" config --local gc.auto 0
    su-exec git git -C "$REPO_PATH" config --local gc.pruneExpire never

    export ADMIN_EMAIL BRANCH_NAME REPO_PUSH_URL SEED_FLAG_PATH SEED_REPO_DIR
    log "running seed repository script"
    su-exec git "$SEED_SCRIPT_PATH"
    log "seed repository script completed"

    touch "$SETUP_MARKER"
    chown git:git "$SETUP_MARKER"
    printf '%s\n' "$SETUP_VERSION" > "$SETUP_VERSION_FILE"
    chown git:git "$SETUP_VERSION_FILE"
    log "repository seeding complete; setup assets retained for restart safety"
else
    log "skipping seeding; should_seed=$SHOULD_SEED marker_present=$( [ -f "$SETUP_MARKER" ] && printf true || printf false )"
fi

log "waiting for gitea process $GITEA_PID"
wait "$GITEA_PID"

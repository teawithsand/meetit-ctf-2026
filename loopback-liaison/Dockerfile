FROM golang:1.24-bookworm AS build

WORKDIR /src/box1
COPY src/box1/ ./
RUN CGO_ENABLED=0 GOOS=linux go build -trimpath -ldflags='-s -w' -o /out/loopback-liaison ./

FROM debian:bookworm-slim

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        apache2 \
        ca-certificates \
        curl \
        libapache2-mod-php \
        openssh-client \
        openssh-server \
        php \
    && rm -rf /var/lib/apt/lists/*

RUN mkdir -p /app/bin /app/keys /app/scripts /app/src /data/public /run/sshd /var/www/box2/storage \
    && useradd --create-home --shell /bin/bash ops \
    && passwd -d ops

COPY --from=build /out/loopback-liaison /app/bin/loopback-liaison
COPY src/box1 /app/src/box1
COPY src/box2 /var/www/box2
COPY scripts/start-box1.sh /app/scripts/start-box1.sh
COPY scripts/start-box2.sh /app/scripts/start-box2.sh

RUN chmod 755 /app/bin/loopback-liaison /app/scripts/start-box1.sh /app/scripts/start-box2.sh \
    && cp /app/src/box1/maint_id /app/keys/maint_id \
    && cp /app/src/box1/maint_id.pub /app/keys/maint_id.pub \
    && chmod 600 /app/keys/maint_id \
    && chmod 644 /app/keys/maint_id.pub \
    && mkdir -p /home/ops/.ssh \
    && cp /app/keys/maint_id.pub /home/ops/.ssh/authorized_keys \
    && chmod 700 /home/ops/.ssh \
    && chmod 600 /home/ops/.ssh/authorized_keys \
    && chown -R ops:ops /home/ops/.ssh \
    && printf '#!/bin/sh\nprintf "remote maintenance complete for %s\\n" "$1"\n' > /usr/local/bin/loopback-check \
    && chmod 755 /usr/local/bin/loopback-check \
    && printf '%s\n' \
         'Port 22' \
         'Protocol 2' \
         'PasswordAuthentication no' \
         'KbdInteractiveAuthentication no' \
         'ChallengeResponseAuthentication no' \
         'UsePAM no' \
         'PermitRootLogin no' \
         'PubkeyAuthentication yes' \
         'AllowUsers ops' \
         'PidFile /run/sshd.pid' \
         > /etc/ssh/sshd_config.d/loopback-liaison.conf \
    && sed -ri 's#DocumentRoot /var/www/html#DocumentRoot /var/www/box2#' /etc/apache2/sites-available/000-default.conf \
    && printf 'ServerName box2\n' > /etc/apache2/conf-available/servername.conf \
    && a2enconf servername >/dev/null \
    && chown -R www-data:www-data /var/www/box2/storage

EXPOSE 80 22

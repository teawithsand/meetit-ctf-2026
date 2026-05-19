FROM php:8.2-apache AS generated-state

WORKDIR /workspace

RUN apt-get update && apt-get install -y \
    sqlite3 \
    git \
    && rm -rf /var/lib/apt/lists/*

COPY src/ /workspace/src/
COPY init-generated-db.sh /usr/local/bin/init-generated-db.sh
COPY init-generated-repo.sh /usr/local/bin/init-generated-repo.sh

RUN sh /usr/local/bin/init-generated-db.sh \
    && sh /usr/local/bin/init-generated-repo.sh

FROM php:8.2-apache

WORKDIR /var/www/html

RUN apt-get update && apt-get install -y \
    libsqlite3-dev \
    && docker-php-ext-install pdo pdo_sqlite \
    && rm -rf /var/lib/apt/lists/*

COPY src/ /var/www/html/
COPY --from=generated-state /workspace/generated/.git /var/www/html/.git
COPY --from=generated-state /workspace/generated/data/cats.db /var/www/html/data/cats.db

RUN set -eux; \
    chown -R www-data:www-data /var/www/html; \
    chmod -R 755 /var/www/html; \
    chmod 664 /var/www/html/data/cats.db

EXPOSE 80

CMD ["apache2-foreground"]
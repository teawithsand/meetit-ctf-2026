FROM php:8.2-apache

COPY src/ /var/www/html/
RUN chmod 644 /var/www/html/index.php /var/www/html/bootstrap.php
WORKDIR /srv/harbor-runtime

COPY pages/ /pages-data
RUN find /pages-data -type d -exec chmod 755 {} \; \
	&& find /pages-data -type f -exec chmod 644 {} \;

RUN mkdir -p /secret/data/info/some/here
COPY flag.txt /secret/data/info/some/here/flag.txt
RUN chmod 644 /secret/data/info/some/here/flag.txt

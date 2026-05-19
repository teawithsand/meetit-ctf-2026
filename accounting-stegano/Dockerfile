FROM python:3.12-alpine AS build

WORKDIR /build

COPY res/ /build/res/
COPY build_accounting_flagged.py /build/build_accounting_flagged.py

RUN python /build/build_accounting_flagged.py

FROM busybox:1.36

WORKDIR /srv/www

COPY --from=build /build/accounting_flagged.xlsx ./
COPY index.html ./
COPY theme.css ./

EXPOSE 80

CMD ["httpd", "-f", "-p", "80", "-h", "/srv/www"]
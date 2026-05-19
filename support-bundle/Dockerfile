FROM python:3.12-alpine AS build

WORKDIR /build

COPY build_support_bundle.py /build/build_support_bundle.py

ARG FLAG
ENV FLAG=${FLAG}

RUN python /build/build_support_bundle.py

FROM busybox:1.36

WORKDIR /srv/www

COPY --from=build /build/support-bundle-2026.4.zip ./
COPY index.html ./
COPY theme.css ./

EXPOSE 80

CMD ["httpd", "-f", "-p", "80", "-h", "/srv/www"]
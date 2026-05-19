FROM golang:1.24-bookworm AS build

WORKDIR /src
COPY src/go.mod ./go.mod
COPY src/*.go ./
RUN CGO_ENABLED=0 GOOS=linux go build -trimpath -ldflags='-s -w' -o /out/phishingsensei ./

FROM debian:bookworm-slim

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        ca-certificates \
        chromium \
        fonts-dejavu-core \
        fonts-liberation \
        imagemagick \
        nginx \
    && rm -rf /var/lib/apt/lists/*

COPY src /app
COPY organizer/rendered.png /app/artifacts/target.png
COPY --from=build /out/phishingsensei /app/phishingsensei

RUN touch /app/artifacts/verifier-image.tar.gz \
    && rm -f /etc/nginx/sites-enabled/default /etc/nginx/conf.d/default.conf \
    && cp /app/nginx/default.conf /etc/nginx/conf.d/default.conf \
    && chmod 755 /app/entrypoint.sh /app/phishingsensei /app/render-compare.sh /app/render-html.sh

EXPOSE 80

ENTRYPOINT ["/app/entrypoint.sh"]
CMD ["serve"]
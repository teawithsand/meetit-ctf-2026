FROM golang:1.24-alpine3.21 AS backend-build

WORKDIR /build

COPY src/server/go.mod ./
COPY src/server/*.go ./
COPY src/server/templates ./templates

RUN mkdir -p /out \
    && go build -trimpath -ldflags='-s -w' -o /out/operations-backend .

FROM python:3.12-alpine AS release-build

WORKDIR /build

COPY build_release.py /build/build_release.py
COPY src/server /build/src/server
COPY public /build/public
COPY release /build/release

RUN python /build/build_release.py

FROM alpine:3.21

WORKDIR /app

RUN apk add --no-cache nginx \
    && mkdir -p /run/nginx /app/public

COPY --from=backend-build /out/operations-backend /app/operations-backend
COPY nginx.conf /app/nginx.conf
COPY public /app/public
COPY --from=release-build /build/generated/public/src.zip /app/public/src.zip

EXPOSE 80 8080

CMD ["/app/operations-backend"]

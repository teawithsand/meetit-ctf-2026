FROM node:18-bookworm AS js-build

WORKDIR /build

COPY package.json ./package.json
COPY webpack.config.js ./webpack.config.js
COPY src/client ./src/client

RUN npm install \
	&& npm run build:js

FROM golang:1.24-bookworm AS build

WORKDIR /build

COPY src/server/go.mod ./go.mod
COPY src/server/*.go ./
COPY src/server/static ./static
COPY src/server/templates ./templates
COPY --from=js-build /build/src/server/static/loophash.js ./static/loophash.js

RUN CGO_ENABLED=0 GOOS=linux go build -trimpath -ldflags='-s -w' -o /out/js-actual-hash ./

FROM debian:bookworm-slim

WORKDIR /app

COPY --from=build /out/js-actual-hash /app/js-actual-hash

ARG FLAG
ARG TARGET_DIGEST_HEX
ENV FLAG=${FLAG}
ENV TARGET_DIGEST_HEX=${TARGET_DIGEST_HEX}

EXPOSE 80

CMD ["/app/js-actual-hash"]
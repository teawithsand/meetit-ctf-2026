FROM golang:1.24-bookworm AS build

WORKDIR /build

COPY src/server/go.mod ./
COPY src/server/*.go ./

RUN mkdir -p /out \
    && go build -trimpath -ldflags='-s -w' -o /out/galois-reuse .

FROM debian:bookworm-slim

WORKDIR /app

COPY --from=build /out/galois-reuse /app/galois-reuse
COPY src/server/main.go /app/server.go
COPY templates /app/templates

ARG KEY_HEX
ARG FLAG
ENV KEY_HEX=${KEY_HEX}
ENV FLAG=${FLAG}

EXPOSE 80

CMD ["/app/galois-reuse"]
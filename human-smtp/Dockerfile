FROM golang:1.24-alpine3.21 AS build

RUN apk add --no-cache ca-certificates build-base

WORKDIR /build

COPY src/go.mod ./go.mod
COPY src/main.go ./main.go
COPY src/web ./web

RUN go mod tidy
RUN go build -trimpath -ldflags='-s -w' -o /out/human-smtpd .

FROM alpine:3.21

RUN apk add --no-cache ca-certificates

WORKDIR /app

COPY --from=build /out/human-smtpd /app/human-smtpd
COPY certs/server.crt /app/server.crt
COPY certs/server.key /app/server.key
COPY certs/ca.crt /app/ca.crt

ARG FLAG
ENV FLAG=${FLAG}

EXPOSE 80 2525

CMD ["/app/human-smtpd"]

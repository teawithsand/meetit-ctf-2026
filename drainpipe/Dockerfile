FROM python:3.12-alpine3.21 AS log-build

WORKDIR /build

COPY src/generator/generate_logs.py /build/generate_logs.py

ARG FLAG

RUN python3 /build/generate_logs.py --flag "$FLAG" --output /out/stream.log

FROM golang:1.24-alpine3.21 AS build

WORKDIR /build

COPY src/server/go.mod ./
COPY src/server/*.go ./

RUN go build -trimpath -ldflags='-s -w' -o /out/drainpipe .

FROM alpine:3.21

WORKDIR /app

COPY --from=build /out/drainpipe /app/drainpipe
COPY --from=log-build /out/stream.log /app/stream.log

ARG FLAG
ENV FLAG=${FLAG}
ENV RATE_LIMIT_BYTES_PER_SEC=51200

EXPOSE 5555

CMD ["/app/drainpipe"]
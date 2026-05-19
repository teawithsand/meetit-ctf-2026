FROM rust:1.87-alpine3.21 AS client-build

RUN apk add --no-cache musl-dev build-base
RUN rustup target add x86_64-unknown-linux-musl

WORKDIR /build/client

COPY src/client/Cargo.toml ./
COPY src/client/build.rs ./
COPY src/client/src ./src
COPY certs ./certs

RUN cargo build --release --target x86_64-unknown-linux-musl
RUN file target/x86_64-unknown-linux-musl/release/dbclient | grep -E 'statically linked|static-pie linked'

FROM golang:1.24-alpine3.21 AS server-build

RUN apk add --no-cache build-base

WORKDIR /build/server

COPY src/server/go.mod ./
COPY src/server/main.go ./
RUN go mod tidy

RUN go build -trimpath -ldflags='-s -w' -o /out/dbclientd .

FROM python:3.12-alpine3.21 AS db-build

WORKDIR /build

ARG FLAG

RUN mkdir -p /out \
	&& FLAG="$FLAG" python -c "import os, sqlite3; flag=os.environ.get('FLAG', 'missing'); db=sqlite3.connect('/out/db.sqlite'); db.execute('create table if not exists invoices(id integer primary key autoincrement, user text not null, title text not null, body text not null)'); items=[('guest', 'April', '$240 due 2026-04-30'), ('guest', 'May', '$310 due 2026-05-31'), ('admin', 'Archive', flag)]; [db.execute(\"insert into invoices(user, title, body) select ?, ?, ? where not exists(select 1 from invoices where user = ? and title = ?)\", (user, title, body, user, title)) for user, title, body in items]; db.commit(); db.close()"

FROM alpine:3.21

WORKDIR /app

COPY --from=server-build /out/dbclientd /app/dbclientd
COPY --from=client-build /build/client/target/x86_64-unknown-linux-musl/release/dbclient /app/dbclient
COPY --from=db-build /out/db.sqlite /app/db.sqlite
COPY certs/server.crt /app/server.crt
COPY certs/server.key /app/server.key
COPY certs/ca.crt /app/ca.crt

ARG FLAG
ENV FLAG=${FLAG}

EXPOSE 8443 80

CMD ["/app/dbclientd"]
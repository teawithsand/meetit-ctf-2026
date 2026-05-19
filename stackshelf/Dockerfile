FROM debian:bookworm-slim AS challenge-build

RUN apt-get update \
    && apt-get install -y --no-install-recommends build-essential file \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /build

COPY src/challenge/library.c /build/library.c

RUN mkdir -p /out \
    && gcc -O2 -g0 -fno-stack-protector -U_FORTIFY_SOURCE -D_FORTIFY_SOURCE=0 -fcf-protection=none -no-pie -Wl,-z,norelro -o /out/stackshelf /build/library.c \
    && strip --strip-unneeded /out/stackshelf \
    && file /out/stackshelf | tee /tmp/stackshelf.file \
    && grep -E 'dynamically linked' /tmp/stackshelf.file

FROM golang:1.24-bookworm AS server-build

WORKDIR /build

COPY src/server/go.mod ./
COPY src/server/*.go ./

RUN mkdir -p /out \
    && go build -trimpath -ldflags='-s -w' -o /out/stackshelfd .

FROM debian:bookworm-slim

WORKDIR /app

COPY --from=challenge-build /out/stackshelf /app/stackshelf
COPY --from=server-build /out/stackshelfd /app/stackshelfd
COPY index.html /app/index.html

ARG FLAG

RUN printf '%s\n' "$FLAG" > /flag \
    && chown root:root /flag \
    && chmod 0444 /flag

EXPOSE 5556 80

CMD ["/app/stackshelfd"]
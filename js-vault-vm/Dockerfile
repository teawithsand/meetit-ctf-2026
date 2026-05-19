FROM node:22-alpine AS build

WORKDIR /app

COPY src/package.json ./
RUN npm install

COPY src/ ./

ARG FLAG
ARG PASSWORD
ENV FLAG=${FLAG}
ENV PASSWORD=${PASSWORD}

RUN npm run build

FROM busybox:1.36

WORKDIR /srv/www

COPY --from=build /app/dist/ ./

EXPOSE 80

CMD ["httpd", "-f", "-p", "80", "-h", "/srv/www"]

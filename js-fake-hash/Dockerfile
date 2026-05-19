FROM node:18-alpine

WORKDIR /app

COPY src/package.json ./
RUN npm install --omit=dev

COPY src/ ./

ARG FLAG
ARG INPUTS
ENV FLAG=${FLAG}
ENV INPUTS=${INPUTS}

EXPOSE 80

CMD ["npm", "start"]

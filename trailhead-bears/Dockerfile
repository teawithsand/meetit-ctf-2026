FROM node:25.9.0-alpine3.23

WORKDIR /app

COPY src/package.json ./
RUN npm install --omit=dev

COPY src/ ./

ARG FLAG
RUN mkdir -p /app/bootstrap \
 && FLAG_VALUE="$FLAG" node -e "const fs = require('fs'); const template = fs.readFileSync('/app/bootstrap/gallery.sql.template', 'utf8'); fs.writeFileSync('/app/bootstrap/gallery.sql', template.replace(/__FLAG__/g, process.env.FLAG_VALUE));" \
 && rm /app/bootstrap/gallery.sql.template

EXPOSE 80

CMD ["npm", "start"]
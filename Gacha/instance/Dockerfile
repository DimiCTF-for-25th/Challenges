FROM node:20-bullseye-slim

WORKDIR /app

COPY deploy/package.json ./

RUN npm install

COPY deploy/server.js ./

EXPOSE 3000

CMD ["node", "server.js"]

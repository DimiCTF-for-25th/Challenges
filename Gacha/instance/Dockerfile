FROM node:20-bullseye-slim

WORKDIR /app

COPY src/package*.json ./
RUN npm ci --omit=dev || npm install --omit=dev

COPY src/server.js ./server.js
COPY src/flag.txt ./flag.txt

RUN chown -R node:node /app
USER node

EXPOSE 31337
CMD ["node", "server.js"]

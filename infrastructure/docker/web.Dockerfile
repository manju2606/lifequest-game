# LifeQuest web app: static build served by nginx, which proxies /api to the game API.
FROM node:24-alpine AS build
WORKDIR /app
COPY apps/game-web/package.json apps/game-web/package-lock.json ./
RUN npm ci
COPY apps/game-web/ ./
RUN npm run build

FROM nginx:1.27-alpine
COPY infrastructure/docker/nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist /usr/share/nginx/html
EXPOSE 80

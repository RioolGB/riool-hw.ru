# ==========================================================================
# Образ сайта для Coolify: основная статика + API формы.
#
#   docker build -t riool-hw .
#   docker run -d -p 8080:80 -p 3000:3000 --env-file backend/.env riool-hw
#
# Coolify/Traefik проксирует трафик на порт 80 контейнера.
# Внутри: nginx (80) + API формы (3000).
# ==========================================================================

# ---------- Stage 1: зависимости бэкенда формы ----------
FROM node:22-alpine AS deps

WORKDIR /app
COPY backend/package*.json ./
RUN npm ci --omit=dev --no-audit --no-fund


# ---------- Stage 2: runtime ----------
FROM node:22-alpine AS runtime

# nginx — раздача статики и проксирование /api на node внутри контейнера
# tini — корректная обработка сигналов от Docker
RUN apk add --no-cache nginx tini curl

# --- Файлы бэкенда формы ---
WORKDIR /app
COPY --from=deps /app/node_modules ./node_modules
COPY backend/package.json ./package.json
COPY backend/server.js ./server.js
COPY backend/jellyfin.js ./jellyfin.js

# --- Статика лендинга ---
COPY index.html index.en.html portfolio.html portfolio.en.html useful.html useful.en.html site.webmanifest site.en.webmanifest sitemap.xml robots.txt /var/www/html/
COPY css /var/www/html/css
COPY js /var/www/html/js
COPY images /var/www/html/images
COPY projects /var/www/html/projects
COPY tools /var/www/html/tools

# --- Конфигурация nginx для контейнера ---
# Заменяем основной nginx.conf целиком: /etc/nginx/http.d/ подключается
# внутри блока http, где директивы user/events/worker_processes запрещены
COPY deploy/nginx-container.conf /etc/nginx/nginx.conf
COPY deploy/jellyfin.inc.template /etc/nginx/jellyfin.inc.template
COPY deploy/entrypoint.sh /usr/local/bin/entrypoint.sh
RUN chmod +x /usr/local/bin/entrypoint.sh \
 && mkdir -p /var/lib/nginx/tmp /etc/nginx/conf.d \
 && chown -R nginx:nginx /var/lib/nginx

ENV NODE_ENV=production \
    PORT=3000

EXPOSE 80

# nginx слушает 80 (жёстко зашито в deploy/nginx-container.conf: переменные
# окружения в конфиг nginx не подставляются). Traefik проксирует на этот порт.
HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
  CMD curl -fsS "http://127.0.0.1:80/healthz" || exit 1

ENTRYPOINT ["/sbin/tini", "--", "/usr/local/bin/entrypoint.sh"]


# Stage 1: build the Angular production bundle
FROM node:22-alpine AS builder
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
RUN npm run build

# Stage 2: nginx serves the bundle and proxies /api to the PHP backend
FROM nginx:1.27-alpine
ENV BACKEND_URL=http://backend-php
COPY nginx.conf.template /etc/nginx/templates/default.conf.template
COPY --from=builder /app/dist/airline-satisfaction/browser /usr/share/nginx/html
EXPOSE 80
HEALTHCHECK --interval=15s --timeout=3s --retries=5 CMD wget -qO- http://127.0.0.1/ >/dev/null || exit 1

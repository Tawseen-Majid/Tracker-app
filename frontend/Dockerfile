# TODO(Docker stage): stub. Plan: multi-stage. node:20 builds with `npm ci && npm run build`,
# then nginx serves dist/ and proxies /api to the backend. Keep GET /healthz working.
# syntax=docker/dockerfile:1
# Stage 1: build the static site.
FROM node:22.12.0-alpine3.21 AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
RUN npm run build

# Stage 2: nginx (already runs as a non-root user on port 8080) serves dist/ and proxies /api.
FROM nginxinc/nginx-unprivileged:1.27.3-alpine
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist /usr/share/nginx/html
EXPOSE 8080
HEALTHCHECK --interval=15s --timeout=5s --start-period=10s --retries=3 \
    CMD ["wget", "-q", "-O", "/dev/null", "http://127.0.0.1:8080/healthz"]
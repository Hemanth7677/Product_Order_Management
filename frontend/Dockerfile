# Stage 1: Build static React/Vite assets in the Node image.
FROM node:22-alpine AS build
WORKDIR /app
COPY package*.json ./
# This repository currently has no package-lock.json. Prefer npm ci automatically
# if a lockfile is committed later; otherwise install from package.json.
RUN if [ -f package-lock.json ]; then npm ci --no-audit --no-fund; \
    else npm install --no-audit --no-fund; fi
COPY index.html vite.config.js ./
COPY src ./src
RUN npm run build

# Stage 2: Only Nginx and the compiled frontend are shipped in the final image.
FROM nginx:1.27-alpine
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist /usr/share/nginx/html
EXPOSE 80
HEALTHCHECK --interval=30s --timeout=3s --start-period=10s \
  CMD wget -q -O /dev/null http://127.0.0.1/ || exit 1

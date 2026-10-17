FROM node:22.23.3-bookworm-slim AS build
WORKDIR /app/apps/web
COPY apps/web/package.json apps/web/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY apps/web ./
RUN npm run check

# The same browser/OS image is used for visual baselines and CI comparisons.
FROM mcr.microsoft.com/playwright:v1.64.1-noble AS browser-tests
WORKDIR /app/apps/web
COPY --from=build /app/apps/web ./
ENV CI=true
CMD ["npm", "run", "test:browser"]

FROM nginxinc/nginx-unprivileged:1.28-alpine AS runtime
COPY apps/web/nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/apps/web/dist/client /usr/share/nginx/html
EXPOSE 8080
HEALTHCHECK --interval=15s --timeout=5s --retries=5 CMD wget -q --spider http://127.0.0.1:8080/healthz || exit 1

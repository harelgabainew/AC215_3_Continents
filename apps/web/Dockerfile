FROM node:22.23.3-bookworm-slim@sha256:c3de60bf2f9dd0ac6370e6117950ff62d6e339527e7472301c9c78a017978392 AS build
WORKDIR /app/apps/web
COPY apps/web/package.json apps/web/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY apps/web ./
COPY packages/contracts/schemas /app/packages/contracts/schemas
RUN npm run check

# The same browser/OS image is used for visual baselines and CI comparisons.
FROM mcr.microsoft.com/playwright:v1.64.1-noble@sha256:7852dc5a7d72f5fe458a597d690f6c42fbc8e9e26ddfa95f8e6ef552558d9bbf AS browser-tests
WORKDIR /app/apps/web
COPY --from=build /app/apps/web ./
ENV CI=true
CMD ["npm", "run", "test:browser"]

FROM nginxinc/nginx-unprivileged:stable-alpine@sha256:782bb89768cc87b7f95c18b95baa1af250e5d451f26794f59363540161147c01 AS runtime
# The pinned upstream image predates the CVE-2026-77214 (libexpat) and
# CVE-2026-88806 (libx11) fixes.
USER root
RUN apk add --no-cache libexpat=2.9.0-r0 libx11=1.8.14-r0
USER 101
COPY apps/web/nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/apps/web/dist/client /usr/share/nginx/html
EXPOSE 8080
HEALTHCHECK --interval=15s --timeout=5s --retries=5 CMD wget -q --spider http://127.0.0.1:8080/healthz || exit 1

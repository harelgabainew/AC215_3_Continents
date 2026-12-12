FROM node:22.23.3-bookworm-slim@sha256:c3de60bf2f9dd0ac6370e6117950ff62d6e339527e7472301c9c78a017978392 AS build
WORKDIR /app/apps/web
COPY apps/web/package.json apps/web/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY apps/web ./
COPY tests/fixtures/jev/responses.json /app/tests/fixtures/jev/responses.json
COPY tests/fixtures/ere-model-analysis.json /app/tests/fixtures/ere-model-analysis.json
COPY demo/offline/fixtures/claim.json /app/demo/offline/fixtures/claim.json
COPY packages/contracts/schemas /app/packages/contracts/schemas
COPY packages/contracts/examples/preparation_result.*.json /app/packages/contracts/examples/
COPY packages/contracts/examples/discussion_job.*.json /app/packages/contracts/examples/
# Local builds (docker compose build web, just check-web) run the whole gate.
# CI builds this image in three jobs and passes WEB_GATE=build: the
# frontend-coverage job runs contracts, format, lint, typecheck and unit tests
# once per Tests run, and the web deploy runs npm run check before it uploads.
ARG WEB_GATE=full
RUN if [ "$WEB_GATE" = full ]; then npm run check; \
    elif [ "$WEB_GATE" = build ]; then npm run build; \
    else echo "WEB_GATE must be full or build" >&2; exit 1; fi

# The same browser/OS image is used for visual baselines and CI comparisons.
FROM mcr.microsoft.com/playwright:v1.64.1-noble@sha256:7852dc5a7d72f5fe458a597d690f6c42fbc8e9e26ddfa95f8e6ef552558d9bbf AS browser-tests
WORKDIR /app/apps/web
COPY --from=build /app/apps/web ./
COPY --from=build /app/packages/contracts/examples /app/packages/contracts/examples
COPY --from=build /app/tests/fixtures /app/tests/fixtures
ENV CI=true
CMD ["npm", "run", "test:browser"]

FROM nginxinc/nginx-unprivileged:stable-alpine@sha256:f5116ed4606f3eb015dd4a8e28cb9b351476dc0ad4bc6e9f93b19cec130cdf03 AS runtime
# The current stable digest predates these security fixes. Remove the pins when
# a newer reviewed stable image includes them; retain the unprivileged runtime.
# Alpine's repository keeps only the newest build of each package, so a pin
# fails the build ("unable to select packages") once Alpine replaces it: move
# that pin to the version the repository now serves.
# nginx: 1.30.8-r1 -> r2 on 2026-12-09, -> 1.30.9-r0 on 2026-12-11 (Alpine v3.24 main).
USER root
# These unused vendor modules pin the vulnerable nginx version; this app uses
# only static serving and the built-in HTTP proxy. Keep its unprivileged config.
RUN apk del nginx-module-geoip nginx-module-image-filter nginx-module-njs nginx-module-xslt \
    && apk add --no-cache \
    brotli-libs=1.2.1-r0 \
    busybox=1.37.0-r32 \
    busybox-binsh=1.37.0-r32 \
    curl=8.23.0-r0 \
    libcurl=8.23.0-r0 \
    libexpat=2.11.0-r0 \
    libxslt=1.1.43-r4 \
    libxml2=2.13.9-r5 \
    libcrypto3=3.5.10-r0 \
    libssl3=3.5.10-r0 \
    musl=1.2.6-r3 \
    musl-utils=1.2.6-r3 \
    nginx=1.30.9-r0 \
    ssl_client=1.37.0-r32 \
    zlib=1.4-r0
USER 101
COPY apps/web/nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/apps/web/dist/client /usr/share/nginx/html
EXPOSE 8080
HEALTHCHECK --interval=15s --timeout=5s --retries=5 CMD wget -q --spider http://127.0.0.1:8080/healthz || exit 1

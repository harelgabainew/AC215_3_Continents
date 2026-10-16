FROM node:24.3.0-bookworm-slim AS build
WORKDIR /app/apps/web
COPY apps/web/package.json apps/web/package-lock.json ./
RUN npm ci
COPY apps/web ./
COPY packages/contracts/examples /app/packages/contracts/examples
COPY docs/milestones/ms2/evidence/unrate-live.json /app/docs/milestones/ms2/evidence/unrate-live.json
COPY docs/milestones/ms2/evidence/fred-1000-live.json /app/docs/milestones/ms2/evidence/fred-1000-live.json
COPY docs/milestones/ms2/evidence/calculations-model-live.json /app/docs/milestones/ms2/evidence/calculations-model-live.json
ENV VITE_ENABLE_FIXTURES=false
RUN npm test && npm run build

FROM nginx:1.28-alpine AS runtime
COPY apps/web/nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/apps/web/dist /usr/share/nginx/html
EXPOSE 80

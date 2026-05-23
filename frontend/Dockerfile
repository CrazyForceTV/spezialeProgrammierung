# Build-Stage: Nuxt-Anwendung bauen.
FROM node:20-slim AS build
WORKDIR /app
COPY package.json package-lock.json ./

RUN npm install --no-audit --no-fund
COPY . .
RUN npm run build

# Runtime-Stage: nur das fertige Output liefern, als non-root User 'node'.
FROM node:20-slim AS runtime
WORKDIR /app
COPY --from=build --chown=node:node /app/.output ./.output
USER node

ENV HOST=0.0.0.0
ENV PORT=3000
EXPOSE 3000

CMD ["node", ".output/server/index.mjs"]

# Frontend SERVER image: the bundle is BUILT here (a static site cannot hot-reload), then served.
# Build-time values (VITE_*) come in as ARGs. The server compose passes them as `${VAR}` references
# resolved from the env file given with --env-file; they are never written in the compose file.
FROM node:22-alpine AS builder
WORKDIR /app
COPY package*.json ./
RUN npm ci
COPY . .
ARG VITE_BACKEND_URL
ARG VITE_USE_MOCK_DATA
ENV VITE_BACKEND_URL=$VITE_BACKEND_URL VITE_USE_MOCK_DATA=$VITE_USE_MOCK_DATA
RUN npm run build

FROM node:22-alpine
WORKDIR /app
ENV NODE_ENV=production
RUN npm install -g serve
COPY --from=builder /app/dist ./dist
EXPOSE 3000
CMD ["serve", "-s", "dist", "-l", "3000"]

# Gateway image. The config is baked in for the server; the dev compose bind-mounts it read-only instead.
FROM nginx:alpine
COPY nginx.conf /etc/nginx/nginx.conf
COPY security-headers.conf /etc/nginx/security-headers.conf

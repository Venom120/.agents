# Frontend LOCAL image: runs the dev server so hot reload works.
# The dev compose bind-mounts ./Frontend:/app and keeps /app/node_modules in the container.
FROM node:22-alpine
WORKDIR /app
COPY package*.json ./
RUN npm ci
COPY . .
EXPOSE 3000
CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0", "--port", "3000"]

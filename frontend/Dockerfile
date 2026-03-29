FROM node:22-alpine

WORKDIR /app/frontend

ARG VITE_API_BASE_URL=http://localhost:8000
ENV VITE_API_BASE_URL=${VITE_API_BASE_URL}

COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci

COPY frontend /app/frontend

RUN npm run build

EXPOSE 4173

CMD ["npm", "run", "preview"]

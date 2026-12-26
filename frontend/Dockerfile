# NOT YET RUN: this Dockerfile has never been built. Frontend image.
FROM node:lts AS build

WORKDIR /app

COPY package.json package-lock.json ./
RUN npm ci

COPY . .

# Vite bakes these values into the bundle at build time. A key placed here is
# visible to anyone who can load the page: local use only.
ARG VITE_API_URL=http://127.0.0.1:8000/api/v1
ARG VITE_API_KEY=
ENV VITE_API_URL=$VITE_API_URL \
    VITE_API_KEY=$VITE_API_KEY

RUN npm run build

FROM nginx:alpine
COPY --from=build /app/dist /usr/share/nginx/html
EXPOSE 80

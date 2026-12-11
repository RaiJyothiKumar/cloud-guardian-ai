# Stage 1: Build the React Application
FROM node:20-alpine AS build
WORKDIR /app

ARG REACT_APP_API_BASE=""
ENV REACT_APP_API_BASE=$REACT_APP_API_BASE

COPY package.json package-lock.json* ./
RUN npm install --no-audit --no-fund

COPY public ./public
COPY src ./src
RUN npm run build

# Stage 2: Serve with Nginx (SPA fallback)
FROM nginx:alpine
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/build /usr/share/nginx/html

EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]

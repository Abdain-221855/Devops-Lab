# Stage 1: Build the Angular application
FROM node:22-alpine AS builder
WORKDIR /app
COPY package*.json ./
RUN npm install
COPY . .
RUN npm run build

# Stage 2: Serve with nginx (production)
FROM nginx:alpine AS runner
COPY --from=builder /app/dist/airline-satisfaction/browser /usr/share/nginx/html
EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]

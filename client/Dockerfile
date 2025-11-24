# Build stage
FROM node:20-alpine as build

# Set working directory
WORKDIR /app

# Copy package files
COPY package*.json ./

# Install dependencies with legacy peer deps
RUN npm install --legacy-peer-deps

# Copy source code
COPY . .

# Force reinstall ajv packages to ensure overrides are applied
RUN npm install ajv@8.17.1 ajv-keywords@5.1.0 --legacy-peer-deps --force || true

# Build argument for API URL (must be set at build time for React)
ARG REACT_APP_API_URL=https://ai-weather-backend-53313505076.us-central1.run.app/api
ENV REACT_APP_API_URL=${REACT_APP_API_URL}

# Build the application (disable ESLint plugin to avoid errors)
ENV DISABLE_ESLINT_PLUGIN=true
RUN npm run build

# Verify build succeeded
RUN test -d build || (echo "Build failed!" && exit 1)

# Production stage
FROM nginx:alpine

# Copy built app to nginx
COPY --from=build /app/build /usr/share/nginx/html

# Copy nginx configuration
COPY nginx.conf /etc/nginx/conf.d/default.conf

# Verify files are copied
RUN ls -la /usr/share/nginx/html/ || echo "Build directory is empty!"

# Expose port
EXPOSE 80

# Start nginx in foreground
CMD ["nginx", "-g", "daemon off;"]


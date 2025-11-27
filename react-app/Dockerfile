FROM node:18-alpine

WORKDIR /app

# Copy package files
COPY package*.json ./

# Install dependencies
RUN npm install

# Copy source files
COPY . .

# Expose port 5173
EXPOSE 5173

# Start Vite dev server
# Host configuration is handled in vite.config.js (host: true, allowedHosts: true)
# This allows Docker container access (host.docker.internal, react-app, etc.)
CMD ["npm", "run", "dev", "--", "--port", "5173"]


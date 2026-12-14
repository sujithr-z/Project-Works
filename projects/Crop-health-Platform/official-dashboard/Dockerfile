FROM node:20-alpine

WORKDIR /app

# Install dependencies inside Linux so native packages match the container platform.
COPY package.json package-lock.json ./

RUN npm ci --include=dev && npm cache clean --force

COPY . .

# Expose Vite dev server port
EXPOSE 5174

# Start Vite dev server bound to 0.0.0.0 on port 5174
CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0", "--port", "5174"]

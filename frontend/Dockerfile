FROM node:20-alpine AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci --silent
COPY . .
RUN npm run build

FROM node:20-alpine AS runtime
LABEL maintainer="DermaCare <devs@dermacare.example>"
WORKDIR /app
ENV NODE_ENV=production

# Install only production dependencies
COPY package.json package-lock.json ./
RUN npm ci --silent --omit=dev

# Copy Next.js build artifacts
COPY --from=build /app/.next /app/.next
COPY --from=build /app/public /app/public

# Non-root user for runtime
RUN addgroup -S appgroup && adduser -S appuser -G appgroup
USER appuser

EXPOSE 3000
CMD ["npm", "run", "start"]

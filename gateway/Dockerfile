FROM nginx:1.26-alpine

# Metadata
LABEL org.opencontainers.image.source="https://example.com/dermdx"
LABEL maintainer="DermaCare <devs@dermacare.example>"

# Copy/nginx config and expose port
COPY nginx.conf /etc/nginx/nginx.conf

EXPOSE 80

# Healthcheck for gateway
HEALTHCHECK --interval=30s --timeout=5s --start-period=5s --retries=3 \
	CMD wget -qO- --tries=1 --timeout=2 http://127.0.0.1/health || exit 1

# Start nginx (default command from base image is preserved)

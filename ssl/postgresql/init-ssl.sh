#!/bin/bash

# Initialize SSL certificates for PostgreSQL inside the container
set -e

# Create SSL directory
mkdir -p /var/lib/postgresql/data/ssl
cd /var/lib/postgresql/data/ssl

# Generate server private key
openssl genrsa -out server.key 2048
chmod 600 server.key

# Generate server certificate
openssl req -new -x509 -key server.key -out server.crt -days 365 \
    -subj "/CN=postgres/O=DIALOGIX/C=US"
chmod 644 server.crt

# Create certificate for client (optional, for cert auth)
openssl genrsa -out client.key 2048
chmod 600 client.key

openssl req -new -key client.key -out client.csr \
    -subj "/CN=postgres_client/O=DIALOGIX/C=US"

openssl x509 -req -in client.csr -CA server.crt -CAkey server.key \
    -CAcreateserial -out client.crt -days 365
chmod 644 client.crt

# Clean up
rm client.csr

echo "SSL certificates created successfully!"
echo "Files created in /var/lib/postgresql/data/ssl/:"
ls -la /var/lib/postgresql/data/ssl/

# Set proper ownership
chown postgres:postgres /var/lib/postgresql/data/ssl/*
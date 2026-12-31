#!/bin/bash

# Generate SSL certificates for PostgreSQL
set -e

CERT_DIR="/var/lib/postgresql/ssl"
DAYS=365

echo "Generating PostgreSQL SSL certificates..."

# Create certificate authority (CA)
openssl genrsa -out ca-key.pem 2048
openssl req -new -x509 -key ca-key.pem -out ca-cert.pem -days $DAYS \
    -subj "/CN=PostgreSQL CA/O=DIALOGIX/C=US"

# Create server certificate
openssl genrsa -out server-key.pem 2048
openssl req -new -key server-key.pem -out server-cert.csr \
    -subj "/CN=postgres/O=DIALOGIX/C=US"
openssl x509 -req -in server-cert.csr -CA ca-cert.pem -CAkey ca-key.pem \
    -CAcreateserial -out server-cert.pem -days $DAYS

# Create client certificate
openssl genrsa -out client-key.pem 2048
openssl req -new -key client-key.pem -out client-cert.csr \
    -subj "/CN=postgres_client/O=DIALOGIX/C=US"
openssl x509 -req -in client-cert.csr -CA ca-cert.pem -CAkey ca-key.pem \
    -CAcreateserial -out client-cert.pem -days $DAYS

# Set proper permissions for PostgreSQL
chmod 600 server-key.pem client-key.pem ca-key.pem
chmod 644 server-cert.pem client-cert.pem ca-cert.pem

# Clean up CSR files
rm server-cert.csr client-cert.csr

echo "SSL certificates generated successfully!"
echo "Files created:"
echo "  - ca-cert.pem (Certificate Authority)"
echo "  - server-cert.pem, server-key.pem (Server certificates)"
echo "  - client-cert.pem, client-key.pem (Client certificates)"
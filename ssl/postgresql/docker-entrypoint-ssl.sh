#!/bin/bash
set -e

# This script runs as root first to create SSL certificates,
# then switches to postgres user for the database startup

# Create SSL certificates if they don't exist
if [ ! -f "$PGDATA/server.crt" ]; then
    echo "Creating SSL certificates for PostgreSQL..."
    
    # Generate private key
    openssl genrsa -out "$PGDATA/server.key" 2048
    
    # Generate certificate
    openssl req -new -x509 -key "$PGDATA/server.key" \
        -out "$PGDATA/server.crt" -days 365 \
        -subj "/CN=postgres/O=DIALOGIX/C=US"
    
    # Set proper permissions
    chmod 600 "$PGDATA/server.key"
    chmod 644 "$PGDATA/server.crt"
    chown postgres:postgres "$PGDATA/server.key" "$PGDATA/server.crt"
    
    echo "SSL certificates created successfully"
fi

# Set SSL-related PostgreSQL parameters
export POSTGRES_INITDB_ARGS="$POSTGRES_INITDB_ARGS"

# Now call the original docker entrypoint with SSL parameters
exec docker-entrypoint.sh postgres \
    -c ssl=on \
    -c ssl_cert_file="$PGDATA/server.crt" \
    -c ssl_key_file="$PGDATA/server.key" \
    -c log_connections=on \
    -c log_disconnections=on
#!/bin/bash
set -e

# Create SSL certificates if they don't exist
if [ ! -f "/var/lib/postgresql/data/server.crt" ]; then
    echo "Creating SSL certificates..."
    
    # Generate private key
    openssl genrsa -out /var/lib/postgresql/data/server.key 2048
    
    # Generate certificate
    openssl req -new -x509 -key /var/lib/postgresql/data/server.key \
        -out /var/lib/postgresql/data/server.crt -days 365 \
        -subj "/CN=postgres/O=DIALOGIX/C=US"
    
    # Set proper permissions
    chmod 600 /var/lib/postgresql/data/server.key
    chmod 644 /var/lib/postgresql/data/server.crt
    chown postgres:postgres /var/lib/postgresql/data/server.*
    
    echo "SSL certificates created successfully"
fi

# Continue with the original command
exec "$@"
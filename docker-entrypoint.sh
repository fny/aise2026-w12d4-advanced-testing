#!/bin/bash
set -e

# Initialize database if it doesn't exist
if [ ! -f "/app/data/orders.db" ]; then
    echo "Initializing database..."
    python -c "from api.database import database; database.create_tables()"
    echo "Database initialized successfully"
fi

# Execute the main command
exec "$@"

"""
docker/scripts/init-db.sh
Database initialization script
"""
#!/bin/bash
set -e

echo "Initializing database..."

# Wait for MySQL to be ready
until mysql -h"$MYSQL_HOST" -u"root" -p"$MYSQL_ROOT_PASSWORD" -e "SELECT 1" &> /dev/null
do
  echo "Waiting for MySQL..."
  sleep 1
done

echo "MySQL is ready!"

# Create database if not exists
mysql -h"$MYSQL_HOST" -u"root" -p"$MYSQL_ROOT_PASSWORD" <<-EOSQL
    CREATE DATABASE IF NOT EXISTS $MYSQL_DATABASE CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
    GRANT ALL PRIVILEGES ON $MYSQL_DATABASE.* TO '$MYSQL_USER'@'%';
    FLUSH PRIVILEGES;
EOSQL

echo "Database initialized successfully!"


"""
docker/scripts/wait-for-it.sh
Wait for service to be available
"""
#!/bin/bash
# wait-for-it.sh

set -e

host="$1"
shift
cmd="$@"

until nc -z "$host" 3306; do
  >&2 echo "MySQL is unavailable - sleeping"
  sleep 1
done

>&2 echo "MySQL is up - executing command"
exec $cmd
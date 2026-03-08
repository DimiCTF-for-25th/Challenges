#!/bin/sh
set -eu
mkdir -p /app/var /opt/flag
cp /app/flag.txt /opt/flag/flag.txt
chmod 0444 /opt/flag/flag.txt
exec php -c /app/php.ini -S 0.0.0.0:8080 -t /app/public /app/router.php

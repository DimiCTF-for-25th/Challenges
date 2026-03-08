FROM composer:2 AS vendor
WORKDIR /app
COPY composer.json ./
RUN composer install --no-dev --prefer-dist --no-interaction --no-progress

FROM php:8.1-cli-bullseye
WORKDIR /app

RUN apt-get update && apt-get install -y \
    libsqlite3-dev \
    pkg-config \
 && rm -rf /var/lib/apt/lists/*

RUN docker-php-ext-install pdo_sqlite

COPY --from=vendor /app/vendor /app/vendor
COPY . /app

EXPOSE 8080
CMD ["php", "-S", "0.0.0.0:8080", "-t", "public"]
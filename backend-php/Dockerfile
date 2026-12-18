# syntax=docker/dockerfile:1
FROM composer:2 AS vendor
WORKDIR /app
COPY composer.json composer.lock* ./
RUN composer install --no-dev --no-interaction --prefer-dist --optimize-autoloader --no-scripts

FROM php:8.3-apache
RUN a2enmod rewrite headers \
 && sed -ri 's#/var/www/html#/var/www/html/public#g' /etc/apache2/sites-available/000-default.conf /etc/apache2/apache2.conf \
 && sed -ri 's#AllowOverride None#AllowOverride All#g' /etc/apache2/apache2.conf \
 && apt-get update && apt-get install -y --no-install-recommends libcurl4-openssl-dev \
 && docker-php-ext-install pdo_sqlite curl \
 && rm -rf /var/lib/apt/lists/*
WORKDIR /var/www/html
COPY --from=vendor /app/vendor ./vendor
COPY composer.json ./
COPY src ./src
COPY public ./public
COPY data ./data
ENV DATA_DIR=/var/lib/airline-api
RUN mkdir -p $DATA_DIR && chown -R www-data:www-data $DATA_DIR
VOLUME ["/var/lib/airline-api"]
EXPOSE 80
HEALTHCHECK --interval=15s --timeout=3s --retries=5 CMD curl -fs http://127.0.0.1/api/health || exit 1

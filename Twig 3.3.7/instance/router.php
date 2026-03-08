<?php
declare(strict_types=1);

if (PHP_SAPI === 'cli-server') {
    $uri = parse_url($_SERVER['REQUEST_URI'] ?? '/', PHP_URL_PATH) ?: '/';
    $file = __DIR__ . '/public' . $uri;
    if ($uri !== '/' && is_file($file)) {
        return false;
    }
}

require __DIR__ . '/public/index.php';

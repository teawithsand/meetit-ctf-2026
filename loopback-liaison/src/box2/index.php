<?php

$config = require __DIR__ . '/bootstrap.php';

$page = $_GET['page'] ?? $config['default_page'];

header('Content-Type: text/html; charset=UTF-8');

if (!isset($config['pages'][$page])) {
    http_response_code(404);
    echo '<!doctype html><html><body><h1>Not Found</h1><p>Unknown page.</p></body></html>';
    exit;
}

include $config['pages'][$page];

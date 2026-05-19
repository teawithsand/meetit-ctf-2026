<?php

$appConfig = require __DIR__ . '/bootstrap.php';

$page = $_GET['file'] ?? $appConfig['default_page'];
$path = $appConfig['include_root'] . '/' . $page;

header('Content-Type: text/html; charset=UTF-8');

if (!is_file($path)) {
    http_response_code(404);
    echo "<html><body><h1>Not Found</h1><p>That page is unavailable.</p></body></html>";
    exit;
}

readfile($path);

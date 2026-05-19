<?php

$config = require __DIR__ . '/bootstrap.php';
$note = $_REQUEST['note'] ?? '';

header('Content-Type: text/plain; charset=UTF-8');

if ($note === '') {
    http_response_code(400);
    echo "missing note\n";
    exit;
}

file_put_contents($config['audit_log'], $note . PHP_EOL, FILE_APPEND | LOCK_EX);
echo "logged\n";

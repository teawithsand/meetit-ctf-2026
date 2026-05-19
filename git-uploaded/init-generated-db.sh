#!/bin/sh
set -eu

mkdir -p /workspace/generated/data

sqlite3 /workspace/generated/data/cats.db <<'EOF'
CREATE TABLE IF NOT EXISTS cats (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    image_url TEXT NOT NULL,
    description TEXT
);

DELETE FROM cats;

INSERT INTO cats (name, image_url, description) VALUES
    ('Grizzly', 'https://placebear.com/400/300', 'A large brown bear who loves honey and salmon'),
    ('Shadow', 'https://placebear.com/401/300', 'A mysterious black bear with a gentle soul'),
    ('Paws', 'https://placebear.com/402/300', 'Big paws and an even bigger heart'),
    ('Luna', 'https://placebear.com/403/300', 'A majestic polar bear who rules the arctic'),
    ('Teddy', 'https://placebear.com/404/300', 'Playful brown bear with boundless energy'),
    ('Cinnamon', 'https://placebear.com/405/300', 'A cinnamon-colored bear with a sweet disposition');
EOF

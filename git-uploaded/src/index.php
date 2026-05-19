<?php
error_reporting(0);

$db = new PDO('sqlite:data/cats.db');
$db->setAttribute(PDO::ATTR_ERRMODE, PDO::ERRMODE_SILENT);

$search = isset($_GET['search']) ? $_GET['search'] : '';

if ($search) {
    $stmt = $db->prepare("SELECT * FROM cats WHERE name LIKE ? OR description LIKE ?");
    $searchParam = '%' . $search . '%';
    $stmt->execute([$searchParam, $searchParam]);
} else {
    $stmt = $db->query("SELECT * FROM cats");
}

$cats = $stmt->fetchAll(PDO::FETCH_ASSOC);
?>
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Cute Bears Gallery</title>
    <link rel="stylesheet" href="/gallery.css">
</head>
<body>
    <div class="page-shell">
        <header class="hero">
            <p class="eyebrow">Seasonal collection</p>
            <h1>Adorable Bears Gallery</h1>
            <p>A collection of the cutest bears</p>
        </header>

        <div class="search-panel">
            <form class="search-form" method="GET">
                <input class="search-input" type="text" name="search" placeholder="Search for bears..." value="<?= htmlspecialchars($search) ?>">
                <button class="search-button" type="submit">Search</button>
            </form>
        </div>

        <div class="gallery-grid">
            <?php if (!$cats): ?>
            <div class="empty-state">No matching bears were found in the current gallery.</div>
            <?php endif; ?>
            <?php foreach ($cats as $cat): ?>
            <div class="gallery-card">
                <img src="<?= htmlspecialchars($cat['image_url']) ?>" alt="<?= htmlspecialchars($cat['name']) ?>">
                <div class="gallery-copy">
                    <p class="card-eyebrow">Catalog item</p>
                    <h2><?= htmlspecialchars($cat['name']) ?></h2>
                    <p><?= htmlspecialchars($cat['description']) ?></p>
                </div>
            </div>
            <?php endforeach; ?>
        </div>

        <footer class="site-footer">
            <p>Copyright 2024 Cute Bears Gallery | Images from placebear.com</p>
            <p>Made for bear lovers everywhere</p>
        </footer>
    </div>
</body>
</html>
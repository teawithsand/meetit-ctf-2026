const { escapeHtml } = require('../utils/html');

function renderLayout({ title, site, content }) {
  return `<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>${escapeHtml(title)} | ${escapeHtml(site.name)}</title>
  <link rel="stylesheet" href="/assets/styles.css">
</head>
<body>
  <div class="site-shell">
    <header class="site-header">
      <div>
        <a class="brand-mark" href="/photos"><span aria-hidden="true"></span>${escapeHtml(site.eyebrow)}</a>
        <h1><a href="/photos">${escapeHtml(site.name)}</a></h1>
        <p>${escapeHtml(site.tagline)}</p>
      </div>
      <nav class="site-nav">
        <a href="/photos">Portfolio</a>
      </nav>
    </header>
    ${content}
  </div>
</body>
</html>`;
}

module.exports = {
  renderLayout
};
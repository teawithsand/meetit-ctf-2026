const { escapeHtml } = require('../utils/html');
const { formatDate } = require('../utils/format');

function renderGalleryPage(photos) {
  const feature = photos[0];
  const featureMarkup = feature ? `
    <section class="feature-panel">
      <a href="${feature.detailUrl}"><img src="${feature.thumbUrl}" alt="${escapeHtml(feature.title)}"></a>
      <div class="feature-copy">
        <p class="eyebrow">Latest release</p>
        <h2><a href="${feature.detailUrl}">${escapeHtml(feature.title)}</a></h2>
        <p>${escapeHtml(feature.summary)}</p>
        <div class="card-links">
          <span class="meta">${escapeHtml(feature.photographer)} · ${escapeHtml(feature.location_label)}</span>
          <a class="accent-link" href="${feature.originalUrl}">Open original</a>
        </div>
      </div>
    </section>` : '';

  const cards = photos.map((photo) => `
    <article>
      <a href="${photo.detailUrl}"><img src="${photo.thumbUrl}" alt="${escapeHtml(photo.title)}"></a>
      <div class="card-copy">
        <p class="eyebrow">${escapeHtml(formatDate(photo.published_at))}</p>
        <h2><a href="${photo.detailUrl}">${escapeHtml(photo.title)}</a></h2>
        <p>${escapeHtml(photo.summary)}</p>
        <div class="card-links">
          <span class="meta">${escapeHtml(photo.location_label)}</span>
          <a class="accent-link" href="${photo.originalUrl}">Original</a>
        </div>
      </div>
    </article>`).join('');

  return `${featureMarkup}
    <section class="gallery-grid">${cards}</section>
    <section class="journal-panel">
      <p class="eyebrow">Working method</p>
      <h2>Field notes stay quiet until the edit is settled.</h2>
      <p>The public archive only shows released frames and their current captions. Earlier caption passes stay off the portfolio until the studio signs off on the next release.</p>
    </section>`;
}

module.exports = {
  renderGalleryPage
};
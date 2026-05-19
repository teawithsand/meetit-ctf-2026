const { escapeHtml } = require('../utils/html');
const { formatDate } = require('../utils/format');

function renderPhotoPage(photo) {
  return `
    <section class="photo-shell">
      <figure class="photo-frame">
        <img src="${photo.thumbUrl}" alt="${escapeHtml(photo.title)}">
        <figcaption>${escapeHtml(photo.summary)}</figcaption>
      </figure>
      <div class="photo-copy">
        <p class="eyebrow">Released ${escapeHtml(formatDate(photo.published_at))}</p>
        <h1>${escapeHtml(photo.title)}</h1>
        <p>${escapeHtml(photo.headline)}</p>
        <a class="download-link" href="${photo.originalUrl}">Open original export</a>
        <div class="detail-list">
          <div>
            <p class="detail-label">Location</p>
            <strong>${escapeHtml(photo.location_label)}</strong>
          </div>
          <div>
            <p class="detail-label">Photographer</p>
            <strong>${escapeHtml(photo.photographer)}</strong>
          </div>
        </div>
      </div>
    </section>
    <section class="journal-panel">
      <p class="eyebrow">Edition notes</p>
      <div class="photo-body">${photo.body_html}</div>
    </section>`;
}

module.exports = {
  renderPhotoPage
};
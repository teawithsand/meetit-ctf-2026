const { escapeHtml } = require('../utils/html');

function renderMessageCard({ title, body }) {
  return `<article class="message-card"><h1>${escapeHtml(title)}</h1><p>${escapeHtml(body)}</p></article>`;
}

module.exports = {
  renderMessageCard
};
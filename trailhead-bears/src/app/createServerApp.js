const express = require('express');
const path = require('path');

const { registerGalleryRoutes } = require('./routes/galleryRoutes');
const { renderLayout } = require('./views/layout');
const { renderMessageCard } = require('./views/message');

function createServerApp({ config, pool }) {
  const app = express();

  app.use('/assets', express.static(path.join(__dirname, '../public')));

  registerGalleryRoutes(app, {
    pool,
    site: config.site,
    storageRoot: config.storageRoot
  });

  app.use((req, res) => {
    res.status(404).send(renderLayout({
      title: 'Not found',
      site: config.site,
      content: renderMessageCard({
        title: 'Page not found',
        body: 'The page you requested is not available in the public archive.'
      })
    }));
  });

  app.use((error, req, res, next) => {
    void next;
    res.status(500).send(renderLayout({
      title: 'Service error',
      site: config.site,
      content: renderMessageCard({
        title: 'Service error',
        body: 'The studio archive could not finish that request.'
      })
    }));
  });

  return app;
}

module.exports = {
  createServerApp
};
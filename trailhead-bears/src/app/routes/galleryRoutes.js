const fs = require('fs/promises');
const path = require('path');

const { createGalleryRepository } = require('../repositories/galleryRepository');
const { renderLayout } = require('../views/layout');
const { renderGalleryPage } = require('../views/gallery');
const { renderPhotoPage } = require('../views/photo');
const { renderMessageCard } = require('../views/message');

function createMediaUrl(slug, variant, fileName) {
  return `/media/${encodeURIComponent(slug)}/${encodeURIComponent(variant)}?name=${encodeURIComponent(fileName)}`;
}

function detectContentType(name) {
  if (String(name).endsWith('.svg')) {
    return 'image/svg+xml';
  }
  if (String(name).endsWith('.png')) {
    return 'image/png';
  }
  if (String(name).endsWith('.jpg') || String(name).endsWith('.jpeg')) {
    return 'image/jpeg';
  }
  return 'application/octet-stream';
}

function registerGalleryRoutes(app, { pool, site, storageRoot }) {
  const repository = createGalleryRepository(pool);

  app.get('/', (req, res) => {
    res.redirect('/photos');
  });

  app.get('/photos', async (req, res, next) => {
    try {
      const photos = await repository.listPublishedPhotos();
      const viewModel = photos.map((photo) => ({
        ...photo,
        detailUrl: `/photos/${encodeURIComponent(photo.slug)}`,
        thumbUrl: createMediaUrl(photo.slug, 'thumb', photo.thumb_name),
        originalUrl: createMediaUrl(photo.slug, 'original', photo.original_name)
      }));

      res.send(renderLayout({
        title: 'Portfolio',
        site,
        content: renderGalleryPage(viewModel)
      }));
    } catch (error) {
      next(error);
    }
  });

  app.get('/photos/:slug', async (req, res, next) => {
    try {
      const photo = await repository.findPublishedPhotoBySlug(req.params.slug);
      if (!photo) {
        res.status(404).send(renderLayout({
          title: 'Not found',
          site,
          content: renderMessageCard({
            title: 'Photo not found',
            body: 'That image is not part of the public portfolio.'
          })
        }));
        return;
      }

      res.send(renderLayout({
        title: photo.title,
        site,
        content: renderPhotoPage({
          ...photo,
          thumbUrl: createMediaUrl(photo.slug, 'thumb', photo.thumb_name),
          originalUrl: createMediaUrl(photo.slug, 'original', photo.original_name)
        })
      }));
    } catch (error) {
      next(error);
    }
  });

  app.get('/media/:slug/:variant', async (req, res) => {
    const requestedName = req.query.name || 'preview.svg';
    const filePath = path.join(storageRoot, 'photos', req.params.slug, requestedName);

    try {
      const payload = await fs.readFile(filePath);
      if (req.params.variant === 'original') {
        res.setHeader('Content-Disposition', `inline; filename="${path.basename(String(requestedName))}"`);
      }
      res.type(detectContentType(requestedName)).send(payload);
    } catch {
      res.status(404).send('File not found');
    }
  });
}

module.exports = {
  registerGalleryRoutes
};
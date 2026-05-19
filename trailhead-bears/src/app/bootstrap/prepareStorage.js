const fs = require('fs/promises');
const path = require('path');

const { mediaLibrary } = require('./mediaLibrary');

async function ensureMediaStorage(storageRoot) {
  await Promise.all(mediaLibrary.flatMap((entry) => {
    return Object.entries(entry.files).map(async ([name, content]) => {
      const targetPath = path.join(storageRoot, 'photos', entry.slug, name);
      await fs.mkdir(path.dirname(targetPath), { recursive: true });
      await fs.writeFile(targetPath, content, 'utf8');
    });
  }));
}

module.exports = {
  ensureMediaStorage
};
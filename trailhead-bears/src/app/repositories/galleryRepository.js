function createGalleryRepository(pool) {
  return {
    async listPublishedPhotos() {
      const [rows] = await pool.execute(
        `SELECT slug, title, summary, location_label, photographer, thumb_name, original_name, published_at
         FROM photos
         ORDER BY published_at DESC`
      );
      return rows;
    },

    async findPublishedPhotoBySlug(slug) {
      const [rows] = await pool.execute(
        `SELECT p.slug, p.title, p.summary, p.location_label, p.photographer, p.thumb_name,
                p.original_name, p.published_at, r.headline, r.body_html
         FROM photos p
         JOIN draft_revisions r
           ON r.photo_id = p.id
          AND r.is_published = 1
         WHERE p.slug = ?
         ORDER BY r.updated_at DESC
         LIMIT 1`,
        [slug]
      );
      return rows[0] || null;
    }
  };
}

module.exports = {
  createGalleryRepository
};
function loadConfig() {
  return {
    port: Number(process.env.PORT || 80),
    storageRoot: process.env.STORAGE_ROOT || '/app/storage',
    seedSqlPath: process.env.SEED_SQL_PATH || '/app/bootstrap/gallery.sql',
    database: {
      host: process.env.DATABASE_HOST,
      port: Number(process.env.DATABASE_PORT || 3306),
      database: process.env.DATABASE_NAME,
      user: process.env.DATABASE_USER,
      password: process.env.DATABASE_PASSWORD
    },
    site: {
      name: 'Paper Lantern Studio',
      tagline: 'Quiet travel frames, editorial notes, and working proofs from a small field archive.',
      eyebrow: 'Selected portfolio'
    }
  };
}

module.exports = {
  loadConfig
};
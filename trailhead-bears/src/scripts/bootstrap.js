const { loadConfig } = require('../app/config');
const { createPool } = require('../app/db');
const { ensureMediaStorage } = require('../app/bootstrap/prepareStorage');
const { seedDatabase } = require('../app/bootstrap/seedDatabase');

async function main() {
  const config = loadConfig();
  const pool = await createPool(config.database, { multipleStatements: true });

  try {
    await ensureMediaStorage(config.storageRoot);
    await seedDatabase(pool, config.seedSqlPath);
  } finally {
    await pool.end();
  }
}

main().catch((error) => {
  console.error(error.message || error);
  process.exit(1);
});
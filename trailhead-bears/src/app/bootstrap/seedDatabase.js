const fs = require('fs/promises');

async function seedDatabase(pool, seedSqlPath) {
  const seedSql = await fs.readFile(seedSqlPath, 'utf8');

  await pool.query(seedSql);
}

module.exports = {
  seedDatabase
};
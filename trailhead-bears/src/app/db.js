const mysql = require('mysql2/promise');

async function createPool(databaseConfig, options = {}) {
  let lastError = null;

  for (let attempt = 0; attempt < 40; attempt += 1) {
    let pool;
    try {
      pool = mysql.createPool({
        host: databaseConfig.host,
        port: databaseConfig.port,
        database: databaseConfig.database,
        user: databaseConfig.user,
        password: databaseConfig.password,
        waitForConnections: true,
        connectionLimit: 8,
        multipleStatements: Boolean(options.multipleStatements)
      });
      await pool.query('SELECT 1');
      return pool;
    } catch (error) {
      lastError = error;
      if (pool) {
        await pool.end().catch(() => {});
      }
      await new Promise((resolve) => setTimeout(resolve, 1500));
    }
  }

  throw lastError || new Error('Database did not become ready in time');
}

module.exports = {
  createPool
};
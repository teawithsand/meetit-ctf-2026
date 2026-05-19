const { createServerApp } = require('./app/createServerApp');
const { loadConfig } = require('./app/config');
const { createPool } = require('./app/db');

async function main() {
  const config = loadConfig();
  const pool = await createPool(config.database);
  const app = createServerApp({ config, pool });

  app.listen(config.port, '0.0.0.0', () => {
    console.log(`${config.site.name} listening on ${config.port}`);
  });
}

main().catch((error) => {
  console.error(error.message || error);
  process.exit(1);
});
package tools.descartes.teastore.persistence.repository;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

import jakarta.persistence.PersistenceException;

/**
 * Waits for the database and generates the initial content if it is empty
 * (from the former InitialDataGenerationDaemon).
 */
public final class PersistenceStartup {

  private static final Logger LOG = LoggerFactory.getLogger(PersistenceStartup.class);
  private static final long DATABASE_OFFLINE_WAIT_MS = 2000;

  private PersistenceStartup() {
  }

  /**
   * Blocks until the database is usable and populated.
   */
  public static void initialize() {
    waitForDatabase();
    if (DataGenerator.GENERATOR.isDatabaseEmpty()) {
      LOG.info("Database is empty. Generating new database content");
      DataGenerator.GENERATOR.generateDatabaseContent(DataGenerator.SMALL_DB_CATEGORIES,
          DataGenerator.SMALL_DB_PRODUCTS_PER_CATEGORY, DataGenerator.SMALL_DB_USERS,
          DataGenerator.SMALL_DB_MAX_ORDERS_PER_USER);
    } else {
      LOG.info("Populated database found. Skipping data generation");
    }
    LOG.info("Persistence finished initializing database");
  }

  private static void waitForDatabase() {
    boolean databaseOffline = true;
    while (databaseOffline) {
      try {
        DataGenerator.GENERATOR.isDatabaseEmpty();
        databaseOffline = false;
      } catch (PersistenceException e) {
        LOG.warn("Exception connecting to database. Is database offline? Wating for "
            + DATABASE_OFFLINE_WAIT_MS + " ms.");
        try {
          Thread.sleep(DATABASE_OFFLINE_WAIT_MS);
        } catch (InterruptedException e1) {
          LOG.error("Exception waiting for database to come online: " + e1.getMessage());
        }
      }
    }
  }
}

package tools.descartes.teastore.registryclient.rest;

import java.net.URI;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

import tools.descartes.teastore.persistence.rest.DatabaseGenerationEndpoint;
import tools.descartes.teastore.persistence.rest.ProductEndpoint;
import tools.descartes.teastore.registryclient.RegistryClient;
import tools.descartes.teastore.registryclient.Service;
import tools.descartes.teastore.registryclient.util.NotFoundException;

/**
 * Persistence operations that are not plain CRUD.
 */
public final class LoadBalancedPersistenceOperations {

  private static final Logger LOG =
      LoggerFactory.getLogger(LoadBalancedPersistenceOperations.class);

  private LoadBalancedPersistenceOperations() {
  }

  private static boolean available() {
    return RegistryClient.getClient().isAvailable(Service.PERSISTENCE);
  }

  /**
   * Number of products in a category.
   * @param categoryId category
   * @return the count as text, null if persistence is not ready
   */
  public static String getProductCount(long categoryId) {
    if (!available()) {
      return null;
    }
    if (categoryId < 0) {
      throw new NotFoundException();
    }
    return (String) new ProductEndpoint().countForCategory(categoryId).getEntity();
  }

  /**
   * Whether database generation has finished.
   * @return "true" or "false", null if persistence is not ready
   */
  public static String isGenerationFinished() {
    if (!available()) {
      return null;
    }
    try {
      return String.valueOf(new DatabaseGenerationEndpoint().isFinshed().getEntity());
    } catch (RuntimeException e) {
      LOG.error("Could not read generation state", e);
      return "false";
    }
  }

  /**
   * Starts database generation from the raw form values.
   * @return HTTP-like status of the generation request
   */
  public static int generateDatabase(String categories, String products, String users,
      String orders) {
    URI uri = Wire.uri(() -> Wire.target("persistence", "generatedb")
        .queryParam("categories", categories).queryParam("products", products)
        .queryParam("users", users).queryParam("orders", orders));
    if (!available()) {
      throw new NullPointerException();
    }
    if (Wire.tooLong(uri)) {
      return 400;
    }
    String[] names = {"categories", "products", "users", "orders"};
    Integer[] values = new Integer[names.length];
    try {
      for (int i = 0; i < names.length; i++) {
        String value = Wire.queryValue(uri, names[i]);
        values[i] = value == null || value.isEmpty() ? null : Integer.valueOf(value);
      }
    } catch (NumberFormatException e) {
      return 404;
    }
    try {
      return new DatabaseGenerationEndpoint()
          .generateDataBase(values[0], values[1], values[2], values[3]).getStatus();
    } catch (RuntimeException e) {
      LOG.error("Database generation failed", e);
      return 500;
    }
  }
}

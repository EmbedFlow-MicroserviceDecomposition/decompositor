package tools.descartes.teastore.registryclient.rest;

import java.net.URI;
import java.util.ArrayList;
import java.util.List;

import org.glassfish.jersey.uri.UriComponent;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

import jakarta.ws.rs.core.Response;
import tools.descartes.teastore.persistence.rest.CategoryEndpoint;
import tools.descartes.teastore.persistence.rest.OrderEndpoint;
import tools.descartes.teastore.persistence.rest.OrderItemEndpoint;
import tools.descartes.teastore.persistence.rest.ProductEndpoint;
import tools.descartes.teastore.persistence.rest.UserEndpoint;
import tools.descartes.teastore.registryclient.RegistryClient;
import tools.descartes.teastore.registryclient.Service;
import tools.descartes.teastore.registryclient.loadbalancers.LoadBalancerTimeoutException;
import tools.descartes.teastore.registryclient.util.AbstractCRUDEndpoint;
import tools.descartes.teastore.registryclient.util.NotFoundException;

/**
 * In-process calls into the persistence module with the result semantics of the former
 * REST client: null if persistence is not ready, NotFoundException for missing entities
 * and failed single lookups, empty lists for failed list queries, -1 for failed creations.
 */
public final class LoadBalancedCRUDOperations {

  private static final Logger LOG = LoggerFactory.getLogger(LoadBalancedCRUDOperations.class);

  private LoadBalancedCRUDOperations() {
  }

  @SuppressWarnings("unchecked")
  private static <T> AbstractCRUDEndpoint<T> endpoint(String uri) {
    switch (uri) {
      case "categories":
        return (AbstractCRUDEndpoint<T>) new CategoryEndpoint();
      case "products":
        return (AbstractCRUDEndpoint<T>) new ProductEndpoint();
      case "users":
        return (AbstractCRUDEndpoint<T>) new UserEndpoint();
      case "orders":
        return (AbstractCRUDEndpoint<T>) new OrderEndpoint();
      case "orderitems":
        return (AbstractCRUDEndpoint<T>) new OrderItemEndpoint();
      default:
        throw new IllegalArgumentException(uri);
    }
  }

  private static boolean available() {
    return RegistryClient.getClient().isAvailable(Service.PERSISTENCE);
  }

  public static <T> long sendEntityForCreation(Service service, String endpointURI,
      Class<T> entityClass, T entity) throws NotFoundException, LoadBalancerTimeoutException {
    if (!available()) {
      return -1L;
    }
    try {
      Response response = LoadBalancedCRUDOperations.<T>endpoint(endpointURI)
          .create(Wire.copy(entity));
      return (Long) response.getEntity();
    } catch (RuntimeException e) {
      LOG.error("Creation failed", e);
      return -1L;
    }
  }

  @SuppressWarnings("unchecked")
  public static <T> T getEntity(Service service, String endpointURI, Class<T> entityClass, long id)
      throws NotFoundException, LoadBalancerTimeoutException {
    if (!available()) {
      return null;
    }
    T entity = null;
    // negative ids never matched the REST path
    if (id >= 0) {
      try {
        entity = (T) LoadBalancedCRUDOperations.<T>endpoint(endpointURI).findById(id).getEntity();
      } catch (RuntimeException e) {
        LOG.error("Lookup failed", e);
      }
    }
    if (entity == null) {
      throw new NotFoundException();
    }
    return entity;
  }

  /**
   * Lookup by property; only users by name exist.
   */
  @SuppressWarnings("unchecked")
  public static <T> T getEntityWithProperties(Service service, String endpointURI,
      Class<T> entityClass, String propertyName, String propertyValue)
      throws NotFoundException, LoadBalancerTimeoutException {
    URI uri = Wire.uri(() -> Wire.target("persistence", endpointURI).path(propertyName)
        .path(propertyValue));
    if (!available()) {
      return null;
    }
    // The server matched the raw path: one segment, matrix parameters ignored,
    // an optional trailing slash.
    String prefix = "/tools.descartes.teastore.persistence/rest/users/name";
    String rest = uri.getRawPath().substring(prefix.length());
    if (rest.startsWith("/")) {
      rest = rest.substring(1);
    }
    if (rest.endsWith("/")) {
      rest = rest.substring(0, rest.length() - 1);
    }
    T entity = null;
    if (rest.indexOf('/') < 0) {
      int matrix = rest.indexOf(';');
      String name = UriComponent.decode(matrix < 0 ? rest : rest.substring(0, matrix),
          UriComponent.Type.PATH_SEGMENT);
      try {
        entity = (T) new UserEndpoint().findById(name).getEntity();
      } catch (RuntimeException e) {
        LOG.error("Lookup failed", e);
      }
    }
    if (entity == null) {
      throw new NotFoundException();
    }
    return entity;
  }

  public static <T> List<T> getEntities(Service service, String endpointURI, Class<T> entityClass,
      int startIndex, int limit) throws NotFoundException, LoadBalancerTimeoutException {
    if (!available()) {
      return null;
    }
    try {
      return LoadBalancedCRUDOperations.<T>endpoint(endpointURI)
          .listAll(startIndex >= 0 ? startIndex : null, limit >= 0 ? limit : null);
    } catch (RuntimeException e) {
      LOG.error("Query failed", e);
      return new ArrayList<T>();
    }
  }

  /**
   * Filtered list query ("category" for products, "user" for orders).
   */
  @SuppressWarnings("unchecked")
  public static <T> List<T> getEntities(Service service, String endpointURI, Class<T> entityClass,
      String filterURI, long filterId, int startIndex, int limit)
      throws NotFoundException, LoadBalancerTimeoutException {
    if (!available()) {
      return null;
    }
    if (filterId < 0) {
      throw new NotFoundException();
    }
    Integer start = startIndex >= 0 ? startIndex : null;
    Integer max = limit >= 0 ? limit : null;
    try {
      if ("products".equals(endpointURI)) {
        return (List<T>) new ProductEndpoint().listAllForCategory(filterId, start, max);
      }
      return (List<T>) new OrderEndpoint().listAllForUser(filterId, start, max);
    } catch (RuntimeException e) {
      LOG.error("Query failed", e);
      return new ArrayList<T>();
    }
  }
}

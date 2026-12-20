package tools.descartes.teastore.registryclient.rest;

import java.net.URI;
import java.util.function.Supplier;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

import jakarta.ws.rs.core.Response;
import tools.descartes.teastore.auth.rest.AuthCartRest;
import tools.descartes.teastore.auth.rest.AuthUserActionsRest;
import tools.descartes.teastore.entities.message.SessionBlob;
import tools.descartes.teastore.registryclient.Service;
import tools.descartes.teastore.registryclient.loadbalancers.LoadBalancerTimeoutException;
import tools.descartes.teastore.registryclient.util.NotFoundException;

/**
 * In-process calls into the auth module. As over REST, auth works on a copy of the
 * session blob, 404 and 408 become exceptions and any other failure yields null.
 */
public final class LoadBalancedStoreOperations {

  private static final Logger LOG = LoggerFactory.getLogger(LoadBalancedStoreOperations.class);

  private LoadBalancedStoreOperations() {
  }

  private static SessionBlob read(Supplier<Response> call) {
    Response response;
    try {
      response = call.get();
    } catch (RuntimeException e) {
      LOG.error("Auth operation failed", e);
      return null;
    }
    if (response.getStatus() == 404) {
      throw new NotFoundException();
    } else if (response.getStatus() == 408) {
      throw new LoadBalancerTimeoutException("Timout waiting for Store.", Service.AUTH);
    }
    return response.getStatus() == 200 ? Wire.copy((SessionBlob) response.getEntity()) : null;
  }

  public static SessionBlob placeOrder(SessionBlob blob, String addressName, String address1,
      String address2, String creditCardCompany, String creditCardExpiryDate,
      long totalPriceInCents, String creditCardNumber)
      throws NotFoundException, LoadBalancerTimeoutException {
    URI uri = Wire.uri(() -> Wire.target("auth", "useractions").path("placeorder")
        .queryParam("addressName", addressName).queryParam("address1", address1)
        .queryParam("address2", address2).queryParam("creditCardCompany", creditCardCompany)
        .queryParam("creditCardNumber", creditCardNumber)
        .queryParam("creditCardExpiryDate", creditCardExpiryDate)
        .queryParam("totalPriceInCents", totalPriceInCents));
    if (Wire.tooLong(uri)) {
      return null;
    }
    SessionBlob copy = Wire.copy(blob);
    return read(() -> new AuthUserActionsRest().placeOrder(copy, totalPriceInCents,
        Wire.queryValue(uri, "addressName"), Wire.queryValue(uri, "address1"),
        Wire.queryValue(uri, "address2"), Wire.queryValue(uri, "creditCardCompany"),
        Wire.queryValue(uri, "creditCardNumber"),
        Wire.queryValue(uri, "creditCardExpiryDate")));
  }

  public static SessionBlob login(SessionBlob blob, String name, String password)
      throws NotFoundException, LoadBalancerTimeoutException {
    URI uri = Wire.uri(() -> Wire.target("auth", "useractions").path("login")
        .queryParam("name", name).queryParam("password", password));
    if (Wire.tooLong(uri)) {
      return null;
    }
    SessionBlob copy = Wire.copy(blob);
    return read(() -> new AuthUserActionsRest().login(copy, Wire.queryValue(uri, "name"),
        Wire.queryValue(uri, "password")));
  }

  public static SessionBlob logout(SessionBlob blob)
      throws NotFoundException, LoadBalancerTimeoutException {
    SessionBlob copy = Wire.copy(blob);
    return read(() -> new AuthUserActionsRest().logout(copy));
  }

  public static boolean isLoggedIn(SessionBlob blob)
      throws NotFoundException, LoadBalancerTimeoutException {
    SessionBlob copy = Wire.copy(blob);
    return read(() -> new AuthUserActionsRest().isLoggedIn(copy)) != null;
  }

  public static SessionBlob addProductToCart(SessionBlob blob, long pid)
      throws NotFoundException, LoadBalancerTimeoutException {
    SessionBlob copy = Wire.copy(blob);
    return read(() -> new AuthCartRest().addProductToCart(copy, pid));
  }

  public static SessionBlob removeProductFromCart(SessionBlob blob, long pid)
      throws NotFoundException, LoadBalancerTimeoutException {
    SessionBlob copy = Wire.copy(blob);
    return read(() -> new AuthCartRest().removeProductFromCart(copy, pid));
  }

  public static SessionBlob updateQuantity(SessionBlob blob, long pid, int quantity)
      throws NotFoundException, LoadBalancerTimeoutException {
    if (quantity < 1) {
      throw new IllegalArgumentException("Quantity has to be larger than 1");
    }
    SessionBlob copy = Wire.copy(blob);
    return read(() -> new AuthCartRest().updateQuantity(copy, pid, quantity));
  }
}

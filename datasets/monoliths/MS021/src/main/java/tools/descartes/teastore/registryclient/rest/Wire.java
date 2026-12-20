package tools.descartes.teastore.registryclient.rest;

import java.io.IOException;
import java.net.URI;
import java.util.function.Supplier;

import org.glassfish.jersey.uri.UriComponent;

import com.fasterxml.jackson.databind.ObjectMapper;

import jakarta.ws.rs.client.Client;
import jakarta.ws.rs.client.ClientBuilder;
import jakarta.ws.rs.client.WebTarget;

/**
 * Reproduces the user-visible effects of the removed HTTP transport: copying of
 * transferred objects, URL encoding/decoding of parameters and the request size limit.
 */
final class Wire {

  private static final ObjectMapper MAPPER = new ObjectMapper();
  private static final Client CLIENT = ClientBuilder.newClient();
  // Longest path+query that fit into Tomcat's 8 KiB header buffer in the original system.
  private static final int MAX_PATH_AND_QUERY = 7885;

  private Wire() {
  }

  @SuppressWarnings("unchecked")
  static <T> T copy(T value) {
    if (value == null) {
      return null;
    }
    try {
      return (T) MAPPER.readValue(MAPPER.writeValueAsBytes(value), value.getClass());
    } catch (IOException e) {
      throw new IllegalStateException(e);
    }
  }

  static WebTarget target(String service, String path) {
    return CLIENT.target("http://localhost/tools.descartes.teastore." + service + "/rest/" + path);
  }

  /**
   * Builds the URI. The original load balancer turned any client side failure
   * (e.g. unresolved "{...}" templates) into this NullPointerException.
   */
  static URI uri(Supplier<WebTarget> target) {
    try {
      return target.get().getUri();
    } catch (RuntimeException e) {
      throw new NullPointerException("ServiceLoadBalancerResult was null!");
    }
  }

  static boolean tooLong(URI uri) {
    return uri.getRawPath().length() + 1 + String.valueOf(uri.getRawQuery()).length()
        > MAX_PATH_AND_QUERY;
  }

  static String queryValue(URI uri, String name) {
    return UriComponent.decodeQuery(uri, true).getFirst(name);
  }
}

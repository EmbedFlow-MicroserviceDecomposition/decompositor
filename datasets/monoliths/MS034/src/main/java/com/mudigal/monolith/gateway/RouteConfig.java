package com.mudigal.monolith.gateway;

import com.mudigal.monolith.serviceone.ServiceOneEndpoints;
import com.mudigal.monolith.servicetwo.ServiceTwoEndpoints;
import com.mudigal.monolith.shared.DownstreamRequest;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.util.LinkedHashMap;
import java.util.Map;
import javax.servlet.ServletException;
import javax.servlet.http.HttpServletRequest;
import javax.servlet.http.HttpServletResponse;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.web.servlet.HandlerMapping;
import org.springframework.web.servlet.handler.SimpleUrlHandlerMapping;
import org.springframework.web.servlet.mvc.Controller;
import org.springframework.web.util.UriUtils;
import org.springframework.web.util.UrlPathHelper;

/**
 * Replaces the Zuul routes: the same path patterns and handler mapping order, but the
 * request is handed to an in-process handler instead of being proxied.
 */
@Configuration
public class RouteConfig {

  @Bean
  public HandlerMapping routeMapping(ServiceOneEndpoints one, ServiceTwoEndpoints two) {
    // As with Zuul, the mapping decides whether a route applies, and the unnormalised
    // request path then decides which route it is.
    Controller proxy = (request, response) -> {
      String path = new UrlPathHelper().getPathWithinApplication(request);
      if (under(path, "/service-one")) {
        one.handle(downstream(request, response, path, "/service-one"));
      } else if (under(path, "/service-two")) {
        two.handle(downstream(request, response, path, "/service-two"));
      } else if (!under(path, "/service-three")) {
        // no route, e.g. "/foo/../service-one": answered like an unknown gateway path
        response.setCharacterEncoding("ISO-8859-1");
        response.sendError(HttpServletResponse.SC_NOT_FOUND);
      } else {
        // service-three is configured in the gateway but no such service exists
        fail(request, response);
      }
      return null;
    };
    Map<String, Controller> routes = new LinkedHashMap<>();
    routes.put("/service-one/**", proxy);
    routes.put("/service-two/**", proxy);
    routes.put("/service-three/**", proxy);
    SimpleUrlHandlerMapping mapping = new SimpleUrlHandlerMapping();
    mapping.setUrlMap(routes);
    mapping.setOrder(-200);
    return mapping;
  }

  private static boolean under(String path, String prefix) {
    return path.equals(prefix) || path.startsWith(prefix + "/");
  }

  /** Zuul's failed forward: the error page is rendered without the original request path. */
  private static void fail(HttpServletRequest request, HttpServletResponse response)
      throws ServletException, IOException {
    request.setAttribute("javax.servlet.error.status_code", 500);
    response.setStatus(HttpServletResponse.SC_INTERNAL_SERVER_ERROR);
    request.getRequestDispatcher("/error").forward(request, response);
  }

  private static DownstreamRequest downstream(HttpServletRequest request,
      HttpServletResponse response, String path, String prefix) {
    String rest = path.substring(prefix.length());
    return new DownstreamRequest(request, response,
        UriUtils.encodePath(rest.isEmpty() ? "/" : rest, StandardCharsets.UTF_8));
  }
}

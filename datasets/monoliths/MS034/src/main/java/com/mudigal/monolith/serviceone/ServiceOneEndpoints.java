package com.mudigal.monolith.serviceone;

import com.mudigal.monolith.shared.DownstreamRequest;
import com.mudigal.monolith.shared.Timestamps;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.util.Date;
import java.util.LinkedHashMap;
import java.util.Map;
import java.util.UUID;
import java.util.concurrent.atomic.AtomicLong;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.stereotype.Component;

/** The HTTP surface of the former WebFlux service-one. */
@Component
public class ServiceOneEndpoints {

  private static final String[] ACTUATOR_TYPES = {
      "application/vnd.spring-boot.actuator.v3+json",
      "application/vnd.spring-boot.actuator.v2+json", "application/json"};
  private static final String BASE = "http://service-one:8082/actuator";

  private final NameValueStore store;
  private final String connection = UUID.randomUUID().toString().substring(0, 8);
  private final AtomicLong requests = new AtomicLong();

  public ServiceOneEndpoints(NameValueStore store) {
    this.store = store;
  }

  public void handle(DownstreamRequest in) throws IOException {
    String id = connection + "-" + requests.incrementAndGet();
    String path = in.path;
    boolean root = "/".equals(path);
    boolean links = "/actuator".equals(path) || "/actuator/".equals(path);
    boolean health = "/actuator/health".equals(path) || "/actuator/health/".equals(path);
    boolean component = !health && path.startsWith("/actuator/health/");
    if (!(root || links || health || component)) {
      error(in, HttpStatus.NOT_FOUND, id);
    } else if ("OPTIONS".equals(in.method())) {
      in.options(true);
    } else if (!in.isRead()) {
      error(in, HttpStatus.METHOD_NOT_ALLOWED, id);
    } else {
      String type = root ? in.negotiate("application/json") : in.negotiate(ACTUATOR_TYPES);
      if (type == null) {
        error(in, HttpStatus.NOT_ACCEPTABLE, id);
      } else if (component) {
        in.empty(404);
      } else {
        Object body = root ? store.document() : links ? links() : status();
        in.send(200, type, DownstreamRequest.json(body));
      }
    }
  }

  private static Map<String, Object> status() {
    Map<String, Object> status = new LinkedHashMap<>();
    status.put("status", "UP");
    return status;
  }

  private static Map<String, Object> link(String href, boolean templated) {
    Map<String, Object> link = new LinkedHashMap<>();
    link.put("href", href);
    link.put("templated", templated);
    return link;
  }

  private static Map<String, Object> links() {
    Map<String, Object> links = new LinkedHashMap<>();
    links.put("self", link(BASE, false));
    links.put("health", link(BASE + "/health", false));
    links.put("health-path", link(BASE + "/health/{*path}", true));
    Map<String, Object> body = new LinkedHashMap<>();
    body.put("_links", links);
    return body;
  }

  private void error(DownstreamRequest in, HttpStatus status, String id) throws IOException {
    boolean html = in.accept().stream().anyMatch(
        t -> !t.isWildcardType() && t.isCompatibleWith(MediaType.TEXT_HTML));
    if (html) {
      String page = "<html><body><h1>Whitelabel Error Page</h1><p>This application has no "
          + "configured error view, so you are seeing this as a fallback.</p><div id='created'>"
          + new Date() + "</div><div>[" + id + "] There was an unexpected error (type="
          + status.getReasonPhrase() + ", status=" + status.value() + ").</div></body></html>";
      in.send(status.value(), "text/html;charset=UTF-8", page.getBytes(StandardCharsets.UTF_8));
      return;
    }
    Map<String, Object> body = new LinkedHashMap<>();
    body.put("timestamp", Timestamps.now());
    body.put("path", in.path);
    body.put("status", status.value());
    body.put("error", status.getReasonPhrase());
    if (status == HttpStatus.NOT_FOUND) {
      body.put("message", null);
    }
    body.put("requestId", id);
    in.send(status.value(), "application/json", DownstreamRequest.json(body));
  }
}

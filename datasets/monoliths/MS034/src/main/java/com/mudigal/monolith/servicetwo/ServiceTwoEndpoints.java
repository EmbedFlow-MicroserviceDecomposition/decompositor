package com.mudigal.monolith.servicetwo;

import com.mudigal.monolith.shared.DownstreamRequest;
import com.mudigal.monolith.shared.Timestamps;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.util.Arrays;
import java.util.Date;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import org.springframework.http.HttpRange;
import org.springframework.http.HttpStatus;
import org.springframework.http.InvalidMediaTypeException;
import org.springframework.http.MediaType;
import org.springframework.http.MediaTypeFactory;
import org.springframework.stereotype.Component;

/** The HTTP surface of the former servlet-based service-two. */
@Component
public class ServiceTwoEndpoints {

  private static final String[] ACTUATOR_TYPES = {
      "application/vnd.spring-boot.actuator.v3+json",
      "application/vnd.spring-boot.actuator.v2+json", "application/json"};
  private static final String YAML = "application/vnd.oai.openapi;charset=UTF-8";
  private static final String BASE = "http://service-two:8084/actuator";
  private static final List<String> SAFE_EXTENSIONS = Arrays.asList("txt", "text", "yml",
      "properties", "csv", "json", "xml", "atom", "rss", "png", "jpe", "jpeg", "jpg", "gif",
      "wbmp", "bmp", "ico");

  private final NameValueTable table;
  private final SwaggerFiles files;
  private final long started = System.currentTimeMillis() / 1000 * 1000;

  public ServiceTwoEndpoints(NameValueTable table, SwaggerFiles files) {
    this.table = table;
    this.files = files;
  }

  public void handle(DownstreamRequest in) throws IOException {
    String path = in.path;
    if (escapesRoot(path)) {
      in.response.setHeader("Content-Language", "en");
      in.send(400, "text/html;charset=utf-8", files.replay("bad-request.html"));
      return;
    }
    if (!"/error".equals(path)) {
      in.response.setHeader("Keep-Alive", "timeout=60");
    }
    String trimmed = path.length() > 1 && path.endsWith("/")
        ? path.substring(0, path.length() - 1) : path;
    switch (trimmed) {
      case "/":
        if (allowed(in, path)) {
          answer(in, path, table.view(), "application/json");
        }
        break;
      case "/actuator":
      case "/actuator/health":
        if (allowed(in, path) && readable(in, path)) {
          Object body = "/actuator".equals(trimmed) ? links() : status();
          answer(in, path, body, ACTUATOR_TYPES);
        }
        break;
      case "/v3/api-docs":
        document(in, path, "api-docs.json", "application/json");
        break;
      case "/v3/api-docs.yaml":
        document(in, path, "api-docs.yaml", YAML);
        break;
      case "/v3/api-docs/swagger-config":
        document(in, path, "swagger-config.json", "application/json");
        break;
      case "/swagger-ui.html":
        if (allowed(in, path)) {
          String query = in.request.getQueryString();
          in.response.setHeader("Location",
              "/swagger-ui/index.html" + (query == null ? "" : "?" + query));
          in.send(302, null, new byte[0]);
        }
        break;
      case "/error":
        error(in, path, 500, 999, "None");
        break;
      default:
        if (path.startsWith("/actuator/health/")) {
          if (allowed(in, path) && readable(in, path)) {
            if (in.negotiate(ACTUATOR_TYPES) == null) {
              error(in, path, HttpStatus.NOT_ACCEPTABLE);
            } else {
              in.empty(404);
            }
          }
        } else {
          resource(in, path);
        }
    }
  }

  /** True if ".." segments climb above the root, which the servlet container refused. */
  private static boolean escapesRoot(String path) {
    int depth = 0;
    for (String segment : path.split("/")) {
      if ("..".equals(segment)) {
        depth--;
      } else if (!segment.isEmpty() && !".".equals(segment)) {
        depth++;
      }
      if (depth < 0) {
        return true;
      }
    }
    return false;
  }

  private boolean allowed(DownstreamRequest in, String path) throws IOException {
    if ("OPTIONS".equals(in.method())) {
      in.options(true);
      return false;
    }
    if (!in.isRead()) {
      in.response.setHeader("Allow", "GET");
      error(in, path, HttpStatus.METHOD_NOT_ALLOWED);
      return false;
    }
    return true;
  }

  /** Actuator endpoints reject a Content-Type header that cannot be parsed. */
  private boolean readable(DownstreamRequest in, String path) throws IOException {
    String type = in.request.getContentType();
    if (type != null && !type.isEmpty()) {
      try {
        MediaType.parseMediaType(type);
      } catch (InvalidMediaTypeException e) {
        error(in, path, HttpStatus.UNSUPPORTED_MEDIA_TYPE);
        return false;
      }
    }
    return true;
  }

  private void answer(DownstreamRequest in, String path, Object body, String... offered)
      throws IOException {
    String type = in.negotiate(offered);
    if (type == null) {
      error(in, path, HttpStatus.NOT_ACCEPTABLE);
    } else {
      in.send(200, type, DownstreamRequest.json(body));
    }
  }

  private void document(DownstreamRequest in, String path, String file, String type)
      throws IOException {
    if (!allowed(in, path)) {
      return;
    }
    String chosen = in.negotiate(type);
    if (chosen == null) {
      error(in, path, HttpStatus.NOT_ACCEPTABLE);
    } else {
      in.send(200, chosen, files.replay(file));
    }
  }

  private void resource(DownstreamRequest in, String path) throws IOException {
    // the original sent its Vary headers twice on everything its resource handler answered
    for (String name : new String[] {"Origin", "Access-Control-Request-Method",
        "Access-Control-Request-Headers"}) {
      in.response.addHeader("Vary", name);
    }
    byte[] body = files.staticFile(path);
    if (body == null) {
      error(in, path, HttpStatus.NOT_FOUND);
    } else if ("OPTIONS".equals(in.method())) {
      in.options(false);
    } else if (!in.isRead()) {
      in.response.setHeader("Allow", "GET, HEAD");
      error(in, path, HttpStatus.METHOD_NOT_ALLOWED);
    } else {
      file(in, path, body);
    }
  }

  private void file(DownstreamRequest in, String path, byte[] body) throws IOException {
    in.response.setDateHeader("Last-Modified", started);
    if (in.request.getDateHeader("If-Modified-Since") >= started) {
      in.response.setStatus(304);
      return;
    }
    in.response.setHeader("Accept-Ranges", "bytes");
    String type = path.endsWith(".js") ? "application/javascript"
        : MediaTypeFactory.getMediaType(path).map(MediaType::toString)
            .orElse("application/octet-stream");
    String range = in.request.getHeader("Range");
    if (range == null) {
      in.send(200, type, body);
      return;
    }
    try {
      List<HttpRange> ranges = HttpRange.parseRanges(range);
      if (ranges.size() != 1) {
        in.send(200, type, body);
        return;
      }
      int from = (int) ranges.get(0).getRangeStart(body.length);
      int to = (int) ranges.get(0).getRangeEnd(body.length);
      in.response.setHeader("Content-Range", "bytes " + from + "-" + to + "/" + body.length);
      in.send(206, type, Arrays.copyOfRange(body, from, to + 1));
    } catch (IllegalArgumentException e) {
      in.response.setHeader("Content-Range", "bytes */" + body.length);
      error(in, path, HttpStatus.REQUESTED_RANGE_NOT_SATISFIABLE);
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
    links.put("health-path", link(BASE + "/health/{*path}", true));
    links.put("health", link(BASE + "/health", false));
    Map<String, Object> body = new LinkedHashMap<>();
    body.put("_links", links);
    return body;
  }

  private void error(DownstreamRequest in, String path, HttpStatus status) throws IOException {
    error(in, path, status.value(), status.value(), status.getReasonPhrase());
  }

  private void error(DownstreamRequest in, String path, int http, int status, String reason)
      throws IOException {
    boolean html = false;
    String type = null;
    for (MediaType wanted : in.accept()) {
      if (wanted.isWildcardType()) {
        type = "application/json";
      } else if (wanted.isCompatibleWith(MediaType.TEXT_HTML)) {
        html = true;
      } else if (wanted.isCompatibleWith(MediaType.APPLICATION_JSON)) {
        type = "application/json";
      } else if ("application".equals(wanted.getType()) && wanted.getSubtype().endsWith("+json")) {
        type = wanted.getType() + "/" + wanted.getSubtype();
      }
      if (html || type != null) {
        break;
      }
    }
    // an explicit full-quality text/html entry selects the page even after a JSON entry
    html = html || in.accept().stream().anyMatch(t -> MediaType.TEXT_HTML.equalsTypeAndSubtype(t)
        && t.getQualityValue() >= 1.0);
    if (html) {
      in.response.setHeader("Content-Language", "en-US");
      String page = "<html><body><h1>Whitelabel Error Page</h1><p>This application has no "
          + "explicit mapping for /error, so you are seeing this as a fallback.</p>"
          + "<div id='created'>" + new Date() + "</div><div>There was an unexpected error (type="
          + reason + ", status=" + status + ").</div></body></html>";
      in.send(http, "text/html;charset=UTF-8", page.getBytes(StandardCharsets.UTF_8));
    } else if (type == null) {
      in.empty(http);
    } else {
      int dot = path.lastIndexOf('.');
      if (dot > path.lastIndexOf('/')
          && !SAFE_EXTENSIONS.contains(path.substring(dot + 1).toLowerCase())) {
        in.response.setHeader("Content-Disposition", "inline;filename=f.txt");
      }
      Map<String, Object> body = new LinkedHashMap<>();
      body.put("timestamp", Timestamps.now());
      body.put("status", status);
      body.put("error", reason);
      if (status != 999) {
        body.put("path", path);
      }
      in.send(http, type, DownstreamRequest.json(body));
    }
  }
}

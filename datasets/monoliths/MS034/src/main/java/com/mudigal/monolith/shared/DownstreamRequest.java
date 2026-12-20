package com.mudigal.monolith.shared;

import com.fasterxml.jackson.databind.ObjectMapper;
import java.io.IOException;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import javax.servlet.http.HttpServletRequest;
import javax.servlet.http.HttpServletResponse;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;

/** A request as a routed service sees it, plus the response helpers both services use. */
public class DownstreamRequest {

  private static final ObjectMapper JSON = new ObjectMapper();

  public final HttpServletRequest request;
  public final HttpServletResponse response;
  /** Path below the route prefix, percent-encoded, always starting with "/". */
  public final String path;

  public DownstreamRequest(HttpServletRequest request, HttpServletResponse response, String path) {
    this.request = request;
    this.response = response;
    this.path = path;
  }

  public String method() {
    return request.getMethod();
  }

  public boolean isRead() {
    return "GET".equals(method()) || "HEAD".equals(method());
  }

  /** Accept header entries, best first; empty if the header cannot be parsed. */
  public List<MediaType> accept() {
    String header = String.join(",", Collections.list(request.getHeaders("Accept")));
    if (header.trim().isEmpty()) {
      return new ArrayList<>(Collections.singletonList(MediaType.ALL));
    }
    try {
      List<MediaType> types = new ArrayList<>(MediaType.parseMediaTypes(header));
      MediaType.sortBySpecificityAndQuality(types);
      return types;
    } catch (IllegalArgumentException e) {
      return new ArrayList<>();
    }
  }

  /** The content type to answer with, or null if none of the offered types is acceptable. */
  public String negotiate(String... offered) {
    for (MediaType wanted : accept()) {
      if ("*".equals(wanted.getSubtype())
          && (wanted.isWildcardType() || "application".equals(wanted.getType()))) {
        return offered[0];
      }
      for (String candidate : offered) {
        if (wanted.isCompatibleWith(MediaType.parseMediaType(candidate))) {
          return candidate;
        }
      }
      // any "+json" type is served by the JSON writer under the requested name
      if (offered[0].endsWith("json") && !wanted.isWildcardSubtype()
          && "application".equals(wanted.getType()) && wanted.getSubtype().endsWith("+json")) {
        return wanted.getType() + "/" + wanted.getSubtype();
      }
    }
    return null;
  }

  public static byte[] json(Object value) throws IOException {
    return JSON.writeValueAsBytes(value);
  }

  public void send(int status, String contentType, byte[] body) throws IOException {
    response.setStatus(status);
    if (contentType != null) {
      response.setContentType(contentType);
    }
    if ("HEAD".equals(method())) {
      response.setContentLength(0);
      return;
    }
    // flushing before the length is known gives chunked encoding, as proxied replies had
    response.flushBuffer();
    response.getOutputStream().write(body);
    response.getOutputStream().flush();
  }

  public void empty(int status) throws IOException {
    send(status, null, new byte[0]);
  }

  /** OPTIONS answer of a mapped handler. */
  public void options(boolean acceptPatch) throws IOException {
    response.setHeader("Allow", "GET,HEAD,OPTIONS");
    if (acceptPatch) {
      response.addHeader("Accept-Patch", "");
    }
    response.setStatus(HttpStatus.OK.value());
    response.flushBuffer();
  }
}

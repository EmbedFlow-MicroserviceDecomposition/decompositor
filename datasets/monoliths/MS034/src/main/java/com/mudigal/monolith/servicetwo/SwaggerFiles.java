package com.mudigal.monolith.servicetwo;

import java.io.IOException;
import java.io.InputStream;
import org.springframework.core.io.ClassPathResource;
import org.springframework.stereotype.Component;
import org.springframework.util.StreamUtils;

/** service-two's API documentation and Swagger UI files. */
@Component
public class SwaggerFiles {

  private static final String VERSION = "4.11.1";
  private static final String WEBJAR = "META-INF/resources/webjars/swagger-ui/" + VERSION + "/";

  byte[] replay(String name) throws IOException {
    return read(new ClassPathResource("replay/" + name));
  }

  /** The static file for a path below service-two, or null. */
  byte[] staticFile(String path) throws IOException {
    String name;
    if ("/swagger-ui/swagger-initializer.js".equals(path)) {
      return replay("swagger-initializer.js");
    } else if (path.startsWith("/swagger-ui/")) {
      name = path.substring("/swagger-ui/".length());
    } else if (path.startsWith("/webjars/swagger-ui/")) {
      name = path.substring("/webjars/swagger-ui/".length());
      if (name.startsWith(VERSION + "/")) {
        name = name.substring(VERSION.length() + 1);
      }
    } else {
      return null;
    }
    if (name.isEmpty() || name.endsWith("/") || name.contains("%") || name.contains("..")) {
      return null;
    }
    ClassPathResource resource = new ClassPathResource(WEBJAR + name);
    return resource.exists() ? read(resource) : null;
  }

  private static byte[] read(ClassPathResource resource) throws IOException {
    try (InputStream in = resource.getInputStream()) {
      return StreamUtils.copyToByteArray(in);
    }
  }
}

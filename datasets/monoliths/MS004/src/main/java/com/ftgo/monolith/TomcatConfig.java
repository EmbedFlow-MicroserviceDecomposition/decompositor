package com.ftgo.monolith;

import org.apache.coyote.http11.AbstractHttp11Protocol;
import org.springframework.boot.web.embedded.tomcat.TomcatServletWebServerFactory;
import org.springframework.boot.web.server.WebServerFactoryCustomizer;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

/** shared: relax HTTP request parsing to the laxness of the original (older) embedded Tomcat. */
@Configuration
public class TomcatConfig {
  @Bean
  public WebServerFactoryCustomizer<TomcatServletWebServerFactory> lenientTomcat() {
    return f -> f.addConnectorCustomizers(c -> {
      c.setProperty("relaxedQueryChars", "\"<>[\\]^`{|}");
      c.setProperty("relaxedPathChars", "\"<>[\\]^`{|}");
      if (c.getProtocolHandler() instanceof AbstractHttp11Protocol<?> p) {
        p.setRejectIllegalHeader(false);
      }
    });
  }
}

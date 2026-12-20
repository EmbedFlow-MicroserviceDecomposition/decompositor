package com.idugalic.monolith;

import java.util.Collections;

import javax.servlet.ServletContainerInitializer;

import org.apache.catalina.Context;
import org.apache.catalina.loader.WebappLoader;
import org.apache.catalina.startup.Tomcat;
import org.apache.tomcat.util.descriptor.web.ErrorPage;
import org.springframework.boot.context.embedded.tomcat.TomcatEmbeddedServletContainer;
import org.springframework.boot.context.embedded.tomcat.TomcatEmbeddedServletContainerFactory;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

import com.idugalic.authserver.AuthserverApplication;

/**
 * Mounts the token server as a second web context, /uaa, of the same Tomcat and JVM. It keeps its own security
 * chain, session cookie and error pages.
 */
@Configuration
public class EmbeddedTokenServerConfiguration {

    @Bean
    TomcatEmbeddedServletContainerFactory servletContainerFactory() {
        return new TomcatEmbeddedServletContainerFactory() {
            @Override
            protected TomcatEmbeddedServletContainer getTomcatEmbeddedServletContainer(Tomcat tomcat) {
                addTokenServer(tomcat);
                return super.getTomcatEmbeddedServletContainer(tomcat);
            }
        };
    }

    private void addTokenServer(Tomcat tomcat) {
        Context context = tomcat.addContext("/uaa", System.getProperty("java.io.tmpdir"));
        ClassLoader classLoader = Thread.currentThread().getContextClassLoader();
        context.setParentClassLoader(classLoader);
        WebappLoader loader = new WebappLoader(classLoader);
        loader.setDelegate(true);
        context.setLoader(loader);
        // /uaa is redirected to /uaa/ with an absolute Location, as before
        ((org.apache.catalina.core.StandardContext) context).setUseRelativeRedirects(false);
        context.addMimeMapping("css", "text/css");
        context.addMimeMapping("js", "application/javascript");
        ErrorPage errorPage = new ErrorPage();
        errorPage.setLocation("/error");
        context.addErrorPage(errorPage);
        ServletContainerInitializer initializer =
                (classes, servletContext) -> new AuthserverApplication().onStartup(servletContext);
        context.addServletContainerInitializer(initializer, Collections.<Class<?>>emptySet());
    }
}

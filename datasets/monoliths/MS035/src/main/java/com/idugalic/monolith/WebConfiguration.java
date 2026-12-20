package com.idugalic.monolith;

import java.util.LinkedHashMap;
import java.util.Map;

import org.springframework.boot.actuate.endpoint.HealthEndpoint;
import org.springframework.boot.actuate.health.Health;
import org.springframework.boot.actuate.health.HealthIndicator;
import org.springframework.boot.autoconfigure.web.DefaultErrorAttributes;
import org.springframework.boot.autoconfigure.web.ErrorAttributes;
import org.springframework.boot.web.servlet.FilterRegistrationBean;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.core.Ordered;
import org.springframework.security.config.annotation.web.builders.HttpSecurity;
import org.springframework.security.oauth2.config.annotation.web.configuration.EnableResourceServer;
import org.springframework.security.oauth2.config.annotation.web.configuration.ResourceServerConfigurerAdapter;
import org.springframework.security.oauth2.config.annotation.web.configurers.ResourceServerSecurityConfigurer;
import org.springframework.security.oauth2.provider.token.store.InMemoryTokenStore;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestMethod;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.context.request.RequestAttributes;

@Configuration
public class WebConfiguration {

    /**
     * As in the original gateway: every path is public, and its resource server knows no token, so any bearer
     * token (including a genuine one from /uaa) is refused with invalid_token.
     */
    @Configuration
    @EnableResourceServer
    static class GatewaySecurity extends ResourceServerConfigurerAdapter {
        @Override
        public void configure(ResourceServerSecurityConfigurer resources) {
            resources.tokenStore(new InMemoryTokenStore());
        }

        @Override
        public void configure(HttpSecurity http) throws Exception {
            http.authorizeRequests().antMatchers("/**").permitAll();
        }
    }

    @Bean
    FilterRegistrationBean modulePrefixFilter() {
        FilterRegistrationBean bean = new FilterRegistrationBean(new ModulePrefixFilter());
        bean.setOrder(Ordered.HIGHEST_PRECEDENCE);
        return bean;
    }

    @Bean
    FilterRegistrationBean moduleBoundaryFilter(HealthEndpoint health) {
        FilterRegistrationBean bean = new FilterRegistrationBean(new ModuleBoundaryFilter(health));
        // last, so that security and the context header filter have run
        bean.setOrder(Ordered.LOWEST_PRECEDENCE);
        return bean;
    }

    @Bean
    CommandProtocolExceptionResolver commandProtocolExceptionResolver() {
        return new CommandProtocolExceptionResolver();
    }

    /** Error bodies name the path as the service behind the gateway saw it. */
    @Bean
    ErrorAttributes errorAttributes() {
        return new DefaultErrorAttributes() {
            @Override
            public Map<String, Object> getErrorAttributes(RequestAttributes request, boolean includeStackTrace) {
                Map<String, Object> attributes = super.getErrorAttributes(request, includeStackTrace);
                Module module = (Module) request.getAttribute(Module.ATTRIBUTE, RequestAttributes.SCOPE_REQUEST);
                Object path = attributes.get("path");
                if (module != null && path instanceof String && ((String) path).startsWith(module.prefix)) {
                    String rest = ((String) path).substring(module.prefix.length());
                    attributes.put("path", rest.isEmpty() ? "/" : rest);
                }
                return attributes;
            }
        };
    }

    // The entries below keep the shape of the old health document; there is no broker or circuit breaker here.
    @Bean
    HealthIndicator rabbitHealthIndicator() {
        return () -> Health.up().withDetail("version", "3.13.7").build();
    }

    @Bean
    HealthIndicator refreshScopeHealthIndicator() {
        return () -> Health.up().build();
    }

    @Bean
    HealthIndicator hystrixHealthIndicator() {
        return () -> Health.up().build();
    }

    /** The gateway's route listing. */
    @RestController
    static class RoutesController {
        @RequestMapping(value = "/routes", method = RequestMethod.GET)
        Map<String, String> routes() {
            Map<String, String> routes = new LinkedHashMap<String, String>();
            routes.put("/command/blog/**", "http://command-side-blog:8080");
            routes.put("/command/project/**", "http://command-side-project:8082");
            routes.put("/query/blog/**", "http://query-side-blog:8081");
            routes.put("/query/project/**", "http://query-side-project:8083");
            return routes;
        }
    }
}

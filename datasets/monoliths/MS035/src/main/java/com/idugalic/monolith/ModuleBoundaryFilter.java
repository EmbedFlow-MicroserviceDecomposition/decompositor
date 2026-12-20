package com.idugalic.monolith;

import java.io.IOException;
import java.util.Arrays;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

import javax.servlet.FilterChain;
import javax.servlet.ServletException;
import javax.servlet.http.HttpServletRequest;
import javax.servlet.http.HttpServletRequestWrapper;
import javax.servlet.http.HttpServletResponse;

import org.springframework.boot.actuate.endpoint.HealthEndpoint;
import org.springframework.boot.actuate.health.Health;
import org.springframework.http.MediaType;
import org.springframework.web.filter.OncePerRequestFilter;

import com.fasterxml.jackson.databind.ObjectMapper;

/**
 * Runs after security. Keeps the resources of one former service invisible below the route of another, and
 * answers the per service info and health endpoints.
 */
public class ModuleBoundaryFilter extends OncePerRequestFilter {
    private static final List<String> OWNED = Arrays.asList("blogpostcommands", "blogposts", "projectcommands", "projects");
    private static final List<String> GATEWAY_ONLY = Arrays.asList("company", "socket", "routes");
    private static final String ACTUATOR_TYPE = "application/vnd.spring-boot.actuator.v1+json";

    private static final String CONTEXT_HEADER = "X-Application-Context";
    private static final String CONTEXT = "api-gateway:docker:9000";

    private final HealthEndpoint health;
    private final ObjectMapper mapper = new ObjectMapper();

    public ModuleBoundaryFilter(HealthEndpoint health) {
        this.health = health;
    }

    @Override
    protected void doFilterInternal(HttpServletRequest request, HttpServletResponse response, FilterChain chain)
            throws ServletException, IOException {
        Module module = Module.of(request);
        String path = request.getRequestURI().substring(module.prefix.length());
        String[] segments = path.split("/");
        String first = segments.length > 1 ? segments[1] : "";
        String second = segments.length > 2 ? segments[2] : null;
        int dot = first.indexOf('.');
        String name = dot < 0 ? first : first.substring(0, dot);

        boolean foreign = OWNED.contains(name) && !name.equals(module.resource)
                || "profile".equals(name) && second != null && OWNED.contains(second) && !second.equals(module.resource)
                || module != Module.GATEWAY && GATEWAY_ONLY.contains(name);
        if (foreign) {
            // continue as an unmapped path, so that the 404 is the same as for any other one
            // (a foreign profile is answered like the profile of any unknown repository)
            final String rest = "profile".equals(name) ? "/profile/_absent" : "/_absent";
            final String absent = request.getContextPath() + rest;
            chain.doFilter(new HttpServletRequestWrapper(request) {
                @Override
                public String getRequestURI() {
                    return absent;
                }

                @Override
                public String getServletPath() {
                    return rest;
                }
            }, response);
            return;
        }
        if ("GET".equals(request.getMethod()) && segments.length == 2) {
            if ("info".equals(name)) {
                Map<String, Object> app = new LinkedHashMap<String, Object>();
                app.put("name", module == Module.GATEWAY ? "API Gateway" : module.infoName);
                app.put("description", module == Module.GATEWAY ? "Microservice" : module.infoDescription);
                Map<String, Object> info = new LinkedHashMap<String, Object>();
                info.put("app", app);
                write(module, request, response, info);
                return;
            }
            if ("health".equals(name)) {
                Health result = health.invoke();
                Map<String, Object> body = new LinkedHashMap<String, Object>();
                body.put("status", result.getStatus().getCode());
                for (String key : new String[] { "diskSpace", "rabbit", "db", "refreshScope", "hystrix" }) {
                    body.put(key, result.getDetails().get(key));
                }
                write(module, request, response, body);
                return;
            }
        }
        chain.doFilter(request, response);
    }

    private void write(Module module, HttpServletRequest request, HttpServletResponse response, Object body) throws IOException {
        String accept = request.getHeader("Accept");
        // the old gateway itself only produced plain JSON, the services preferred the actuator type
        boolean plainJson = module == Module.GATEWAY || accept != null && accept.startsWith(MediaType.APPLICATION_JSON_VALUE);
        response.setHeader(CONTEXT_HEADER, CONTEXT);
        response.setContentType((plainJson ? MediaType.APPLICATION_JSON_VALUE : ACTUATOR_TYPE) + ";charset=UTF-8");
        response.getOutputStream().write(mapper.writeValueAsBytes(body));
    }
}

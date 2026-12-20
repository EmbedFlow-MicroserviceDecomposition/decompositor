package com.idugalic.monolith;

import java.util.ArrayList;
import java.util.List;

import javax.servlet.http.HttpServletRequest;

import org.springframework.core.MethodParameter;
import org.springframework.hateoas.Link;
import org.springframework.hateoas.ResourceSupport;
import org.springframework.http.MediaType;
import org.springframework.http.server.ServerHttpRequest;
import org.springframework.http.server.ServerHttpResponse;
import org.springframework.http.server.ServletServerHttpRequest;
import org.springframework.web.bind.annotation.ControllerAdvice;
import org.springframework.web.servlet.mvc.method.annotation.ResponseBodyAdvice;

/** The API root and the profile listing only show the repository of the route they are requested on. */
@ControllerAdvice
public class ModuleLinksAdvice implements ResponseBodyAdvice<Object> {
    @Override
    public boolean supports(MethodParameter returnType, Class converterType) {
        return true;
    }

    @Override
    public Object beforeBodyWrite(Object body, MethodParameter returnType, MediaType contentType, Class converterType,
                                  ServerHttpRequest request, ServerHttpResponse response) {
        if (!(body instanceof ResourceSupport) || !(request instanceof ServletServerHttpRequest)) {
            return body;
        }
        HttpServletRequest servletRequest = ((ServletServerHttpRequest) request).getServletRequest();
        Module module = Module.of(servletRequest);
        String path = servletRequest.getRequestURI().substring(module.prefix.length());
        if (path.matches("/?") || path.matches("/profile/?")) {
            ResourceSupport resource = (ResourceSupport) body;
            List<Link> kept = new ArrayList<Link>();
            for (Link link : resource.getLinks()) {
                String rel = link.getRel();
                if (!("blogposts".equals(rel) || "projects".equals(rel)) || rel.equals(module.resource)) {
                    kept.add(link);
                }
            }
            resource.removeLinks();
            resource.add(kept);
        }
        return body;
    }
}

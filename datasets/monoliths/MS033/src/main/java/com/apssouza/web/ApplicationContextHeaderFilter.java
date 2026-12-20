package com.apssouza.web;

import java.io.IOException;
import javax.servlet.FilterChain;
import javax.servlet.ServletException;
import javax.servlet.http.HttpServletRequest;
import javax.servlet.http.HttpServletResponse;
import org.springframework.core.Ordered;
import org.springframework.core.annotation.Order;
import org.springframework.stereotype.Component;
import org.springframework.web.filter.OncePerRequestFilter;

/** The original responses named the answering service in X-Application-Context. */
@Component
@Order(Ordered.LOWEST_PRECEDENCE - 10)
public class ApplicationContextHeaderFilter extends OncePerRequestFilter {

    @Override
    protected void doFilterInternal(HttpServletRequest request, HttpServletResponse response,
            FilterChain chain) throws ServletException, IOException {
        boolean token = request.getRequestURI().equals("/oauth/token");
        response.addHeader("X-Application-Context", token ? "oauth:8017" : "api-gateway:8018");
        chain.doFilter(request, response);
    }
}

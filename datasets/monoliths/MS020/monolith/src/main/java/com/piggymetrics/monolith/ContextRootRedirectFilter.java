package com.piggymetrics.monolith;

import org.springframework.core.Ordered;
import org.springframework.core.annotation.Order;
import org.springframework.stereotype.Component;
import org.springframework.web.filter.OncePerRequestFilter;

import javax.servlet.FilterChain;
import javax.servlet.ServletException;
import javax.servlet.http.HttpServletRequest;
import javax.servlet.http.HttpServletResponse;
import java.io.IOException;
import java.util.Arrays;
import java.util.List;

/**
 * Reproduces the servlet container behaviour of the original services, where a request
 * for a context root without trailing slash (e.g. /accounts) is redirected to /accounts/.
 */
@Component
@Order(Ordered.HIGHEST_PRECEDENCE)
public class ContextRootRedirectFilter extends OncePerRequestFilter {

	private static final List<String> CONTEXT_ROOTS = Arrays.asList(
			ServicePathConfig.AUTH, ServicePathConfig.ACCOUNT,
			ServicePathConfig.STATISTICS, ServicePathConfig.NOTIFICATION);

	@Override
	protected void doFilterInternal(HttpServletRequest request, HttpServletResponse response, FilterChain chain)
			throws ServletException, IOException {

		String path = request.getRequestURI().substring(request.getContextPath().length());
		if (CONTEXT_ROOTS.contains(path)) {
			StringBuffer location = request.getRequestURL().append('/');
			if (request.getQueryString() != null) {
				location.append('?').append(request.getQueryString());
			}
			response.setHeader("Location", location.toString());
			response.setStatus(HttpServletResponse.SC_FOUND);
			return;
		}
		chain.doFilter(request, response);
	}
}

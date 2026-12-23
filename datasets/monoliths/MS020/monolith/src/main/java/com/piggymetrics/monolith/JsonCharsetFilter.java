package com.piggymetrics.monolith;

import org.springframework.core.Ordered;
import org.springframework.core.annotation.Order;
import org.springframework.stereotype.Component;
import org.springframework.web.filter.OncePerRequestFilter;

import javax.servlet.FilterChain;
import javax.servlet.ServletException;
import javax.servlet.http.HttpServletRequest;
import javax.servlet.http.HttpServletResponse;
import javax.servlet.http.HttpServletResponseWrapper;
import java.io.IOException;

/**
 * The original services (Spring 5.0) sent JSON as application/json;charset=UTF-8.
 * Spring 5.2+ writes plain application/json, also inside the OAuth2 library,
 * so the charset is restored on the response here.
 */
@Component
@Order(Ordered.HIGHEST_PRECEDENCE + 1)
public class JsonCharsetFilter extends OncePerRequestFilter {

	private static final String JSON = "application/json";
	private static final String JSON_UTF8 = "application/json;charset=UTF-8";

	@Override
	protected void doFilterInternal(HttpServletRequest request, HttpServletResponse response, FilterChain chain)
			throws ServletException, IOException {
		chain.doFilter(request, new HttpServletResponseWrapper(response) {

			@Override
			public void setContentType(String type) {
				super.setContentType(withCharset(type));
			}

			@Override
			public void setHeader(String name, String value) {
				super.setHeader(name, isContentType(name) ? withCharset(value) : value);
			}

			@Override
			public void addHeader(String name, String value) {
				super.addHeader(name, isContentType(name) ? withCharset(value) : value);
			}
		});
	}

	@Override
	protected boolean shouldNotFilterErrorDispatch() {
		return false;
	}

	private static boolean isContentType(String name) {
		return "Content-Type".equalsIgnoreCase(name);
	}

	private static String withCharset(String type) {
		return JSON.equalsIgnoreCase(type) ? JSON_UTF8 : type;
	}
}

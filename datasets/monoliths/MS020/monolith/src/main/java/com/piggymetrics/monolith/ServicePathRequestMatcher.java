package com.piggymetrics.monolith;

import org.springframework.security.web.util.matcher.RequestMatcher;

import javax.servlet.DispatcherType;
import javax.servlet.RequestDispatcher;
import javax.servlet.http.HttpServletRequest;

/**
 * Matches requests belonging to one original service by its path prefix.
 *
 * For error dispatches the original request URI is used, so that an error page rendered
 * for a service goes through that service's security filter chain, as it did when each
 * service was a separate application.
 */
public class ServicePathRequestMatcher implements RequestMatcher {

	private final String prefix;

	public ServicePathRequestMatcher(String prefix) {
		this.prefix = prefix;
	}

	@Override
	public boolean matches(HttpServletRequest request) {
		String path = servicePath(request);
		return path.equals(prefix) || path.startsWith(prefix + "/");
	}

	static String servicePath(HttpServletRequest request) {
		if (request.getDispatcherType() == DispatcherType.ERROR) {
			Object uri = request.getAttribute(RequestDispatcher.ERROR_REQUEST_URI);
			if (uri != null) {
				return uri.toString().substring(request.getContextPath().length());
			}
		}
		String path = request.getServletPath();
		if (request.getPathInfo() != null) {
			path += request.getPathInfo();
		}
		return path;
	}

	@Override
	public String toString() {
		return "ServicePath [" + prefix + "]";
	}
}

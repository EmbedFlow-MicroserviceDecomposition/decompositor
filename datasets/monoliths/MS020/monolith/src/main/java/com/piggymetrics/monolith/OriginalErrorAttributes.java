package com.piggymetrics.monolith;

import org.springframework.boot.web.error.ErrorAttributeOptions;
import org.springframework.boot.web.servlet.error.DefaultErrorAttributes;
import org.springframework.stereotype.Component;
import org.springframework.web.context.request.WebRequest;

import java.util.Arrays;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * Error response body with the attribute order of Spring Boot 2.0, which the original
 * services used: timestamp, status, error, errors, message, path.
 */
@Component
public class OriginalErrorAttributes extends DefaultErrorAttributes {

	private static final List<String> ORDER = Arrays.asList(
			"timestamp", "status", "error", "exception", "errors", "message", "trace", "path");

	@Override
	public Map<String, Object> getErrorAttributes(WebRequest webRequest, ErrorAttributeOptions options) {
		Map<String, Object> attributes = super.getErrorAttributes(webRequest, options);
		Map<String, Object> ordered = new LinkedHashMap<>();
		for (String key : ORDER) {
			if (attributes.containsKey(key)) {
				ordered.put(key, attributes.get(key));
			}
		}
		attributes.forEach(ordered::putIfAbsent);
		return ordered;
	}
}

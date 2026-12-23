package io.example.shared.web;

import org.springframework.boot.web.error.ErrorAttributeOptions;
import org.springframework.boot.web.reactive.error.DefaultErrorAttributes;
import org.springframework.stereotype.Component;
import org.springframework.web.reactive.function.server.ServerRequest;

import java.util.Map;

/**
 * Makes error responses look as they did through the gateway. For routed requests the {@code path} is the path the
 * original service saw; requests no route matches get the gateway's own error shape (epoch {@code timestamp}, no
 * {@code message}).
 */
@Component
public class GatewayErrorAttributes extends DefaultErrorAttributes {

	@Override
	public Map<String, Object> getErrorAttributes(ServerRequest request, ErrorAttributeOptions options) {
		Map<String, Object> attributes = super.getErrorAttributes(request, options);
		String path = request.path();
		if (GatewayRoutes.route(path) != null) {
			attributes.put("path", GatewayRoutes.downstreamPath(path));
		} else {
			attributes.put("timestamp", System.currentTimeMillis());
			attributes.remove("message");
		}
		return attributes;
	}
}

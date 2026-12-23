package io.example.shared.web;

import org.springframework.context.annotation.Configuration;
import org.springframework.web.method.HandlerTypePredicate;
import org.springframework.web.reactive.config.PathMatchConfigurer;
import org.springframework.web.reactive.config.WebFluxConfigurer;

/**
 * Replaces the edge gateway routes. Each module's controllers are served below the path prefix the gateway used
 * for the original service ({@code /user/**}, {@code /friend/**}, {@code /recommendation/**}).
 */
@Configuration
public class GatewayRoutingConfiguration implements WebFluxConfigurer {

	@Override
	public void configurePathMatching(PathMatchConfigurer configurer) {
		configurer.addPathPrefix("/user", HandlerTypePredicate.forBasePackage("io.example.user"));
		configurer.addPathPrefix("/friend", HandlerTypePredicate.forBasePackage("io.example.friend"));
		configurer.addPathPrefix("/recommendation", HandlerTypePredicate.forBasePackage("io.example.recommendation"));
	}
}

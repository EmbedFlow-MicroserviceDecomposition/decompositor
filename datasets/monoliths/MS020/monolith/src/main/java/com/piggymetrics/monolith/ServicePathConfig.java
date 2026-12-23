package com.piggymetrics.monolith;

import org.springframework.context.annotation.Configuration;
import org.springframework.web.method.HandlerTypePredicate;
import org.springframework.web.servlet.config.annotation.PathMatchConfigurer;
import org.springframework.web.servlet.config.annotation.WebMvcConfigurer;

/**
 * Each original service ran under its own servlet context path behind the gateway.
 * Controllers keep their original mappings; the context path becomes a prefix per package.
 */
@Configuration
public class ServicePathConfig implements WebMvcConfigurer {

	public static final String AUTH = "/uaa";
	public static final String ACCOUNT = "/accounts";
	public static final String STATISTICS = "/statistics";
	public static final String NOTIFICATION = "/notifications";

	@Override
	public void configurePathMatch(PathMatchConfigurer configurer) {
		configurer.addPathPrefix(AUTH, HandlerTypePredicate.forBasePackage("com.piggymetrics.auth"));
		configurer.addPathPrefix(ACCOUNT, HandlerTypePredicate.forBasePackage("com.piggymetrics.account"));
		configurer.addPathPrefix(STATISTICS, HandlerTypePredicate.forBasePackage("com.piggymetrics.statistics"));
		configurer.addPathPrefix(NOTIFICATION, HandlerTypePredicate.forBasePackage("com.piggymetrics.notification"));
	}
}

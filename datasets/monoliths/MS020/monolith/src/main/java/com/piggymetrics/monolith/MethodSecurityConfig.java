package com.piggymetrics.monolith;

import org.springframework.context.annotation.Configuration;
import org.springframework.expression.spel.standard.SpelExpressionParser;
import org.springframework.security.access.expression.method.MethodSecurityExpressionHandler;
import org.springframework.security.config.annotation.method.configuration.EnableGlobalMethodSecurity;
import org.springframework.security.config.annotation.method.configuration.GlobalMethodSecurityConfiguration;
import org.springframework.security.oauth2.provider.expression.OAuth2MethodSecurityExpressionHandler;

/**
 * Replaces @EnableGlobalMethodSecurity on each service application class.
 *
 * Registers the OAuth2 expression handler so that #oauth2.hasScope(...) works in @PreAuthorize,
 * the way Spring Boot 2.0's OAuth2 auto-configuration did: it copied the default expression
 * parser into the handler, so a failed scope check is a plain "access_denied", not "insufficient_scope".
 */
@Configuration
@EnableGlobalMethodSecurity(prePostEnabled = true)
public class MethodSecurityConfig extends GlobalMethodSecurityConfiguration {

	@Override
	protected MethodSecurityExpressionHandler createExpressionHandler() {
		OAuth2MethodSecurityExpressionHandler handler = new OAuth2MethodSecurityExpressionHandler();
		handler.setExpressionParser(new SpelExpressionParser());
		return handler;
	}
}

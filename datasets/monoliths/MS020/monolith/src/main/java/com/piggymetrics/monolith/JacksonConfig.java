package com.piggymetrics.monolith;

import com.fasterxml.jackson.annotation.JsonPropertyOrder;
import com.fasterxml.jackson.databind.util.StdDateFormat;
import org.springframework.boot.autoconfigure.jackson.Jackson2ObjectMapperBuilderCustomizer;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.context.MessageSourceResolvable;
import org.springframework.context.support.DefaultMessageSourceResolvable;
import org.springframework.security.oauth2.provider.OAuth2Authentication;
import org.springframework.security.oauth2.provider.OAuth2Request;
import org.springframework.validation.FieldError;
import org.springframework.validation.ObjectError;

/**
 * Keeps the JSON output of the original services (Spring 5.0, Jackson 2.9 on Java 8).
 */
@Configuration
public class JacksonConfig {

	/**
	 * Dates were written as e.g. 2018-01-01T00:00:00.000+0000 (newer Jackson writes +00:00),
	 * and properties of library types came in the getter order Java 8 reported.
	 */
	@Bean
	public Jackson2ObjectMapperBuilderCustomizer originalJsonFormat() {
		return builder -> builder
				.dateFormat(new StdDateFormat().withColonInTimeZone(false))
				.mixIn(com.piggymetrics.auth.domain.User.class, AuthUserOrder.class)
				.mixIn(OAuth2Authentication.class, OAuth2AuthenticationOrder.class)
				.mixIn(OAuth2Request.class, OAuth2RequestOrder.class)
				.mixIn(MessageSourceResolvable.class, MessageSourceResolvableOrder.class)
				.mixIn(DefaultMessageSourceResolvable.class, DefaultMessageSourceResolvableOrder.class)
				.mixIn(ObjectError.class, ObjectErrorOrder.class)
				.mixIn(FieldError.class, FieldErrorOrder.class);
	}

	@JsonPropertyOrder({"username", "password", "enabled", "authorities",
			"accountNonExpired", "accountNonLocked", "credentialsNonExpired"})
	abstract static class AuthUserOrder {
	}

	@JsonPropertyOrder({"authorities", "details", "authenticated", "userAuthentication",
			"credentials", "clientOnly", "principal", "oauth2Request", "name"})
	abstract static class OAuth2AuthenticationOrder {
	}

	@JsonPropertyOrder({"clientId", "scope", "requestParameters", "resourceIds", "authorities", "approved",
			"refresh", "redirectUri", "responseTypes", "extensions", "grantType", "refreshTokenRequest"})
	abstract static class OAuth2RequestOrder {
	}

	@JsonPropertyOrder({"arguments", "defaultMessage", "codes"})
	abstract static class MessageSourceResolvableOrder {
	}

	@JsonPropertyOrder({"codes", "arguments", "defaultMessage", "code"})
	abstract static class DefaultMessageSourceResolvableOrder {
	}

	@JsonPropertyOrder({"codes", "arguments", "defaultMessage", "objectName", "code"})
	abstract static class ObjectErrorOrder {
	}

	@JsonPropertyOrder({"codes", "arguments", "defaultMessage", "objectName", "field",
			"rejectedValue", "bindingFailure", "code"})
	abstract static class FieldErrorOrder {
	}
}

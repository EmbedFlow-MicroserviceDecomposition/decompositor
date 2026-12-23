package com.piggymetrics.auth.config;

import com.piggymetrics.monolith.SingleResourceServerConfiguration;
import com.piggymetrics.monolith.ServicePathConfig;
import com.piggymetrics.monolith.ServicePathRequestMatcher;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.context.annotation.Lazy;
import org.springframework.security.config.annotation.web.builders.HttpSecurity;
import org.springframework.security.oauth2.config.annotation.web.configuration.AuthorizationServerEndpointsConfiguration;
import org.springframework.security.oauth2.config.annotation.web.configuration.ResourceServerConfiguration;
import org.springframework.security.oauth2.config.annotation.web.configuration.ResourceServerConfigurerAdapter;
import org.springframework.security.oauth2.config.annotation.web.configurers.ResourceServerSecurityConfigurer;
import org.springframework.security.oauth2.provider.endpoint.FrameworkEndpointHandlerMapping;
import org.springframework.security.web.util.matcher.AndRequestMatcher;
import org.springframework.security.web.util.matcher.RequestMatcher;

/**
 * The auth service was annotated with @EnableResourceServer without a configurer of its own,
 * so Spring Boot's default resource server configuration applied: no resource id, every
 * request outside the OAuth2 endpoints authenticated, tokens checked against the local store.
 */
@Configuration
public class ResourceServerConfig extends ResourceServerConfigurerAdapter {

	@Autowired
	@Lazy
	private AuthorizationServerEndpointsConfiguration endpoints;

	@Bean
	public ResourceServerConfiguration authResourceServer() {
		return new SingleResourceServerConfiguration(this, 3) {
        };
	}

	@Override
	public void configure(ResourceServerSecurityConfigurer resources) {
		resources.resourceId(null)
				.tokenServices(endpoints.getEndpointsConfigurer().getResourceServerTokenServices());
	}

	@Override
	public void configure(HttpSecurity http) throws Exception {
		http.requestMatcher(new AndRequestMatcher(
				new ServicePathRequestMatcher(ServicePathConfig.AUTH), notOAuthEndpoints()))
				.authorizeRequests().anyRequest().authenticated();
	}

	// same rule as ResourceServerConfiguration.NotOAuthRequestMatcher
	private RequestMatcher notOAuthEndpoints() throws Exception {
		FrameworkEndpointHandlerMapping mapping = endpoints.oauth2EndpointHandlerMapping();
		return request -> {
			String requestPath = request.getServletPath();
			if (request.getPathInfo() != null) {
				requestPath += request.getPathInfo();
			}
			for (String path : mapping.getPaths()) {
				if (requestPath.startsWith(mapping.getPath(path))) {
					return false;
				}
			}
			return true;
		};
	}
}

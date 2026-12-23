package com.piggymetrics.monolith;

import org.springframework.core.Ordered;
import org.springframework.core.annotation.Order;
import org.springframework.context.annotation.Configuration;
import org.springframework.security.config.annotation.web.builders.HttpSecurity;
import org.springframework.security.config.annotation.web.configuration.WebSecurityConfigurerAdapter;
import org.springframework.security.config.http.SessionCreationPolicy;

/**
 * Everything outside the four service paths was served by the gateway itself (the UI),
 * which had no security. This chain catches those requests and leaves them untouched.
 */
@Configuration
@Order(Ordered.LOWEST_PRECEDENCE)
public class GatewaySecurityConfig extends WebSecurityConfigurerAdapter {

	@Override
	protected void configure(HttpSecurity http) throws Exception {
		http
				.authorizeRequests().anyRequest().permitAll()
				.and()
				.headers().disable()
				.csrf().disable()
				.logout().disable()
				.requestCache().disable()
				.sessionManagement().sessionCreationPolicy(SessionCreationPolicy.STATELESS);
	}
}

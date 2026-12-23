package com.piggymetrics.monolith;

import org.springframework.security.oauth2.config.annotation.web.configuration.ResourceServerConfiguration;
import org.springframework.security.oauth2.config.annotation.web.configuration.ResourceServerConfigurer;

import java.util.Collections;
import java.util.List;

/**
 * Each original service had its own @EnableResourceServer filter chain. In one application
 * every service gets its own ResourceServerConfiguration holding only its own configurer.
 *
 * Instantiate it as an anonymous subclass per service: Spring Security keeps one
 * configurer per class.
 */
public abstract class SingleResourceServerConfiguration extends ResourceServerConfiguration {

	protected SingleResourceServerConfiguration(ResourceServerConfigurer configurer, int order) {
		super.setConfigurers(Collections.singletonList(configurer));
		setOrder(order);
	}

	/**
	 * Overridden without @Autowired so that the configurers of other services are not injected.
	 */
	@Override
	public void setConfigurers(List<ResourceServerConfigurer> configurers) {
		super.setConfigurers(configurers);
	}
}

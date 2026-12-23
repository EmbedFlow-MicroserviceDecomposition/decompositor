package com.piggymetrics.monolith;

import com.fasterxml.jackson.databind.ObjectMapper;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.context.annotation.Lazy;
import org.springframework.security.oauth2.config.annotation.web.configuration.AuthorizationServerEndpointsConfiguration;
import org.springframework.security.oauth2.provider.OAuth2Authentication;
import org.springframework.stereotype.Component;

import java.util.Map;

/**
 * In-process replacement for the resource servers' call to the auth service
 * user-info endpoint (GET /uaa/users/current, see auth UserController#getUser).
 *
 * Returns the authenticated principal for an access token as the same JSON map the
 * endpoint produced.
 */
@Component
public class UserInfoClient {

	@Autowired
	@Lazy
	private AuthorizationServerEndpointsConfiguration authorizationServer;

	@Autowired
	private ObjectMapper mapper;

	/**
	 * @throws org.springframework.security.core.AuthenticationException when the token is invalid
	 * or expired, where the endpoint answered with 401
	 */
	@SuppressWarnings("unchecked")
	public Map<String, Object> getUserInfo(String accessToken) {
		OAuth2Authentication authentication = authorizationServer.getEndpointsConfigurer()
				.getResourceServerTokenServices()
				.loadAuthentication(accessToken);
		return mapper.convertValue(authentication, Map.class);
	}
}

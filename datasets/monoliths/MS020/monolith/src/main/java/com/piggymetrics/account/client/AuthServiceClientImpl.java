package com.piggymetrics.account.client;

import com.piggymetrics.account.domain.User;
import com.piggymetrics.auth.service.UserService;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Component;

/**
 * In-process replacement for the Feign client of auth-service.
 *
 * The Feign call had no fallback, so any failure on the auth side surfaced as a
 * HystrixRuntimeException (HTTP 500), never as the IllegalArgumentException
 * that account's ErrorHandler maps to 400.
 */
@Component
public class AuthServiceClientImpl implements AuthServiceClient {

	@Autowired
	private UserService userService;

	@Override
	public void createUser(User user) {
		com.piggymetrics.auth.domain.User authUser = new com.piggymetrics.auth.domain.User();
		authUser.setUsername(user.getUsername());
		authUser.setPassword(user.getPassword());
		try {
			userService.create(authUser);
		} catch (RuntimeException e) {
			throw new IllegalStateException("AuthServiceClient#createUser(User) failed and no fallback available.", e);
		}
	}
}

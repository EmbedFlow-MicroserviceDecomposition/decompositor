package com.piggymetrics.account.client;

import com.piggymetrics.account.domain.User;

/**
 * Formerly a Feign client of auth-service (POST /uaa/users), now called in-process.
 */
public interface AuthServiceClient {

	void createUser(User user);

}

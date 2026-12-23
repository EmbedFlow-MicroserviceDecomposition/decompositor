package com.piggymetrics.notification.client;

/**
 * Formerly a Feign client of account-service (GET /accounts/{accountName}), now called in-process.
 */
public interface AccountServiceClient {

	String getAccount(String accountName);

}

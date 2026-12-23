package com.piggymetrics.account.client;

import com.piggymetrics.account.domain.Account;

/**
 * Formerly a Feign client of statistics-service (PUT /statistics/{accountName})
 * with {@link StatisticsServiceClientFallback}, now called in-process.
 */
public interface StatisticsServiceClient {

	void updateStatistics(String accountName, Account account);

}

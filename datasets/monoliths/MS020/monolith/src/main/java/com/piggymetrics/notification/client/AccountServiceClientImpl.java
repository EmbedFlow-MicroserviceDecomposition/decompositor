package com.piggymetrics.notification.client;

import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.piggymetrics.account.domain.Account;
import com.piggymetrics.account.service.AccountService;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Component;

/**
 * In-process replacement for the Feign client of account-service.
 * Returns the account as the JSON document the endpoint responded with.
 */
@Component
public class AccountServiceClientImpl implements AccountServiceClient {

	@Autowired
	private AccountService accountService;

	@Autowired
	private ObjectMapper mapper;

	@Override
	public String getAccount(String accountName) {
		Account account = accountService.findByName(accountName);
		if (account == null) {
			return null;
		}
		try {
			return mapper.writeValueAsString(account);
		} catch (JsonProcessingException e) {
			throw new IllegalStateException(e);
		}
	}
}

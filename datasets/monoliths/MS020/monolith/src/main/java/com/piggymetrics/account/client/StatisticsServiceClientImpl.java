package com.piggymetrics.account.client;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.piggymetrics.account.domain.Account;
import com.piggymetrics.statistics.service.StatisticsService;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.context.annotation.Primary;
import org.springframework.stereotype.Component;

import javax.validation.ConstraintViolation;
import javax.validation.Validator;
import java.util.Set;

/**
 * In-process replacement for the Feign client of statistics-service.
 *
 * The account is handed over the same way the JSON request body was: converted to the
 * statistics service's own Account type and validated as by @Valid on the statistics
 * controller. Any failure ends in {@link StatisticsServiceClientFallback}, as the Hystrix
 * fallback did.
 */
@Primary
@Component
public class StatisticsServiceClientImpl implements StatisticsServiceClient {

	private final Logger log = LoggerFactory.getLogger(getClass());

	@Autowired
	private StatisticsService statisticsService;

	@Autowired
	private StatisticsServiceClientFallback fallback;

	@Autowired
	private ObjectMapper mapper;

	@Autowired
	private Validator validator;

	@Override
	public void updateStatistics(String accountName, Account account) {
		try {
			if (rejectedInPath(accountName)) {
				throw new IllegalArgumentException("account name not accepted in request path: " + accountName);
			}

			com.piggymetrics.statistics.domain.Account statisticsAccount =
					mapper.convertValue(account, com.piggymetrics.statistics.domain.Account.class);

			Set<ConstraintViolation<com.piggymetrics.statistics.domain.Account>> violations =
					validator.validate(statisticsAccount);
			if (!violations.isEmpty()) {
				throw new IllegalArgumentException("statistics update rejected: " + violations);
			}

			statisticsService.save(accountName, statisticsAccount);
		} catch (Exception e) {
			log.debug("statistics update failed for account {}", accountName, e);
			fallback.updateStatistics(accountName, account);
		}
	}

	/**
	 * The account name was sent URL-encoded as a path segment (PUT /statistics/{accountName}).
	 * The statistics service's Spring Security firewall rejected encoded slashes, percent signs,
	 * semicolons and backslashes, so such accounts never got statistics.
	 */
	private static boolean rejectedInPath(String accountName) {
		return accountName.contains("/") || accountName.contains("%")
				|| accountName.contains(";") || accountName.contains("\\");
	}
}

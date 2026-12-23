package com.piggymetrics.statistics.client;

import com.piggymetrics.statistics.domain.Currency;
import com.piggymetrics.statistics.domain.ExchangeRatesContainer;

/**
 * Client of the external exchange rates API: GET ${rates.url}/latest?base={base}.
 * Formerly a Feign client, see {@link ExchangeRatesClientImpl}.
 */
public interface ExchangeRatesClient {

    ExchangeRatesContainer getRates(Currency base);

}

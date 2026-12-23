package com.piggymetrics.statistics.client;

import com.piggymetrics.statistics.domain.Currency;
import com.piggymetrics.statistics.domain.ExchangeRatesContainer;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.boot.web.client.RestTemplateBuilder;
import org.springframework.context.annotation.Primary;
import org.springframework.stereotype.Component;
import org.springframework.web.client.RestTemplate;

import java.time.Duration;

/**
 * HTTP client for the external rates API, replacing the Feign client.
 *
 * Hystrix was not enabled for Feign in the statistics service, so
 * {@link ExchangeRatesClientFallback} was never used and errors propagate.
 */
@Primary
@Component
public class ExchangeRatesClientImpl implements ExchangeRatesClient {

    private final RestTemplate restTemplate;

    private final String ratesUrl;

    public ExchangeRatesClientImpl(RestTemplateBuilder builder, @Value("${rates.url}") String ratesUrl) {
        this.restTemplate = builder
                .setConnectTimeout(Duration.ofSeconds(10))
                .setReadTimeout(Duration.ofSeconds(60))
                .build();
        this.ratesUrl = ratesUrl;
    }

    @Override
    public ExchangeRatesContainer getRates(Currency base) {
        return restTemplate.getForObject(ratesUrl + "/latest?base={base}", ExchangeRatesContainer.class, base);
    }
}

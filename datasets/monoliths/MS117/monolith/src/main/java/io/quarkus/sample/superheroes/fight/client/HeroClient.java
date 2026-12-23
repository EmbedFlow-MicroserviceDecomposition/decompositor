package io.quarkus.sample.superheroes.fight.client;

import java.time.temporal.ChronoUnit;

import jakarta.enterprise.context.ApplicationScoped;

import org.eclipse.microprofile.faulttolerance.CircuitBreaker;
import org.eclipse.microprofile.faulttolerance.Retry;

import io.quarkus.logging.Log;

import io.quarkus.sample.superheroes.hero.mapping.HeroMapper;
import io.quarkus.sample.superheroes.hero.rest.HelloHeroResource;
import io.quarkus.sample.superheroes.hero.service.HeroService;
import io.quarkus.sample.superheroes.monolith.InProcessJson;

import io.opentelemetry.api.trace.SpanKind;
import io.opentelemetry.instrumentation.annotations.WithSpan;
import io.smallrye.faulttolerance.api.CircuitBreakerName;
import io.smallrye.mutiny.Uni;

/**
 * Bean to be used for interacting with the Hero service.
 * <p>
 *   In the monolith the Hero service is called in-process instead of over REST. The Hero API model is converted to the
 *   fight's {@link Hero} the same way the JSON response used to be read.
 * </p>
 */
@ApplicationScoped
public class HeroClient {
	private final HeroService heroService;
	private final HeroMapper heroMapper;
	private final HelloHeroResource helloHeroResource;
	private final InProcessJson json;

	public HeroClient(HeroService heroService, HeroMapper heroMapper, HelloHeroResource helloHeroResource, InProcessJson json) {
		this.heroService = heroService;
		this.heroMapper = heroMapper;
		this.helloHeroResource = helloHeroResource;
		this.json = json;
	}

	/**
	 * Finds a random {@link Hero}. The retry logic is applied to the result of the {@link CircuitBreaker}, meaning that retries that return failures could trigger the breaker to open.
	 * @return A random {@link Hero}, or {@code null} if there are no heroes (the original's {@code 404} response)
	 */
  @CircuitBreaker(requestVolumeThreshold = 8, failureRatio = 0.5, delay = 2, delayUnit = ChronoUnit.SECONDS)
	@CircuitBreakerName("findRandomHero")
  @Retry(maxRetries = 3, delay = 200, delayUnit = ChronoUnit.MILLIS)
  @WithSpan(kind = SpanKind.CLIENT, value = "HeroClient.findRandomHero")
	public Uni<Hero> findRandomHero() {
    Log.debug("Making request to hero service to find random hero");
		return this.heroService.findRandomHero()
			.onItem().ifNotNull().transform(h -> this.json.convert(this.heroMapper.toApiModel(h), Hero.class));
	}

	/**
	 * Calls hello on the Heroes service.
	 * @return A "hello" from Heroes
	 */
  @WithSpan(kind = SpanKind.CLIENT, value = "HeroClient.helloHeroes")
	public Uni<String> helloHeroes() {
    Log.debug("Pinging hero service");
		return this.helloHeroResource.hello();
	}
}

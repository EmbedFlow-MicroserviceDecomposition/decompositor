package io.quarkus.sample.superheroes.fight.client;

import java.time.temporal.ChronoUnit;

import jakarta.enterprise.context.ApplicationScoped;

import org.eclipse.microprofile.faulttolerance.CircuitBreaker;
import org.eclipse.microprofile.faulttolerance.Retry;

import io.quarkus.logging.Log;

import io.quarkus.sample.superheroes.monolith.InProcessJson;
import io.quarkus.sample.superheroes.villain.mapping.VillainMapper;
import io.quarkus.sample.superheroes.villain.rest.HelloVillainResource;
import io.quarkus.sample.superheroes.villain.service.VillainService;

import io.opentelemetry.api.trace.SpanKind;
import io.opentelemetry.instrumentation.annotations.WithSpan;
import io.smallrye.faulttolerance.api.CircuitBreakerName;
import io.smallrye.mutiny.Uni;
import io.smallrye.mutiny.infrastructure.Infrastructure;

/**
 * Bean to be used for interacting with the Villain service.
 * <p>
 *   In the monolith the Villain service is called in-process instead of over REST. The Villain service is blocking, so
 *   calls are run on a worker thread. The Villain API model is converted to the fight's {@link Villain} the same way the
 *   JSON response used to be read.
 * </p>
 */
@ApplicationScoped
public class VillainClient {
  private final VillainService villainService;
  private final VillainMapper villainMapper;
  private final HelloVillainResource helloVillainResource;
  private final InProcessJson json;

  public VillainClient(VillainService villainService, VillainMapper villainMapper, HelloVillainResource helloVillainResource, InProcessJson json) {
    this.villainService = villainService;
    this.villainMapper = villainMapper;
    this.helloVillainResource = helloVillainResource;
    this.json = json;
  }

  /**
   * Finds a random {@link Villain}. The retry logic is applied to the result of the {@link CircuitBreaker}, meaning that retries that return failures could trigger the breaker to open.
   * @return A random {@link Villain}, or {@code null} if there are no villains (the original's {@code 404} response)
   */
  @CircuitBreaker(requestVolumeThreshold = 8, failureRatio = 0.5, delay = 2, delayUnit = ChronoUnit.SECONDS)
  @CircuitBreakerName("findRandomVillain")
  @Retry(maxRetries = 3, delay = 200, delayUnit = ChronoUnit.MILLIS)
  @WithSpan(kind = SpanKind.CLIENT, value = "VillainClient.findRandomVillain")
  public Uni<Villain> findRandomVillain() {
    Log.debug("Making request to villain service to find random villain");

    return Uni.createFrom().item(() ->
        this.villainService.findRandomVillain()
          .map(v -> this.json.convert(this.villainMapper.toApiModel(v), Villain.class))
          .orElse(null)
      )
      .runSubscriptionOn(Infrastructure.getDefaultWorkerPool())
      .invoke(villain -> Log.debugf("Got villain back: %s", villain));
  }

  /**
   * Calls hello on the Villains service.
   * @return A "hello" from Villains
   */
  @WithSpan(kind = SpanKind.CLIENT, value = "VillainClient.helloVillains")
  public Uni<String> helloVillains() {
    Log.debug("Pinging villain service");
    return Uni.createFrom().item(this.helloVillainResource::hello);
  }
}

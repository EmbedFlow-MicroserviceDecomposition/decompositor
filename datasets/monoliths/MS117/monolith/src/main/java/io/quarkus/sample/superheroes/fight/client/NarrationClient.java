package io.quarkus.sample.superheroes.fight.client;

import java.util.function.Supplier;

import jakarta.enterprise.context.ApplicationScoped;
import jakarta.validation.ConstraintViolationException;
import jakarta.validation.Validator;

import io.quarkus.sample.superheroes.fight.FightImage;
import io.quarkus.sample.superheroes.monolith.InProcessJson;
import io.quarkus.sample.superheroes.narration.rest.HelloNarrationResource;
import io.quarkus.sample.superheroes.narration.rest.NarrationResource;

import io.opentelemetry.api.trace.SpanKind;
import io.opentelemetry.instrumentation.annotations.SpanAttribute;
import io.opentelemetry.instrumentation.annotations.WithSpan;
import io.smallrye.mutiny.Uni;
import io.smallrye.mutiny.infrastructure.Infrastructure;

/**
 * Bean that talks to the Narration service.
 * <p>
 *   In the monolith the Narration service is called in-process instead of over REST. Requests are converted to the
 *   Narration API model the same way they used to be sent as JSON and validated as the Narration endpoint validated
 *   them. Calls run on a worker thread, as the blocking Narration endpoints did.
 * </p>
 */
@ApplicationScoped
public class NarrationClient {
  private final NarrationResource narrationResource;
  private final HelloNarrationResource helloNarrationResource;
  private final InProcessJson json;
  private final Validator validator;

  public NarrationClient(NarrationResource narrationResource, HelloNarrationResource helloNarrationResource, InProcessJson json, Validator validator) {
    this.narrationResource = narrationResource;
    this.helloNarrationResource = helloNarrationResource;
    this.json = json;
    this.validator = validator;
  }

  /**
   * Narrates a fight (formerly {@code POST /api/narration} on the Narration service)
   * @param fight The {@link FightToNarrate} to narrate
   * @return The narration for the fight
   */
  @WithSpan(kind = SpanKind.CLIENT, value = "NarrationClient.narrateFight")
  public Uni<String> narrate(@SpanAttribute("arg.fight") FightToNarrate fight) {
    return onWorker(() -> this.narrationResource.narrate(
      validated(this.json.convert(fight, io.quarkus.sample.superheroes.narration.api.model.Fight.class))
    ));
  }

  /**
   * Generates an image from a narration (formerly {@code POST /api/narration/image} on the Narration service)
   */
  @WithSpan(kind = SpanKind.CLIENT, value = "NarrationClient.generateImageFromNarration")
  public Uni<FightImage> generateImageFromNarration(@SpanAttribute("arg.request") NarrationImageGenerationRequest request) {
    return onWorker(() -> this.json.convert(
      this.narrationResource.generateImageFromNarration(
        validated(this.json.convert(request, io.quarkus.sample.superheroes.narration.api.model.ImageGenerationRequest.class))
      ),
      FightImage.class
    ));
  }

  /**
   * Calls hello on the Narration service (formerly {@code GET /api/narration/hello})
   * @return A "hello" from Narration
   */
  @WithSpan(kind = SpanKind.CLIENT, value = "NarrationClient.hello")
  public Uni<String> hello() {
    return Uni.createFrom().item(this.helloNarrationResource::hello);
  }

  private <T> T validated(T request) {
    var violations = this.validator.validate(request);

    if (!violations.isEmpty()) {
      throw new ConstraintViolationException(violations);
    }

    return request;
  }

  private static <T> Uni<T> onWorker(Supplier<T> call) {
    return Uni.createFrom().item(call)
      .runSubscriptionOn(Infrastructure.getDefaultWorkerPool());
  }
}
